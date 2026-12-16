"""Guard the paused management root and uninstall only its two owned Helm releases."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import addons, controller
from .release import Problem, require

ORDER = ("management-root", "argo-cd")
CHARTS = {"management-root": "management-root-0.1.0", "argo-cd": "argo-cd-10.2.2"}
ARGO = "/apis/argoproj.io/v1alpha1/applications"
APPSETS = "/apis/argoproj.io/v1alpha1/applicationsets"
SYSTEM = {
    "kube-system",
    "kube-public",
    "kube-node-lease",
    "gmp-public",
    "gmp-system",
    "gke-managed-system",
}
# Visit parents before children. A scaled-down controller is still a workload.
RESOURCES = {
    "/apis/apps/v1/deployments": "Deployment",
    "/apis/apps/v1/statefulsets": "StatefulSet",
    "/apis/apps/v1/daemonsets": "DaemonSet",
    "/apis/batch/v1/jobs": "Job",
    "/apis/batch/v1/cronjobs": "CronJob",
    "/api/v1/replicationcontrollers": "ReplicationController",
    "/apis/apps/v1/replicasets": "ReplicaSet",
    "/api/v1/pods": "Pod",
}
# Controllers rendered by the pinned chart, including its short-lived Redis hook.
CONTROLLERS = {
    "Deployment": {
        "applicationset-controller",
        "notifications-controller",
        "repo-server",
        "server",
        "dex-server",
        "redis",
    },
    "StatefulSet": {"application-controller"},
    "Job": {"redis-secret-init"},
}
PARENTS = {"ReplicaSet": {"Deployment"}, "Pod": {"ReplicaSet", "StatefulSet", "Job"}}


def _base(ctx):
    return controller.endpoint(
        ctx["reader"].session, ctx["config"], ctx["info"], "management"
    )


def _helm(ctx, base, *args):
    # An isolated, token-free config. Use the operator's verified CLI login.
    plugin = shutil.which("gke-gcloud-auth-plugin")
    require(
        plugin and Path(plugin).is_absolute(), "Install the GKE gcloud auth plugin."
    )
    cfg = {
        "apiVersion": "v1",
        "kind": "Config",
        "current-context": "management",
        "contexts": [
            {
                "name": "management",
                "context": {"cluster": "management", "user": "operator"},
            }
        ],
        "clusters": [{"name": "management", "cluster": {"server": base}}],
        "users": [
            {
                "name": "operator",
                "user": {
                    "exec": {
                        "apiVersion": "client.authentication.k8s.io/v1beta1",
                        "command": plugin,
                        "interactiveMode": "Never",
                        "provideClusterInfo": True,
                    }
                },
            }
        ],
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "context.json"
        path.write_text(json.dumps(cfg))
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            in {
                "PATH",
                "TMPDIR",
                "CLOUDSDK_ACTIVE_CONFIG_NAME",
                "SSL_CERT_FILE",
                "REQUESTS_CA_BUNDLE",
            }
        }
        env.update(
            HOME=tmp,
            KUBECONFIG=str(path),
            CLOUDSDK_CONFIG=os.getenv(
                "CLOUDSDK_CONFIG", str(Path.home() / ".config/gcloud")
            ),
            CLOUDSDK_CORE_PROJECT=ctx["project"],
            CLOUDSDK_CORE_ACCOUNT=ctx["config"]["gcp"]["account"],
            CLOUDSDK_CORE_DISABLE_PROMPTS="1",
            CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true",
            CLOUDSDK_COMPONENT_MANAGER_DISABLE_UPDATE_CHECK="1",
        )
        try:
            return subprocess.run(
                [
                    os.getenv("HELM", "helm"),
                    "--kubeconfig",
                    str(path),
                    "--kube-context",
                    "management",
                    *args,
                ],
                capture_output=True,
                text=True,
                env=env,
                stdin=subprocess.DEVNULL,
                check=True,
                timeout=250,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            raise Problem(
                "Helm did not confirm the operation. Check release state on the approved DNS endpoint."
            ) from None


def _check_workloads(workloads, releases, verified):
    """Only allow the chart controllers and their own ReplicaSets and pods."""
    seen = set()
    prefix = "argo-cd-argocd-"
    for kind, rows in workloads.items():
        for row in rows:
            meta = row["metadata"]
            if meta["namespace"] in SYSTEM or meta["namespace"] in verified:
                continue
            name = meta["name"]
            require(
                meta["namespace"] == "argocd"
                and "argo-cd" in releases
                and name.startswith(prefix)
                and meta.get("uid")
                and meta.get("labels", {}).get("app.kubernetes.io/instance")
                == "argo-cd",
                "Unexpected workload. Retire only an unused management cluster.",
            )
            if kind in PARENTS:
                owners = [
                    ref
                    for ref in meta.get("ownerReferences", [])
                    if ref.get("controller") is True
                ]
                require(
                    len(owners) == 1
                    and owners[0].get("kind") in PARENTS[kind]
                    and (owners[0]["kind"], owners[0].get("name"), owners[0].get("uid"))
                    in seen,
                    "Unexpected or orphaned workload in the Argo CD namespace.",
                )
            else:
                require(
                    name.removeprefix(prefix) in CONTROLLERS.get(kind, ()),
                    "Unexpected controller in the Argo CD namespace.",
                )
            seen.add((kind, name, meta["uid"]))


def _inventory(ctx, base):
    def get(path):
        return controller.api(ctx["reader"].session, base + path, missing=True)

    def items(path, *, optional=False):
        response = get(path)
        if optional and response is None:
            return []
        require(
            response is not None
            and isinstance(response.get("items"), list)
            and not response.get("metadata", {}).get("continue"),
            "Incomplete Kubernetes inventory.",
        )
        return response["items"]

    return get, items


def _namespaces(items):
    rows = items("/api/v1/namespaces")
    names = {row["metadata"]["name"] for row in rows}
    require(
        len(rows) == len(names)
        and {"default", "kube-system"}
        <= names
        <= SYSTEM | addons.CONTROLLERS.keys() | {"default", "argocd", "environments"},
        "Unexpected namespace in disposable cluster.",
    )
    return rows, names


def _workloads(items):
    for service in items("/api/v1/services"):
        require(
            service["spec"]["type"] != "LoadBalancer", "A load balancer is present."
        )
        require(
            service["metadata"]["namespace"] not in addons.CONTROLLERS,
            "Unexpected Service in a managed GKE namespace.",
        )
    return {kind: items(path) for path, kind in RESOURCES.items()}


def capture_addons(ctx, journal):
    """Capture before the first GitOps grant. A retry can never replace the baseline."""
    base = _base(ctx)
    _, items = _inventory(ctx, base)
    rows, names = _namespaces(items)
    prior = "managedAddons" in journal
    require(
        prior or ("argocd" not in names and not ctx.get("gitops_started")),
        "Capture the management inventory before installing GitOps.",
    )
    workloads = _workloads(items)
    observed = addons.inspect(ctx, rows, workloads, items)
    if prior:
        require(journal["managedAddons"] == observed, addons.DRIFT)
    existing = prior and ctx.get("gitops_started") and "argocd" in names
    _check_workloads(
        workloads,
        {"argo-cd"} if existing else set(),
        observed["namespaces"] if observed else {},
    )
    require(_base(ctx) == base, "Cluster identity changed during add-on capture.")
    return observed


def inspect(ctx, owned):
    """A disposable cluster must be quiet even if Helm never finished installing."""
    base = _base(ctx)
    get, items = _inventory(ctx, base)
    for path in (
        "/api/v1/persistentvolumes",
        "/api/v1/persistentvolumeclaims",
        "/apis/networking.k8s.io/v1/ingresses",
    ):
        require(not items(path), "Unexpected persistent storage or ingress.")
    rows, namespaces = _namespaces(items)
    require(
        get("/api/v1/namespaces/environments/configmaps/environment-plan") is None,
        "Environment activation was detected.",
    )
    require(
        not items(
            "/api/v1/namespaces/argocd/secrets?labelSelector=argocd.argoproj.io%2Fsecret-type%20in%20%28repository%2Crepo-creds%29",
            optional="argocd" not in namespaces,
        ),
        "Remove active repository credentials before retirement.",
    )
    releases = {}
    for r in json.loads(
        _helm(ctx, base, "list", "--all", "--all-namespaces", "--output", "json")
    ):
        name = r["name"]
        require(
            name in owned
            and name in ORDER
            and name not in releases
            and "argocd" in namespaces
            and r["namespace"] == "argocd"
            and str(r["revision"]) == "1"
            and r["status"] == "deployed"
            and r["chart"] == CHARTS[name],
            "Unowned, revised or incomplete Helm release. Inspect before retirement.",
        )
        secret = get(
            "/api/v1/namespaces/argocd/secrets/sh.helm.release.v1." + name + ".v1"
        )
        require(secret is not None, "Missing Helm release storage.")
        meta = secret["metadata"]
        labels = meta.get("labels", {})
        require(
            secret.get("type") == "helm.sh/release.v1"
            and meta.get("uid")
            and labels.get("owner") == "helm"
            and labels.get("name") == name
            and labels.get("status") == "deployed"
            and not meta.get("deletionTimestamp"),
            "Helm release storage changed.",
        )
        releases[name] = {"uid": meta["uid"], "chart": CHARTS[name]}
    workloads = _workloads(items)
    observed = addons.inspect(ctx, rows, workloads, items)
    # An installation stopped at core may not have reached the GitOps grant.
    # Bind that first inventory to its retirement preview instead.
    if "managed_addons" not in ctx:
        require(
            not owned and "argocd" not in namespaces and not ctx.get("gitops_started"),
            "Missing original GKE add-on inventory. Review setup evidence.",
        )
        ctx["managed_addons"] = observed
    require(observed == ctx["managed_addons"], addons.DRIFT)
    _check_workloads(workloads, releases, observed["namespaces"] if observed else {})
    require(
        not items(APPSETS, optional="argo-cd" not in releases),
        "Unexpected Argo CD ApplicationSet. Check for additional writers.",
    )
    apps = items(ARGO, optional="argo-cd" not in releases)
    require(
        len(apps) == int("management-root" in releases),
        "Unexpected Argo CD applications.",
    )
    if apps:
        app = apps[0]
        controller.check_root(app, ctx["roots"]["management-root.json"])
        meta = app["metadata"]
        annotations = meta.get("annotations", {})
        status = app.get("status", {})
        require(
            "argo-cd" in releases
            and meta.get("uid")
            and not meta.get("finalizers")
            and annotations.get("meta.helm.sh/release-name") == "management-root"
            and annotations.get("meta.helm.sh/release-namespace") == "argocd"
            and not status.get("operationState")
            and not status.get("history")
            and status.get("sync", {}).get("status") != "Synced",
            "The root must be the original, never-synced, paused management root.",
        )
        releases["management-root"]["applicationUID"] = meta["uid"]
    require(_base(ctx) == base, "Cluster identity changed during inspection.")
    return {"helm/" + name: releases[name] for name in ORDER if name in releases}


def uninstall(ctx, key):
    require(
        key in {"helm/" + name for name in ORDER}, "Unexpected Helm deletion target."
    )
    _helm(
        ctx,
        _base(ctx),
        "uninstall",
        key.split("/")[1],
        "--namespace",
        "argocd",
        "--no-hooks",
        "--wait",
        "--timeout",
        "180s",
    )

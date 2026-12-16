"""Compare the exact Argo root using a verified GKE DNS endpoint. No sync."""

import base64
import hmac
import os
import re
import time
from datetime import UTC, datetime, timedelta

from . import cloud, github
from .planning import TARGETS
from .release import Problem, require


def location(config, info, target):
    require(
        target in TARGETS and (target == "management" or target in info["hosts"]),
        "Choose management or a selected nonproduction environment.",
    )
    if target == "management":
        return config["gcp"]["managementProject"], info["zone"], "pf-management"
    return (
        info["hosts"][target],
        info["region"],
        info["environments"][target]["cluster"],
    )


def api(session, url, *, method="GET", data=None, missing=False):
    headers = (
        {"Content-Type": "application/merge-patch+json"} if method == "PATCH" else {}
    )
    response = session.request(
        method, url, json=data, headers=headers, timeout=30, allow_redirects=False
    )
    if missing and response.status_code == 404:
        return None
    require(
        response.status_code in (200, 201),
        "Controller or cluster request refused. Check identity, DNS endpoint, RBAC and target.",
    )
    return response.json()


def endpoint(session, config, info, target, *, require_management_pool=False):
    project, place, name = location(config, info, target)
    expected = config["clusters"][target]
    require(
        expected,
        "Record the independently observed immutable cluster ID in clusters."
        + target
        + ".",
    )
    gcp = config["gcp"]
    org = "organizations/" + gcp["organizationId"]
    data = api(
        session, "https://cloudresourcemanager.googleapis.com/v3/projects/" + project
    )
    require(
        data["state"] == "ACTIVE" and data["projectId"] == project,
        "Unexpected project.",
    )
    parent = data["parent"]
    workload = "folders/" + (gcp["folderId"] or "")
    require(target == "management" or parent == workload, "Wrong workload folder.")
    for _ in range(11):
        if parent == org:
            break
        require(
            re.fullmatch(r"folders/[1-9][0-9]*", parent)
            and (target != "management" or parent != workload),
            "Unexpected project parent.",
        )
        folder = api(
            session, "https://cloudresourcemanager.googleapis.com/v3/" + parent
        )
        require(
            folder["name"] == parent and folder["state"] == "ACTIVE",
            "Inactive or unexpected parent.",
        )
        parent = folder["parent"]
    require(parent == org, "Wrong organization.")
    url = f"https://container.googleapis.com/v1/projects/{project}/locations/{place}/clusters/{name}"
    cluster = api(session, url)
    require(
        cluster["id"] == expected
        and cluster["location"] == place
        and cluster["name"] == name
        and cluster["status"] == "RUNNING",
        "Cluster identity or readiness mismatch.",
    )
    endpoints = cluster["controlPlaneEndpointsConfig"]
    dns = endpoints["dnsEndpointConfig"]["endpoint"]
    require(
        re.fullmatch(r"[a-z0-9-]+(?:[.][a-z0-9-]+)*[.]gke[.]goog", dns)
        and not endpoints.get("ipEndpointsConfig", {}).get("enabled"),
        "Expected a DNS-only GKE endpoint.",
    )
    base = "https://" + dns
    if require_management_pool:
        require(target == "management", "Expected the management cluster.")
        _ready_pool(session, base, cluster)
    return base


def _ready_pool(session, base, cluster):
    # GKE may report RUNNING between removing the default pool and creating
    # its replacement. Require the final pool and Ready private nodes.
    pools = cluster.get("nodePools", [])
    require(
        len(pools) == 1
        and pools[0].get("name") == "management"
        and pools[0].get("status") == "RUNNING",
        "Wait for the final management pool before granting GitOps access.",
    )
    settings = pools[0].get("config", {}).get("shieldedInstanceConfig", {})
    require(
        settings.get("enableSecureBoot") is True
        and settings.get("enableIntegrityMonitoring") is True,
        "Verify Secure Boot and integrity monitoring on the management pool.",
    )
    data = api(session, base + "/api/v1/nodes")
    nodes = data.get("items")
    require(
        isinstance(nodes, list)
        and nodes
        and not data.get("metadata", {}).get("continue"),
        "Incomplete management node inventory.",
    )
    for node in nodes:
        meta, status = node["metadata"], node["status"]
        addresses = {a["type"] for a in status.get("addresses", [])}
        require(
            not meta.get("deletionTimestamp")
            and meta.get("labels", {}).get("cloud.google.com/gke-nodepool")
            == "management"
            and "InternalIP" in addresses
            and "ExternalIP" not in addresses
            and [
                c["status"]
                for c in status.get("conditions", [])
                if c["type"] == "Ready"
            ]
            == ["True"],
            "Wait for Ready private nodes belonging to the management pool.",
        )


def check_root(observed, expected):
    actual, desired = observed["spec"], expected["spec"]
    name = expected["metadata"]["name"]
    require(
        observed["metadata"]["name"] == name
        and observed["metadata"]["namespace"] == "argocd"
        and not observed["metadata"].get("deletionTimestamp")
        and actual.get("project") == "default"
        and actual.get("destination") == desired["destination"]
        and actual.get("source") == desired["source"]
        and "sources" not in actual
        and "automated" not in actual.get("syncPolicy", {})
        and "operation" not in observed,
        "Root does not match the selected owner, chart, cluster, pin or manual sync policy.",
    )
    if name == "workload-root":
        field = "platform.thecloudgeek.io/cluster-id"
        require(
            observed["metadata"]["annotations"][field]
            == expected["metadata"]["annotations"][field],
            "Child cluster binding changed.",
        )


def matches(existing, secret):
    require(
        existing["metadata"]["labels"].get("argocd.argoproj.io/secret-type")
        == "repository"
        and existing.get("type") == "Opaque"
        and set(existing["data"]) == set(secret["stringData"])
        and all(
            hmac.compare_digest(
                base64.b64decode(existing["data"][k], validate=True), v.encode()
            )
            for k, v in secret["stringData"].items()
        ),
        "Existing repository Secret differs. Use the reviewed rotation procedure. Nothing was overwritten.",
    )


def check_result(obj, desired, start, synced):
    check_root(obj, desired)
    status = obj.get("status", {})
    when = status.get("reconciledAt")
    if not when or "argocd.argoproj.io/refresh" in obj["metadata"].get(
        "annotations", {}
    ):
        return False
    stamp = datetime.fromisoformat(when)
    if not start <= stamp <= datetime.now(UTC) + timedelta(seconds=30):
        return False
    sync = status.get("sync", {})
    if (
        sync.get("revision") != desired["spec"]["source"]["targetRevision"]
        or sync.get("comparedTo", {}).get("source") != desired["spec"]["source"]
        or sync.get("comparedTo", {}).get("destination")
        != desired["spec"]["destination"]
        or sync.get("status") not in ("Synced", "OutOfSync")
        or not status.get("resources")
        or any(c["type"].endswith("Error") for c in status.get("conditions", []))
    ):
        return False
    if any(row["kind"] in ("Job", "Application") for row in status["resources"]):
        return False
    if desired["metadata"]["name"] == "workload-root":
        domains = desired["spec"]["source"]["helm"]["valuesObject"]["approvedDomains"]
        actual = {r["name"] for r in status["resources"] if r["kind"] == "Namespace"}
        if actual != {d["name"] for d in domains}:
            return False
    elif not any(
        r["kind"] == "ConfigMap" and r["name"] == "environment-plan"
        for r in status["resources"]
    ):
        return False
    return not synced or (
        sync["status"] == "Synced"
        and status.get("health", {}).get("status") == "Healthy"
    )


def run(session, config, info, roots, target, *, install=False, synced=False):
    base = endpoint(session, config, info, target)
    repo = TARGETS[target]
    expected = roots[target + "-root.json"]
    app = (
        base
        + "/apis/argoproj.io/v1alpha1/namespaces/argocd/applications/"
        + expected["metadata"]["name"]
    )
    observed = api(session, app)
    check_root(observed, expected)
    uid = observed["metadata"]["uid"]
    require(uid, "Missing application identity.")
    if install:
        require(
            os.getenv("PF_VERIFY_GITHUB_APPS") == "1",
            "Explicit GitHub App verification required.",
        )
        secret = github.repository_secret(config, repo)
        github.verify_app(
            config["github"],
            repo,
            info["revisions"][repo],
            secret["stringData"]["githubAppPrivateKey"].encode("ascii"),
        )
        secrets = base + "/api/v1/namespaces/argocd/secrets"
        url = secrets + "/" + secret["metadata"]["name"]
        previous = api(session, url, missing=True)
        if previous is None:
            api(session, secrets, method="POST", data=secret)
            previous = api(session, url)
        matches(previous, secret)
        # Pin the resourceVersion. Never overwrite a concurrent edit or submit a sync.
        previous_stamp = observed.get("status", {}).get("reconciledAt")
        start = datetime.now(UTC).replace(microsecond=0)
        if previous_stamp:
            start = max(
                start,
                datetime.fromisoformat(previous_stamp) + timedelta(microseconds=1),
            )
        api(
            session,
            app,
            method="PATCH",
            data={
                "metadata": {
                    "resourceVersion": observed["metadata"]["resourceVersion"],
                    "annotations": {"argocd.argoproj.io/refresh": "hard"},
                }
            },
        )
    else:
        start = datetime.now(UTC) - timedelta(minutes=5)
    end = time.monotonic() + (125 if install else 0)
    while True:
        row = api(session, app)
        require(
            row["metadata"]["uid"] == uid,
            "The application was replaced during verification.",
        )
        if check_result(row, expected, start, synced):
            return {
                "operation": "verified sync and health"
                if synced
                else "verified comparison",
                "target": target,
                "revision": row["status"]["sync"]["revision"],
                "sync": row["status"]["sync"]["status"],
                "syncedByInstaller": False,
                "objects": len(row["status"]["resources"]),
                "observed": row["status"]["reconciledAt"],
            }
        require(
            time.monotonic() < end,
            "No fresh matching comparison. Inspect the controller. A newly created Secret may remain. No sync was requested.",
        )
        time.sleep(4)


def controller(config, *args, **kwargs):
    try:
        account = config["gcp"]["account"]
        reader = cloud._connect(account)
        with reader.session as session:
            cloud._operator(reader, account)
            return run(session, config, *args, **kwargs)
    except Problem:
        raise
    except Exception as exc:
        raise Problem(
            "Controller verification incomplete. Inspect the approved cluster and App settings privately."
        ) from exc

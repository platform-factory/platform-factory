"""Recognize a small set of audited provider add-ons on a disposable GKE cluster.

Keep stable identities and spec fingerprints. A pod may be replaced by its
original controller. Never save a pod, service account or ConfigMap body.
"""

from . import addon_audit, runfiles
from .release import digest, encoded, require

CIM = "gke-managed-cim"
DRIVER = "gke-managed-networking-dra-driver"
# Exact supported names. Empty add-on namespaces may contain default objects.
CONTROLLERS = {
    CIM: ("StatefulSet", "kube-state-metrics"),
    DRIVER: ("DaemonSet", "networking-dra-driver"),
    "gke-managed-filestorecsi": None,
    "gke-managed-volumepopulator": None,
}
CONFIGS = {
    CIM: {"ksm-metrics-collector-config-map", "kube-state-metrics-cr-metrics"},
    DRIVER: {"dranet-metrics-collector-config-map"},
}
DRIFT = "GKE add-on inventory changed. Review namespace and controller ownership."


def _managers(meta):
    return {row["manager"] for row in meta.get("managedFields", [])}


def _stable(meta):
    require(
        isinstance(meta.get("uid"), str)
        and meta["uid"]
        and not meta.get("deletionTimestamp")
        and meta.get("creationTimestamp"),
        DRIFT,
    )
    return {"uid": meta["uid"], "created": meta["creationTimestamp"]}


def _objects(items, namespace):
    """Read only the two supported namespaced kinds, without listing Secrets."""
    objects = {}
    controller = CONTROLLERS[namespace]
    for kind, default in (
        ("configmaps", "kube-root-ca.crt"),
        ("serviceaccounts", "default"),
    ):
        allowed = {default}
        if kind == "configmaps":
            allowed.update(CONFIGS.get(namespace, ()))
        elif controller:
            allowed.add(controller[1])
        for row in items("/api/v1/namespaces/" + namespace + "/" + kind):
            meta = row["metadata"]
            name = meta["name"]
            key = kind + "/" + name
            require(
                meta["namespace"] == namespace
                and name in allowed
                and key not in objects
                and (name == default or "kube-addon-manager" in _managers(meta)),
                "Unexpected object in managed GKE namespace.",
            )
            objects[key] = _stable(meta)
            if kind == "configmaps":
                objects[key]["contentsSHA256"] = digest(
                    encoded([row.get("data", {}), row.get("binaryData", {})])
                )
    return objects


def _pod(row, parent):
    meta = row["metadata"]
    _stable(meta)
    owners = [o for o in meta.get("ownerReferences", []) if o.get("controller") is True]
    require(
        parent
        and len(owners) == 1
        and owners[0].get("apiVersion") == "apps/v1"
        and all(owners[0].get(k) == parent[k] for k in ("kind", "name", "uid"))
        and (
            meta["name"] == parent["name"] + "-0"
            if parent["kind"] == "StatefulSet"
            else meta["name"].startswith(parent["name"] + "-")
        )
        and "kube-controller-manager" in _managers(meta),
        "Missing or unrelated GKE add-on pod owner.",
    )
    # Verify controller-selected images, including init containers. Do not
    # ignore a sidecar or ephemeral container merely because the owner matches.
    require(
        _containers(row["spec"]) == parent["containers"]
        and not row["spec"].get("ephemeralContainers"),
        "GKE add-on pod containers differ from the audited controller.",
    )


def _containers(spec):
    images = {}
    for field in ("containers", "initContainers"):
        for c in spec.get(field, []):
            key = field + "/" + c["name"]
            require(key not in images and c["image"], DRIFT)
            images[key] = (c["image"], c.get("command", []), c.get("args", []))
    require(spec.get("containers"), DRIFT)
    return images


def inspect(ctx, namespaces, workloads, items):
    """Return the run-bound identity of all supported add-ons. Re-read on every pass."""
    ids = {}
    for row in namespaces:
        meta = row["metadata"]
        name = meta["name"]
        if name not in CONTROLLERS:
            continue
        labels = meta.get("labels", {})
        require(
            name not in ids
            and _managers(meta) == {"kube-addon-manager"}
            and labels.get("kubernetes.io/metadata.name") == name
            and labels.get("addonmanager.kubernetes.io/mode")
            in ("Reconcile", "EnsureExists"),
            "GKE namespace manager or identity is unverified.",
        )
        ids[name] = _stable(meta)
    addon_audit.verify(ctx, ids)
    result = {
        name: {**ns, "objects": _objects(items, name)} for name, ns in ids.items()
    }
    # Visit top-level controllers before pods. Scaled-down and inactive
    # workload kinds must be checked too.
    parents = {}
    for kind, rows in workloads.items():
        for row in rows:
            meta = row["metadata"]
            ns = meta["namespace"]
            if ns not in CONTROLLERS:
                continue
            require(ns in ids, "Missing namespace for a GKE add-on workload.")
            if kind == "Pod":
                _pod(row, parents.get(ns))
                continue
            require(
                ns not in parents
                and (kind, meta["name"]) == CONTROLLERS[ns]
                and "kube-addon-manager" in _managers(meta)
                and not meta.get("ownerReferences"),
                "Unexpected controller in a managed GKE namespace.",
            )
            identity = {
                **_stable(meta),
                "kind": kind,
                "name": meta["name"],
                "specSHA256": digest(encoded(row["spec"])),
            }
            parents[ns] = {
                **identity,
                "containers": _containers(row["spec"]["template"]["spec"]),
            }
            result[ns]["controller"] = identity
    if not result:
        return None
    record = {"cluster": ctx["config"]["clusters"]["management"], "namespaces": result}
    require(record["cluster"], "Missing management cluster ID.")
    return {**record, "sha256": runfiles.keyed(ctx, record)}

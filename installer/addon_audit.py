"""Prove creation of selected GKE namespaces from the project's Admin Activity log."""

import re
from datetime import UTC, datetime, timedelta

from . import cloud
from .release import Problem, require

_URL = "https://logging.googleapis.com/v2/entries:list"
_METHODS = ("io.k8s.core.v1.namespaces.create", "io.k8s.core.v1.namespaces.patch")
_UNAVAILABLE = "Incomplete GKE add-on audit read. Check Cloud Logging access and retry the preview."
_MISMATCH = "GKE add-on audit identity differs. Review the namespace owner, UID and creation time."
_MISSING = (
    "Missing GKE add-on creation evidence. Wait for Admin Activity logs to arrive "
    "and retry the preview before proceeding."
)


def _entries(session, project, filters):
    """Follow even empty pages. Check all pages for contradictory ownership."""
    request = {
        "resourceNames": ["projects/" + project],
        "filter": " AND ".join(filters),
        "orderBy": "timestamp asc",
        "pageSize": 100,
    }
    seen = set()
    while True:
        response = session.request(
            "POST", _URL, json=request, allow_redirects=False, timeout=20
        )
        require(
            response.status_code not in (401, 403),
            "Cannot read GKE audit records. Check the operator login and "
            "logging.logEntries.list on the management project.",
        )
        require(response.status_code == 200, _UNAVAILABLE)
        page = response.json()
        require(isinstance(page, dict) and "error" not in page, _UNAVAILABLE)
        entries = page.get("entries", [])
        require(isinstance(entries, list), _UNAVAILABLE)
        yield from entries
        token = page.get("nextPageToken", "")
        require(isinstance(token, str), _UNAVAILABLE)
        if not token:
            return
        require(token not in seen and len(seen) < 500, _UNAVAILABLE)
        seen.add(token)
        request = {**request, "pageToken": token}


def _check(ctx, namespaces):
    project = ctx["project"]
    zone = ctx["info"]["zone"]
    start = ctx["start"].astimezone(UTC)
    stop = datetime.fromisoformat(ctx["config"]["budget"]["stopAtUTC"])
    require(
        re.fullmatch(cloud.PROJECT_ID, project)
        and re.fullmatch(r"[a-z]+-[a-z]+[0-9]+-[a-z]", zone)
        and ctx["start"].tzinfo
        and all(
            re.fullmatch(r"gke-managed-[a-z0-9-]+", name)
            and len(name) <= 63
            and isinstance(ns["uid"], str)
            and ns["uid"]
            and start <= datetime.fromisoformat(ns["created"]) <= stop
            for name, ns in namespaces.items()
        )
        and len({ns["uid"] for ns in namespaces.values()}) == len(namespaces),
        _MISMATCH,
    )
    log = f"projects/{project}/logs/cloudaudit.googleapis.com%2Factivity"
    labels = {"project_id": project, "cluster_name": "pf-management", "location": zone}
    paths = {"core/v1/namespaces/" + name: ns for name, ns in namespaces.items()}
    filters = [
        f'logName="{log}"',
        'resource.type="k8s_cluster"',
        *(f'resource.labels.{k}="{v}"' for k, v in labels.items()),
        f'timestamp>="{start.isoformat()}"',
        f'timestamp<="{stop.isoformat()}"',
        'protoPayload.serviceName="k8s.io"',
        "(" + " OR ".join(f'protoPayload.methodName="{m}"' for m in _METHODS) + ")",
        "("
        + " OR ".join(f'protoPayload.resourceName="{p}"' for p in sorted(paths))
        + ")",
    ]
    confirmed = set()
    for entry in _entries(ctx["reader"].session, project, filters):
        resource = entry["resource"]
        audit = entry["protoPayload"]
        path = audit["resourceName"]
        when = datetime.fromisoformat(entry["timestamp"])
        require(
            entry["logName"] == log
            and resource["type"] == "k8s_cluster"
            and all(resource["labels"].get(k) == v for k, v in labels.items())
            and start <= when <= stop
            and audit["serviceName"] == "k8s.io"
            and audit["methodName"] in _METHODS
            and path in paths,
            _MISMATCH,
        )
        # Protobuf JSON can omit a zero status. Failed attempts grant no evidence.
        code = audit.get("status", {}).get("code", 0)
        require(type(code) is int and code >= 0, _UNAVAILABLE)
        if code:
            continue
        ns = paths[path]
        meta = audit["response"]["metadata"]
        require(
            audit["authenticationInfo"]["principalEmail"] == "system:addon-manager"
            and meta["uid"] == ns["uid"]
            and meta["creationTimestamp"] == ns["created"],
            _MISMATCH,
        )
        # GKE can create via PATCH. A later periodic patch to an existing
        # namespace is insufficient to identify its creator.
        if abs(when - datetime.fromisoformat(ns["created"])) < timedelta(seconds=3):
            confirmed.add(path)
    require(confirmed == paths.keys(), _MISSING)


def verify(ctx, namespaces):
    """Match each selected namespace by immutable ID without retaining provider data."""
    if not namespaces:
        return
    try:
        _check(ctx, namespaces)
    except Problem:
        raise
    except Exception:  # noqa: BLE001 - never copy private log payloads into diagnostics
        raise Problem(_UNAVAILABLE) from None

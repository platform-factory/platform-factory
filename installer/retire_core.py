"""Ownership and one-at-a-time retirement of a disposable management core.

The caller controls the run directory, GCS generations, workflow fence, GitOps
retirement, approval and journal. Full provider objects and Terraform state
are used in memory only. Never accept a resource name as a deletion argument.
"""

import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from . import cloud
from .release import Problem, digest, encoded, require

# These identities and addresses are the contract in platform-bootstrap/management/core.
NAME = "pf-management"
NODE = "pf-management-nodes"
CONTROLLERS = {
    "kcc": ("pf-management-kcc", "cnrm-system/cnrm-controller-manager-environments"),
    "installer": ("pf-child-installer", "environments/child-installer"),
}
ACCOUNTS = {
    NODE: ("nodes", None),
    **{slug: ("controller", key) for key, (slug, _) in CONTROLLERS.items()},
}
_ACCOUNT_LIST = ("iam", "service-accounts", "list")
_ACCOUNT_PAUSES = (0, 1, 3, 6)
NODE_ROLES = (
    "roles/artifactregistry.reader",
    "roles/container.defaultNodeServiceAccount",
)
WORKLOAD_ROLE = "roles/iam.workloadIdentityUser"
AGENTS = {
    "roles/artifactregistry.serviceAgent": "artifactregistry",
    "roles/container.defaultNodeServiceAgent": "gkenode",
}
CACHES = {
    "quay-io": "https://quay.io",
    "ecr-public": "https://public.ecr.aws",
    "ghcr-io": "https://ghcr.io",
}
COMPUTE = {
    "instances": "instances",
    "disks": "disks",
    "addresses": "addresses",
    "forwardingRules": "forwarding-rules",
    "networks": "networks",
    "subnets": "networks subnets",
    "firewalls": "firewall-rules",
    "routers": "routers",
    "groups": "instance-groups managed",
    "templates": "instance-templates",
    "snapshots": "snapshots",
    "routes": "routes",
    "backendServices": "backend-services",
    "healthChecks": "health-checks",
    "vpnTunnels": "vpn-tunnels",
}
CATEGORIES = (*COMPUTE, "clusters", "repositories", "serviceAccounts")
GENERATED = (
    "instances",
    "disks",
    "groups",
    "templates",
    "firewalls",
    "addresses",
    "routes",
)
ALLOWED = {
    *(
        ("google_compute_" + k, "management", None)
        for k in ("network", "subnetwork", "router", "router_nat")
    ),
    ("google_container_cluster", "management", None),
    ("google_container_node_pool", "management", None),
    *(("google_artifact_registry_repository", "image_cache", k) for k in CACHES),
    *(("google_service_account", name, key) for name, key in ACCOUNTS.values()),
    *(("google_project_iam_member", "nodes", role) for role in NODE_ROLES),
    *(("google_service_account_iam_member", "workload", k) for k in CONTROLLERS),
}


def _email(ctx, slug):
    return f"{slug}@{ctx['project']}.iam.gserviceaccount.com"


def _ksa(ctx, key):
    return f"serviceAccount:{ctx['project']}.svc.id.goog[{CONTROLLERS[key][1]}]"


def _gcloud(ctx, *args, write=False):
    cfg = ctx["config"]["gcp"]
    require(
        cfg["managementProject"] == ctx["project"] == ctx["info"]["project"]
        and re.fullmatch(cloud.PROJECT_ID, ctx["project"])
        and cfg["region"] == ctx["info"]["region"]
        and cfg["zone"] == ctx["info"]["zone"],
        "Inconsistent management project or location.",
    )
    require(
        not any(
            k.startswith(("CLOUDSDK_API_ENDPOINT_OVERRIDES_", "CLOUDSDK_AUTH_"))
            for k in os.environ
        ),
        "Use the verified operator profile without Google endpoint or credential overrides.",
    )
    env = {
        k: os.environ[k]
        for k in (
            "PATH",
            "HOME",
            "CLOUDSDK_CONFIG",
            "CLOUDSDK_ACTIVE_CONFIG_NAME",
            "SSL_CERT_FILE",
            "REQUESTS_CA_BUNDLE",
            "TMPDIR",
        )
        if k in os.environ
    }
    env.update(
        CLOUDSDK_CORE_DISABLE_PROMPTS="true",
        CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true",
        CLOUDSDK_COMPONENT_MANAGER_DISABLE_UPDATE_CHECK="true",
        CLOUDSDK_CORE_DISABLE_USAGE_REPORTING="true",
    )
    command = [
        "gcloud",
        *args,
        "--account=" + cfg["account"],
        "--project=" + ctx["project"],
        "--quiet",
        "--format=" + ("none" if write else "json"),
    ]
    try:
        # gcloud cluster deletion can purge contexts from KUBECONFIG.
        with tempfile.TemporaryDirectory() as tmp:
            env["KUBECONFIG"] = str(Path(tmp) / "config")
            timeout = 20 if args == _ACCOUNT_LIST else 120
            response = subprocess.run(
                command,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=True,
                timeout=3900 if write else timeout,
            )
        if not write:
            return json.loads(response.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise Problem(
            "Cloud operation incomplete. Recheck the inventory before retrying "
            + " ".join(args[:2])
            + "."
        ) from None
    return None


def _profile(ctx):
    settings = _gcloud(ctx, "config", "list", "--all")
    require(
        not any(settings.get("api_endpoint_overrides", {}).values())
        and not any(
            settings.get("auth", {}).get(k)
            for k in (
                "impersonate_service_account",
                "credential_file_override",
                "access_token_file",
                "disable_credentials",
                "token_host",
            )
        )
        and settings["core"].get("universe_domain", "googleapis.com")
        in (None, "googleapis.com"),
        "Remove Google Cloud profile overrides before operating on the management project.",
    )
    project = _gcloud(ctx, "projects", "describe", ctx["project"])
    require(
        project["projectId"] == ctx["project"]
        and str(project["projectNumber"]) == ctx["number"]
        and project["lifecycleState"] == "ACTIVE",
        "Google CLI resolved a different project.",
    )


def _inventory(ctx):
    _profile(ctx)
    commands = {k: ("compute", *kind.split(), "list") for k, kind in COMPUTE.items()}
    commands.update(
        clusters=("container", "clusters", "list"),
        repositories=(
            "artifacts",
            "repositories",
            "list",
            "--location=" + ctx["info"]["region"],
        ),
        serviceAccounts=_ACCOUNT_LIST,
        policy=("projects", "get-iam-policy", ctx["project"]),
    )

    def read(item):
        category, cmd = item
        rows = (
            _account_inventory(ctx)
            if category == "serviceAccounts" and ctx.get("removed_accounts")
            else _gcloud(ctx, *cmd)
        )
        require(
            isinstance(rows, dict if category == "policy" else list),
            "Invalid Google inventory response.",
        )
        return category, rows

    with ThreadPoolExecutor(max_workers=5) as pool:
        return dict(pool.map(read, commands.items()))


def _instant(value):
    instant = datetime.fromisoformat(value)
    require(instant.tzinfo is not None, "Resource timestamp has no time zone.")
    return instant.astimezone(UTC)


def _created(ctx, row, key="creationTimestamp"):
    # The configured deadline bounds resource creation, not the cleanup command.
    stop = _instant(ctx["config"]["budget"]["stopAtUTC"])
    require(
        ctx["start"] <= _instant(row[key]) <= min(stop, datetime.now(UTC)),
        "Creation time outside the disposable installation window.",
    )


def _identity(category, row):
    if category == "repositories":
        return row["name"] + "@" + row["createTime"]
    key = "uniqueId" if category == "serviceAccounts" else "id"
    value = row[key]
    require(
        isinstance(value, str)
        and value
        and (category == "clusters" or value.isdecimal()),
        "Missing immutable resource identity in " + category + ".",
    )
    return value


def _snapshot(rows):
    """Keep only stable identity fields. Never persist labels, policy members, CA or user metadata."""
    result = {}
    for kind in CATEGORIES:
        resources = {}
        for row in rows[kind]:
            identity = _identity(kind, row)
            require(
                identity not in resources, "Ambiguous cloud inventory in " + kind + "."
            )
            resources[identity] = {
                field: row[field]
                for field in (
                    "name",
                    "email",
                    "createTime",
                    "creationTimestamp",
                    "location",
                    "region",
                    "zone",
                    "ipCidrRange",
                )
                if field in row
            }
        result[kind] = resources
    return result


def _grant(role, member, condition=None):
    return digest(encoded([role, member, condition]))


def _grants(policy):
    return {
        _grant(b["role"], m, b.get("condition"))
        for b in policy["bindings"]
        for m in b["members"]
    }


def baseline(ctx):
    """Capture the management project before the first grant or hosted apply."""
    rows = _inventory(ctx)
    for kind in ("networks", "routers", "subnets", "clusters"):
        require(
            not any(row["name"] == NAME for row in rows[kind]),
            "A management name already exists in "
            + kind
            + ". Use an unused installation target.",
        )
    require(
        not any(
            row["name"].rsplit("/", 1)[-1] in CACHES for row in rows["repositories"]
        ),
        "An image cache name is already occupied.",
    )
    accounts = {_email(ctx, slug) for slug in ACCOUNTS}
    require(
        not accounts.intersection(row["email"] for row in rows["serviceAccounts"]),
        "A management service account already exists.",
    )
    require(
        not any(
            member == "serviceAccount:" + email
            for b in rows["policy"]["bindings"]
            for member in b["members"]
            for email in accounts
        ),
        "A management identity has an existing project grant.",
    )
    return {
        "project": ctx["project"],
        "number": ctx["number"],
        "run": ctx["run_id"],
        "resources": _snapshot(rows),
        "grants": sorted(_grants(rows["policy"])),
    }


def _delta(ctx, before, rows):
    require(
        (before["project"], before["number"], before["run"])
        == (ctx["project"], ctx["number"], ctx["run_id"])
        and set(before["resources"]) == set(CATEGORIES),
        "Invalid installation baseline.",
    )
    current = _snapshot(rows)
    added = {}
    for kind, prior in before["resources"].items():
        require(
            all(current[kind].get(k) == v for k, v in prior.items()),
            "Baseline changed in " + kind + ".",
        )
        added[kind] = [row for row in rows[kind] if _identity(kind, row) not in prior]
    return added


def _project_iam(ctx, before, policy, node_roles=()):
    prior = set(before["grants"])
    current = _grants(policy)
    expected = prior | {
        _grant(role, "serviceAccount:" + _email(ctx, NODE)) for role in node_roles
    }
    managed = {
        _grant(
            role,
            f"serviceAccount:service-{ctx['number']}@gcp-sa-{agent}.iam.gserviceaccount.com",
        ): role
        for role, agent in AGENTS.items()
    }
    require(
        expected <= current and (current - expected) <= managed.keys(),
        "Project IAM drift. Remove temporary access and reconcile unexpected bindings before retirement.",
    )
    return sorted(managed[k] for k in current - expected)


def verify(ctx, baseline):
    """Require exact inventory restoration and account for separately managed service agents."""
    rows = _inventory(ctx)
    diff = _delta(ctx, baseline, rows)
    for kind, extra in diff.items():
        require(
            not extra,
            "Resources remain in "
            + kind
            + ". Recheck billing and inventory before archiving state.",
        )
    return {
        "matched": True,
        "categories": {
            key: {
                "before": len(baseline["resources"][key]),
                "after": len(rows[key]),
                "matched": True,
            }
            for key in CATEGORIES
        },
        "googleManagedAdditions": _project_iam(ctx, baseline, rows["policy"]),
        "otherProjectIAMChanges": 0,
    }


def _state(ctx, raw):
    if raw is None:
        return {}
    require(
        raw["version"] == 4
        and raw["lineage"]
        and type(raw["serial"]) is int
        and raw["serial"] >= 0,
        "Unexpected core state format.",
    )
    state = {}
    for resource in raw["resources"]:
        require(
            resource["mode"] == "managed"
            and not resource.get("module")
            and (resource["type"], resource["name"]) in {k[:2] for k in ALLOWED},
            "Unexpected resource in management core state.",
        )
        for row in resource["instances"]:
            key = resource["type"], resource["name"], row.get("index_key")
            require(
                key in ALLOWED and key not in state and not row.get("deposed"),
                "Unexpected or ambiguous Terraform instance.",
            )
            attrs = row["attributes"]
            require(
                attrs.get("project", ctx["project"]) == ctx["project"],
                "Foreign project in management core state.",
            )
            state[key] = attrs
    return state


def _get(state, kind, name="management", key=None):
    attrs = state.get(("google_" + kind, name, key))
    require(attrs, "Missing Terraform ownership evidence for " + kind + ".")
    return attrs


def _path(value):
    return value.removeprefix("https://www.googleapis.com/compute/v1/").removeprefix(
        "https://compute.googleapis.com/compute/v1/"
    )


def _network(ctx):
    return "projects/" + ctx["project"] + "/global/networks/" + NAME


def _regional(ctx):
    return "projects/" + ctx["project"] + "/regions/" + ctx["info"]["region"]


def _attached(ctx, row):
    return _path(row["network"]) == _network(ctx)


def _single(extra, kind):
    rows = extra[kind]
    require(
        len(rows) <= 1 and all(r["name"] == NAME for r in rows),
        "Unexpected additional " + kind + ".",
    )
    return rows[0] if rows else None


def _cluster(ctx, extra, state, cluster_id, found):
    row = _single(extra, "clusters")
    if not row:
        return
    _created(ctx, row, "createTime")
    tf = _get(state, "container_cluster")
    zone = ctx["info"]["zone"]
    require(
        cluster_id
        and row["id"] == cluster_id == ctx["config"]["clusters"]["management"]
        and row["status"] in ("RUNNING", "ERROR", "DEGRADED")
        and row["location"] == tf["location"] == zone
        and tf["id"] == f"projects/{ctx['project']}/locations/{zone}/clusters/{NAME}"
        and tf["name"] == NAME,
        "GKE identity mismatch or cluster operation in progress.",
    )
    network = row.get("networkConfig", {})
    require(
        _path(row.get("network") or network.get("network", "")) in (NAME, _network(ctx))
        and _path(row.get("subnetwork") or network.get("subnetwork", ""))
        in (NAME, _regional(ctx) + "/subnetworks/" + NAME)
        and row["workloadIdentityConfig"]["workloadPool"]
        == ctx["project"] + ".svc.id.goog",
        "Unexpected cluster network or workload identity pool.",
    )
    endpoints = row["controlPlaneEndpointsConfig"]
    dns = tf["control_plane_endpoints_config"][0]["dns_endpoint_config"][0]["endpoint"]
    ca = (tf.get("master_auth") or [{}])[0].get("cluster_ca_certificate")
    require(
        dns
        and dns == endpoints["dnsEndpointConfig"]["endpoint"]
        and (not ca or ca == row["masterAuth"]["clusterCaCertificate"])
        and not endpoints.get("ipEndpointsConfig", {}).get("enabled"),
        "Cluster endpoint or CA disagrees with core state.",
    )
    seen = set()
    for pool in row.get("nodePools", []):
        name = pool["name"]
        require(
            name in ("management", "default-pool")
            and name not in seen
            and pool["config"]["serviceAccount"] == _email(ctx, NODE),
            "Unrecognized management node pool.",
        )
        if name == "management":
            pstate = _get(state, "container_node_pool")
            require(
                pstate["name"] == name
                and pstate["cluster"] == NAME
                and pstate["location"] == zone,
                "Management pool differs from core state.",
            )
        seen.add(name)
    # GKE owns the control-plane endpoint subnet. It is never a standalone target.
    linked = endpoints.get("ipEndpointsConfig", {}).get("privateEndpointSubnetwork")
    if linked:
        pe = [r for r in extra["subnets"] if _path(r["selfLink"]) == _path(linked)]
        require(len(pe) == 1, "Missing GKE private endpoint subnet.")
        p = pe[0]
        _created(ctx, p)
        require(
            re.fullmatch(r"gke-pf-management-[0-9a-f]{8}-pe-subnet", p["name"])
            and _path(linked) == _regional(ctx) + "/subnetworks/" + p["name"]
            and _attached(ctx, p)
            and p["ipCidrRange"] == ctx["info"]["managementRanges"]["master"]
            and p["description"] == "Control Plane Endpoint Subnetwork"
            and p["purpose"] == "PRIVATE",
            "Unexpected GKE private endpoint subnet.",
        )
        extra["subnets"].remove(p)
    found["clusters"] = cluster_id


def _network_resources(ctx, extra, state, found):
    region = ctx["info"]["region"]
    regional = _regional(ctx)
    subnet = regional + "/subnetworks/" + NAME
    for kind, tf_kind, path, id_fields in (
        ("networks", "network", _network(ctx), ("numeric_id", "network_id")),
        ("subnets", "subnetwork", subnet, ("subnetwork_id",)),
        ("routers", "router", regional + "/routers/" + NAME, ()),
    ):
        row = _single(extra, kind)
        if not row:
            continue
        _created(ctx, row)
        attrs = _get(state, "compute_" + tf_kind)
        require(
            attrs["id"] == _path(row["selfLink"]) == path
            and row["name"] == attrs["name"],
            "Different management resource path.",
        )
        identities = [
            str(attrs[k]) for k in id_fields if str(attrs.get(k, "")).isdecimal()
        ]
        require(
            (identities or attrs.get("creation_timestamp"))
            and all(v == row["id"] for v in identities),
            "Missing or different immutable identity in " + kind + ".",
        )
        if attrs.get("creation_timestamp"):
            require(
                _instant(attrs["creation_timestamp"])
                == _instant(row["creationTimestamp"]),
                "Mismatched creation time in " + kind + ".",
            )
        found[kind] = row["id"]
        if kind == "networks":
            require(
                not row.get("autoCreateSubnetworks") and not row.get("peerings"),
                "Unexpected network associations.",
            )
            continue
        require(
            "networks" in found
            and _attached(ctx, row)
            and _path(row["region"]) == regional,
            "Different network or region.",
        )
        if kind == "subnets":
            require(
                row["ipCidrRange"]
                == attrs["ip_cidr_range"]
                == ctx["info"]["managementRanges"]["nodes"],
                "Unexpected management subnet.",
            )
            continue
        require(
            not any(
                row.get(k)
                for k in ("interfaces", "bgpPeers", "encryptedInterconnectRouter")
            ),
            "Unexpected router attachments.",
        )
        nats = row.get("nats", [])
        if nats:
            cfg = _get(state, "compute_router_nat")
            require(
                len(nats) == 1
                and nats[0]["name"] == cfg["name"] == cfg["router"] == NAME
                and cfg["region"] == region
                and "subnets" in found,
                "Unexpected NAT.",
            )
            nat = nats[0]
            require(
                nat["natIpAllocateOption"] == "AUTO_ONLY"
                and not nat.get("rules")
                and nat["sourceSubnetworkIpRangesToNat"] == "LIST_OF_SUBNETWORKS"
                and len(nat["subnetworks"]) == 1
                and _path(nat["subnetworks"][0]["name"]) == subnet,
                "Foreign NAT subnet, rule or address type.",
            )
            found["nat"] = found["routers"]


def _dependencies(ctx, extra, found):
    """Provider-owned children are never standalone targets, even when partially deleted."""
    for key, objects in extra.items():
        if key not in {
            "networks",
            "routers",
            "subnets",
            "clusters",
            "repositories",
            "serviceAccounts",
            *GENERATED,
        }:
            require(
                not objects,
                "Unexpected additional " + key + ". Check for deployed services.",
            )
    for kind in GENERATED:
        for row in extra[kind]:
            _created(ctx, row)
            if kind == "routes":
                require(
                    "networks" in found
                    and _attached(ctx, row)
                    and row["name"].startswith("default-route-"),
                    "Unexpected route.",
                )
            elif kind == "addresses":
                require(
                    "nat" in found
                    and _path(row["region"]) == _regional(ctx)
                    and row["name"].startswith("nat-auto-ip-")
                    and row["addressType"] == "EXTERNAL",
                    "Unexpected external address.",
                )
            elif kind == "firewalls":
                require(
                    "clusters" in found
                    and _attached(ctx, row)
                    and row["name"].startswith(
                        "gke-" + NAME + "-" + found["clusters"][:8] + "-"
                    ),
                    "Unexpected firewall rule.",
                )
            else:
                require(
                    "clusters" in found
                    and re.fullmatch(
                        r"gke-pf-management-(?:default-pool|management)-[a-f0-9]{8}(?:-[a-z0-9]+)?",
                        row["name"],
                    ),
                    "Unexpected " + kind + " during retirement.",
                )
                if kind != "templates":
                    require(
                        _path(row["zone"])
                        == f"projects/{ctx['project']}/zones/{ctx['info']['zone']}",
                        "Unexpected node location.",
                    )
                if kind == "instances":
                    require(
                        len(row["networkInterfaces"]) == 1
                        and _attached(ctx, row["networkInterfaces"][0])
                        and [s["email"] for s in row["serviceAccounts"]]
                        == [_email(ctx, NODE)]
                        and len(row["disks"]) == 1
                        and row["disks"][0]["boot"]
                        and row["disks"][0]["autoDelete"],
                        "Unexpected node owner, network or attached storage.",
                    )
                if kind == "disks":
                    require(
                        any(
                            v["name"] == row["name"]
                            and _path(v["disks"][0]["source"]) == _path(row["selfLink"])
                            for v in extra["instances"]
                        ),
                        "Unrelated persistent disk.",
                    )


def _registries(ctx, extra, state, found):
    region = ctx["info"]["region"]
    for row in extra["repositories"]:
        name = row["name"].rsplit("/", 1)[-1]
        require(name in CACHES and name not in found, "Unexpected regional registry.")
        _created(ctx, row, "createTime")
        tf = _get(state, "artifact_registry_repository", "image_cache", name)
        require(
            tf["id"]
            == row["name"]
            == f"projects/{ctx['project']}/locations/{region}/repositories/{name}"
            and tf["location"] == region
            and tf["repository_id"] == name
            and _instant(tf["create_time"]) == _instant(row["createTime"]),
            "Remote registry path or immutable creation time changed.",
        )
        require(
            row["mode"] == "REMOTE_REPOSITORY"
            and row["format"] == "DOCKER"
            and row["remoteRepositoryConfig"]["commonRepository"]["uri"].rstrip("/")
            == CACHES[name],
            "Registry source or type changed.",
        )
        found[name] = row["createTime"]


def _account_policy(ctx, slug, uid, state, found):
    email = _email(ctx, slug)
    require(
        not _gcloud(
            ctx,
            "iam",
            "service-accounts",
            "keys",
            "list",
            "--iam-account=" + email,
            "--managed-by=user",
        ),
        "An installation service account has user-managed keys.",
    )
    policy = _gcloud(ctx, "iam", "service-accounts", "get-iam-policy", email)
    bindings = policy.get("bindings", [])
    if not bindings:
        return
    key = ACCOUNTS[slug][1]
    require(
        key and len(bindings) == 1, "Unexpected grants on a management service account."
    )
    grant = bindings[0]
    tf = _get(state, "service_account_iam_member", "workload", key)
    require(
        not grant.get("condition")
        and grant["role"] == tf["role"] == WORKLOAD_ROLE
        and grant["members"] == [tf["member"]] == [_ksa(ctx, key)]
        and tf["service_account_id"]
        == f"projects/{ctx['project']}/serviceAccounts/{email}",
        "Workload identity grant differs from core state.",
    )
    found["ksa-" + key] = uid


def _accounts(ctx, extra, state, policy, before, found):
    for row in extra["serviceAccounts"]:
        slug = row["email"].split("@", 1)[0]
        require(
            slug in ACCOUNTS
            and slug not in found
            and row["email"] == _email(ctx, slug)
            and row["projectId"] == ctx["project"],
            "Unexpected additional service account.",
        )
        tf = _get(state, "service_account", *ACCOUNTS[slug])
        require(
            tf["email"] == row["email"] and str(tf["unique_id"]) == row["uniqueId"],
            "Installation service account was replaced.",
        )
        found[slug] = row["uniqueId"]
        _account_policy(ctx, slug, row["uniqueId"], state, found)
    roles = set()
    member = "serviceAccount:" + _email(ctx, NODE)
    for binding in policy["bindings"]:
        if member in binding["members"]:
            role = binding["role"]
            require(
                NODE in found
                and role in NODE_ROLES
                and role not in roles
                and not binding.get("condition"),
                "Unexpected grants on the node identity.",
            )
            tf = _get(state, "project_iam_member", "nodes", role)
            require(
                tf["member"] == member
                and tf["role"] == role
                and not tf.get("condition"),
                "Missing node grant ownership proof.",
            )
            roles.add(role)
            found[role] = found[NODE]
    _project_iam(ctx, before, policy, roles)


def inspect(ctx, baseline, raw_state, cluster_id):
    """Return the exact remaining owned resources. Call again before each approved action."""
    state = _state(ctx, raw_state)
    end = time.monotonic() + 300
    while True:
        rows = _inventory(ctx)
        extra = _delta(ctx, baseline, rows)
        # When GKE has finished deleting the control plane, its generated resources
        # may still be draining. Never issue direct deletes for those leftovers.
        draining = (
            not extra["clusters"]
            and cluster_id
            and ("google_container_cluster", "management", None) in state
            and (
                any(
                    extra[k]
                    for k in ("instances", "disks", "groups", "templates", "firewalls")
                )
                or any(r["name"].endswith("-pe-subnet") for r in extra["subnets"])
            )
        )
        if not draining:
            break
        require(
            time.monotonic() < end,
            "GKE dependents remain. Check inventory before resuming retirement.",
        )
        time.sleep(10)
    found = {}
    _cluster(ctx, extra, state, cluster_id, found)
    _network_resources(ctx, extra, state, found)
    _registries(ctx, extra, state, found)
    _dependencies(ctx, extra, found)
    _accounts(ctx, extra, state, rows["policy"], baseline, found)
    require(
        "clusters" not in found or {"networks", "subnets", NODE} <= found.keys(),
        "Management cluster ownership chain is incomplete.",
    )
    return found


def _commands(ctx, found):
    """Use only fixed names and checked numeric IDs. Keep deletion scoped to the approved service accounts."""
    zone = ctx["info"]["zone"]
    region = ctx["info"]["region"]
    regional = "--region=" + region
    router = "--router=" + NAME
    cmds = {
        "clusters": ("container", "clusters", "delete", NAME, "--zone=" + zone),
        "nat": ("compute", "routers", "nats", "delete", NAME, router, regional),
        "routers": ("compute", "routers", "delete", NAME, regional),
        "subnets": ("compute", "networks", "subnets", "delete", NAME, regional),
        "networks": ("compute", "networks", "delete", NAME),
    }
    for name in CACHES:
        cmds[name] = (
            "artifacts",
            "repositories",
            "delete",
            name,
            "--location=" + region,
        )
    for role in NODE_ROLES:
        cmds[role] = (
            "projects",
            "remove-iam-policy-binding",
            ctx["project"],
            "--member=serviceAccount:" + _email(ctx, NODE),
            "--role=" + role,
            "--condition=None",
        )
    for key in CONTROLLERS:
        cmds["ksa-" + key] = (
            "iam",
            "service-accounts",
            "remove-iam-policy-binding",
            found.get("ksa-" + key),
            "--member=" + _ksa(ctx, key),
            "--role=" + WORKLOAD_ROLE,
            "--condition=None",
        )
    return cmds


def actions(ctx, found):
    # Account deletes use the IAM API. Never hand gcloud an email-based delete.
    order = (*_commands(ctx, found), *ACCOUNTS)
    require(found.keys() <= set(order), "Unknown retirement target.")
    return [key for key in order if key in found]


def _recheck(ctx, key, identity):
    """Narrow the interval between the last full inventory and the name-based Google operation."""
    zone = "--zone=" + ctx["info"]["zone"]
    region = "--region=" + ctx["info"]["region"]
    descriptions = {
        "clusters": ("container", "clusters", "describe", NAME, zone),
        "routers": ("compute", "routers", "describe", NAME, region),
        "subnets": ("compute", "networks", "subnets", "describe", NAME, region),
        "networks": ("compute", "networks", "describe", NAME),
    }
    if key in descriptions or key == "nat":
        row = _gcloud(ctx, *descriptions["routers" if key == "nat" else key])
        if key in ("nat", "routers"):
            expected = [NAME] if key == "nat" else []
            require(
                [n["name"] for n in row.get("nats", [])] == expected,
                "Router attachments changed.",
            )
        actual = row["id"]
    elif key in CACHES:
        row = _gcloud(
            ctx,
            "artifacts",
            "repositories",
            "describe",
            key,
            "--location=" + ctx["info"]["region"],
        )
        # Some SDK commands normalize RFC3339 offsets between list and describe.
        require(
            row["name"]
            == f"projects/{ctx['project']}/locations/{ctx['info']['region']}/repositories/{key}",
            "Unexpected regional registry.",
        )
        actual = identity if _instant(row["createTime"]) == _instant(identity) else None
    else:
        slug = (
            NODE
            if key in NODE_ROLES
            else CONTROLLERS[key[4:]][0]
            if key.startswith("ksa-")
            else key
        )
        email = _email(ctx, slug)
        require(identity.isdecimal(), "Expected a numeric account identity.")
        row = _gcloud(ctx, "iam", "service-accounts", "describe", email)
        require(row["email"] == email, "Management account name changed.")
        actual = row["uniqueId"]
    require(
        identity and actual == identity,
        "Cloud identity changed before deletion. Review a new plan.",
    )


class AccountPrecheckFailed(Problem):
    """No account delete was submitted, or IAM definitively refused it."""


class _ReadUnavailable(Exception):
    """A sanitized read failure. Retry the observation only."""


def _account_url(ctx, key, uid):
    require(
        key in ACCOUNTS
        and isinstance(uid, str)
        and re.fullmatch(r"[1-9][0-9]*", uid)
        and ctx["project"] == ctx["config"]["gcp"]["managementProject"]
        and re.fullmatch(cloud.PROJECT_ID, ctx["project"]),
        "Invalid project or numeric service account identity.",
    )
    return cloud.IAM + "projects/" + ctx["project"] + "/serviceAccounts/"


def _check_account_row(ctx, key, uid, row):
    require(
        isinstance(row, dict)
        and row.get("uniqueId") == uid
        and row.get("email") == _email(ctx, key)
        and row.get("projectId") == ctx["project"],
        f"Account {key} was replaced or its project or email changed. Stop and review ownership.",
    )


def _lookup_account(ctx, key, uid, by):
    """A scoped 404 is the only absence signal. Never print response bodies."""
    url = _account_url(ctx, key, uid) + by
    try:
        response = ctx["reader"].session.request(
            "GET",
            url,
            allow_redirects=False,
            timeout=10,
            params={"fields": "projectId,email,uniqueId"},
        )
        status = response.status_code
        if status == 404:
            return False
        if status != 200:
            if type(status) is int and 100 <= status <= 599:
                raise _ReadUnavailable(f"IAM GET returned HTTP {status}")
            raise _ReadUnavailable("Invalid IAM status")
        row = response.json()
    except _ReadUnavailable:
        raise
    except Exception:  # noqa: BLE001 - keep transport details and response contents private
        raise _ReadUnavailable("IAM GET response unavailable") from None
    _check_account_row(ctx, key, uid, row)
    return True


def _listed(ctx, key, uid, rows):
    """Catch both a reassigned email and a numeric ID in a different account."""
    email = _email(ctx, key)
    seen = False
    for row in rows:
        require(
            isinstance(row, dict) and row.get("uniqueId") and row.get("email"),
            "Incomplete account inventory.",
        )
        if row["uniqueId"] == uid or row["email"] == email:
            require(not seen, "Duplicate account in inventory.")
            _check_account_row(ctx, key, uid, row)
            seen = True
    return seen


def _account_inventory(ctx):
    """An older replica can list a confirmed deletion on the next full inventory.

    Re-read the list rather than silently dropping rows or fetching keys for a
    missing account. A different UID for the email always fails immediately.
    """
    for pause in _ACCOUNT_PAUSES:
        if pause:
            time.sleep(pause)
        try:
            rows = _gcloud(ctx, *_ACCOUNT_LIST)
        except Problem:
            continue
        require(isinstance(rows, list), "Incomplete account inventory.")
        if not any(
            _listed(ctx, key, uid, rows) for key, uid in ctx["removed_accounts"].items()
        ):
            return rows
    raise Problem(
        "Account list failed or still contains a confirmed deletion. "
        "Check IAM propagation and preview again with the same journal."
    )


def _confirm_account(ctx, key, uid, status):
    """Reconcile a single submission or an existing intent without another DELETE."""
    _account_url(ctx, key, uid)
    submission = "prior request" if status is None else "response unavailable"
    if type(status) is int and 100 <= status <= 599:
        submission = f"HTTP {status}"
    for attempt, pause in enumerate(_ACCOUNT_PAUSES, 1):
        if pause:
            time.sleep(pause)
        try:
            by_id = _lookup_account(ctx, key, uid, uid)
            by_name = _lookup_account(ctx, key, uid, _email(ctx, key))
            try:
                rows = _gcloud(ctx, *_ACCOUNT_LIST)
            except Problem:
                raise _ReadUnavailable("Account list unavailable") from None
            require(isinstance(rows, list), "Incomplete account inventory.")
            listed = _listed(ctx, key, uid, rows)
        except _ReadUnavailable as exc:
            last = str(exc)
            continue
        if not (by_id or by_name or listed):
            ctx.setdefault("removed_accounts", {})[key] = uid
            return {
                "submission": submission,
                "readbacks": attempt,
                "confirmedAbsent": True,
            }
        if by_id and by_name and listed:
            if status in (400, 401, 403):
                raise AccountPrecheckFailed(
                    f"IAM refused deletion of {key} ({submission}). The same account is present. "
                    "Check the request and operator permissions, then review the preview again."
                )
            last = "The approved account is still present"
        else:
            last = "Account lookups and inventory disagree during propagation"
    raise Problem(
        f"Account {key} deletion is pending ({submission}). {last}. "
        "Check the numeric ID in the audit log and preview again after propagation. "
        "No delete was retried."
    )


def confirm_account_absent(ctx, key, uid):
    """Verify a previous process's pending account deletion using reads only."""
    _profile(ctx)
    return _confirm_account(ctx, key, uid, None)


def _delete_account(ctx, key, uid, before_submit):
    """Separate preflight rejection from a request with an unknown outcome."""
    try:
        from google.auth.transport.requests import AuthorizedSession

        url = _account_url(ctx, key, uid) + uid
        _profile(ctx)
        email = _email(ctx, key)
        keys = _gcloud(
            ctx,
            "iam",
            "service-accounts",
            "keys",
            "list",
            "--iam-account=" + email,
            "--managed-by=user",
        )
        policy = _gcloud(ctx, "iam", "service-accounts", "get-iam-policy", email)
        require(
            keys == []
            and isinstance(policy, dict)
            and policy.get("bindings", []) == [],
            "Account keys or grants changed before deletion.",
        )
        require(
            _lookup_account(ctx, key, uid, uid)
            and _lookup_account(ctx, key, uid, email),
            "The approved account no longer resolves by both ID and email.",
        )
        # A fresh session uses the verified ADC identity with auth replay disabled.
        session = AuthorizedSession(
            ctx["reader"].session.credentials, max_refresh_attempts=0
        )
    except (Problem, _ReadUnavailable) as exc:
        raise AccountPrecheckFailed(
            f"Account {key} precheck failed. No delete submitted. {exc}"
        ) from None
    except Exception:  # noqa: BLE001 - redact client setup failures
        raise AccountPrecheckFailed(
            f"Account {key} precheck failed. Check the operator session. No delete submitted."
        ) from None

    with session:
        if before_submit is not None:
            before_submit()
        try:
            status = session.request(
                "DELETE", url, allow_redirects=False, timeout=30
            ).status_code
        except Exception:  # noqa: BLE001 - transport failure may follow submission
            status = 0
    return _confirm_account(ctx, key, uid, status)


def delete(ctx, key, found, *, before_submit=None):
    """Execute exactly the first approved remaining action. Caller fences state and records completion."""
    order = actions(ctx, found)
    require(order and key == order[0], "Retirement target missing or out of order.")
    if key in ACCOUNTS:
        return _delete_account(ctx, key, found[key], before_submit)
    _profile(ctx)
    _recheck(ctx, key, found[key])
    _gcloud(ctx, *_commands(ctx, found)[key], write=True)
    return None

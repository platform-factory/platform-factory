"""Read-only Google Cloud prerequisites for the management and workload planes.

Only fixed Google API origins are used. Never forward service errors or labels
containing account identifiers to the diagnostic report.
"""

import re
import subprocess
import time
from datetime import UTC, date, datetime
from math import isfinite
from urllib.parse import quote

CRM = "https://cloudresourcemanager.googleapis.com/v3/"
BILLING = "https://cloudbilling.googleapis.com/v1/"
USAGE = "https://serviceusage.googleapis.com/"
QUOTAS = "https://cloudquotas.googleapis.com/v1/"
IAM = "https://iam.googleapis.com/v1/"
STORAGE = "https://storage.googleapis.com/storage/v1/b/"
USER = "https://www.googleapis.com/oauth2/v2/userinfo"
IDENTITY = "https://cloudidentity.googleapis.com/v1/"
SERVICES = {
    "artifactregistry",
    "cloudresourcemanager",
    "compute",
    "container",
    "iam",
    "iamcredentials",
    "logging",
    "monitoring",
}
PROJECT_ID = r"[a-z][a-z0-9-]{4,28}[a-z0-9]"
ORG_METRIC = "cloudresourcemanager.googleapis.com/projects_count"


class Unavailable(Exception):
    """Missing or ambiguous evidence."""


class Denied(Unavailable):
    """Request refused. Do not copy the response body to evidence."""


class Missing(Unavailable):
    """No matching resource was found."""


class Mismatch(Exception):
    """The observed resource contradicts the intended configuration."""


def require(condition):
    if not condition:
        raise Mismatch


def single(items):
    rows = list(items)
    if len(rows) != 1:
        raise Unavailable
    return rows[0]


class Reader:
    """GET plus Resource Manager's two read-only POST methods."""

    def __init__(self, session):
        self.session = session

    def read(self, url, *, body=None, **params):
        if body is not None:
            require(
                url.startswith(CRM)
                and url.endswith((":testIamPermissions", ":getIamPolicy"))
            )
        for pause in (0, 2, 8):
            if pause:
                time.sleep(pause)
            r = self.session.request(
                "GET" if body is None else "POST",
                url,
                params=params,
                json=body,
                allow_redirects=False,
                timeout=20,
            )
            if r.status_code not in (429, 500, 502, 503, 504):
                break
        if r.status_code in (401, 403):
            raise Denied
        if r.status_code == 404:
            raise Missing
        if r.status_code != 200:
            raise Unavailable
        obj = r.json()
        if not isinstance(obj, dict) or "error" in obj:
            raise Unavailable
        return obj

    def pages(self, url, field, **params):
        seen = set()
        while True:
            data = self.read(url, **params)
            rows = data.get(field, [])
            if not isinstance(rows, list):
                raise Unavailable
            yield from rows
            token = data.get("nextPageToken")
            if not token:
                return
            if token in seen or len(seen) >= 500:
                raise Unavailable
            seen.add(token)
            params["pageToken"] = token


def _connect(account):
    # Compare the CLI selection with the actual ADC identity, not a filename.
    active = subprocess.check_output(
        [
            "gcloud",
            "auth",
            "list",
            "--filter=status:ACTIVE",
            "--format=value(account)",
            "--quiet",
        ],
        stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=20,
    ).split()
    require(active == [account])
    # An override or impersonation configuration can make the effective
    # CLI principal differ from the identity selected in `auth list`.
    import google.auth
    import requests
    from google.auth.transport.requests import AuthorizedSession

    cli = subprocess.check_output(
        ["gcloud", "auth", "print-access-token", "--quiet"],
        stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=30,
    ).strip()
    require(cli and "\n" not in cli)
    response = requests.get(
        USER,
        headers={"Authorization": "Bearer " + cli},
        allow_redirects=False,
        timeout=15,
    )
    if not response.ok:
        raise Denied
    user = response.json()
    require(user["email"] == account and user["verified_email"] is True)
    credentials, _ = google.auth.default(
        scopes=[
            "https://www.googleapis.com/auth/cloud-platform",
            "https://www.googleapis.com/auth/userinfo.email",
        ]
    )
    return Reader(AuthorizedSession(credentials))


def _operator(api, account):
    who = api.read(USER)
    require(who["verified_email"] is True and who["email"] == account)
    return "CLI and verified application credentials match the expected operator."


def _organization(api, org, domain):
    require(re.fullmatch(r"organizations/[1-9][0-9]*", org))
    row = api.read(CRM + org)
    require(
        row["name"] == org and row["state"] == "ACTIVE" and row["displayName"] == domain
    )
    return "The active organization's numeric identity and domain match."


def _project(api, org, name, folder_id):
    require(re.fullmatch(PROJECT_ID, name))
    project = api.read(CRM + "projects/" + name)
    require(project["state"] == "ACTIVE" and project["projectId"] == name)
    require(re.fullmatch(r"projects/[1-9][0-9]*", project["name"]))
    parent = project["parent"]
    # The management and artifact projects must be outside the controller's folder.
    for _ in range(11):
        if parent == org:
            return (
                "Active in the selected organization and outside the workload folder.",
                project["name"],
            )
        require(
            re.fullmatch(r"folders/[1-9][0-9]*", parent)
            and parent != f"folders/{folder_id}"
        )
        row = api.read(CRM + parent)
        require(row["name"] == parent and row["state"] == "ACTIVE")
        parent = row["parent"]
    raise Unavailable


def _linked_account(api, project):
    row = api.read(BILLING + f"projects/{project}/billingInfo")
    require(row["projectId"] == project and row["billingEnabled"] is True)
    aid = row["billingAccountName"]
    require(re.fullmatch(r"billingAccounts/[0-9A-Z-]+", aid))
    return aid


def _billing(api, org, project):
    aid = _linked_account(api, project)
    account = api.read(BILLING + aid)
    require(
        account["name"] == aid and account["parent"] == org and account["open"] is True
    )
    return (
        "Management is linked to an open billing account owned by the selected organization.",
        aid,
    )


def _artifact(api, gcp, project, account):
    require(_linked_account(api, gcp["artifactProject"]) == account)
    path = project + "/services/artifactregistry.googleapis.com"
    row = api.read(USAGE + "v1/" + path)
    require(row["name"] == path and row["state"] == "ENABLED")
    return "The artifact project has the intended billing link and registry service."


def _capacity(limit, used, planned, label):
    needed = len(planned - used)
    detail = (
        f"{label} limit {limit}, {len(used)} counted, {needed} additional required."
    )
    return detail, None, "pass" if len(used) + needed <= limit else "fail"


def _links(api, account, gcp, planned):
    rows = list(api.pages(BILLING + account + "/projects", "projectBillingInfo"))
    if any(
        r.get("billingAccountName") != account or r.get("billingEnabled") is not True
        for r in rows
    ):
        raise Unavailable
    linked = {r["projectId"] for r in rows}
    if gcp["managementProject"] not in linked or len(linked) != len(rows):
        raise Unavailable
    limit = gcp.get("billingLinkLimit")
    try:
        age = (
            datetime.now(UTC).date() - date.fromisoformat(gcp["billingLimitAsOf"])
        ).days
    except (ValueError, TypeError, KeyError):
        age = -1
    if type(limit) is not int or limit <= 0 or not 0 <= age <= 30:
        detail = (
            f"Active billing links {len(linked)}, additional required {len(planned - linked)}. "
            "The maximum is missing or out of date."
        )
        return detail, None, "unknown"
    return _capacity(limit, linked, planned, "Attested billing link")


def _inventory(api, org):
    # List every level. A root project count alone is not organization usage.
    todo, seen, projects = [org], set(), {}
    while todo:
        parent = todo.pop()
        if parent in seen or len(seen) >= 500:
            raise Unavailable
        seen.add(parent)
        for kind in ("projects", "folders"):
            for row in api.pages(CRM + kind, kind, parent=parent, showDeleted="true"):
                if row["parent"] != parent or not row["state"]:
                    raise Unavailable
                if kind == "folders":
                    if not re.fullmatch(r"folders/[1-9][0-9]*", row["name"]):
                        raise Unavailable
                    todo.append(row["name"])
                else:
                    if row["projectId"] in projects:
                        raise Unavailable
                    require(re.fullmatch(r"projects/[1-9][0-9]*", row["name"]))
                    projects[row["projectId"]] = (parent, row["state"], row["name"])
    return (
        f"Listed {len(projects)} projects including pending deletions and {len(seen) - 1} folders.",
        projects,
    )


def _project_limit(api, org, inventory, planned, management):
    if management not in inventory:
        raise Unavailable
    url = f"{QUOTAS}{org}/locations/global/services/cloudresourcemanager.googleapis.com/quotaInfos"
    row = single(
        q for q in api.pages(url, "quotaInfos") if q.get("metric") == ORG_METRIC
    )
    dimensions = single(row["dimensionsInfos"])
    if dimensions.get("dimensions") or dimensions["applicableLocations"] != ["global"]:
        raise Unavailable
    limit = dimensions["details"]["value"]
    if not re.fullmatch("[0-9]+", str(limit)):
        raise Unavailable
    return _capacity(int(limit), set(inventory), planned, "Organization project")


def _permission_report(api, org, folder):
    wanted = ["resourcemanager.projects.create", "resourcemanager.folders.create"]
    grants = api.read(CRM + org + ":testIamPermissions", body={"permissions": wanted})
    missing = [role for role in wanted if role not in grants.get("permissions", [])]
    if missing:
        status = "fail" if not folder and wanted[1] in missing else "warn"
        return (
            "Operator lacks " + ", ".join(missing) + " at organization root.",
            None,
            status,
        )
    return "Operator can create projects and folders at organization root."


def _folder(api, org, folder_id):
    if not folder_id:
        return "No isolated workload folder is configured.", None, "fail"
    require(re.fullmatch(r"[1-9][0-9]*", folder_id))
    name = "folders/" + folder_id
    parent = name
    for _ in range(10):
        row = api.read(CRM + parent)
        require(row["name"] == parent and row["state"] == "ACTIVE")
        if row["parent"] == org:
            return "Active workload folder belongs to the intended organization.", name
        parent = row["parent"]
        require(re.fullmatch(r"folders/[1-9][0-9]*", parent))
    raise Unavailable


def _placement(inventory, folder, workloads):
    require(
        not any(
            row[0] == folder and pid not in workloads for pid, row in inventory.items()
        )
    )
    found = workloads.intersection(inventory)
    require(all(inventory[p][:2] == (folder, "ACTIVE") for p in found))
    if found:
        return (
            f"{len(found)} planned workload project IDs already exist. Verify ownership before replay.",
            None,
            "warn",
        )
    return "No planned workload ID is visible. Global name availability is unreserved."


def _groups(api, config):
    mapped = config.get("groups", {})
    if not mapped:
        return "No human access is mapped for this pilot.", None, "warn"
    domain = config["gcp"]["domain"]
    expected = {
        d["ownerGroup"]
        for d in config["registry"]["domains"]
        if set(d["environments"]).intersection(config["environments"])
    }
    require(expected <= set(mapped) and len(set(mapped.values())) == len(mapped))
    umbrella = api.read(
        IDENTITY + "groups:lookup", **{"groupKey.id": "gke-security-groups@" + domain}
    )["name"]
    require(re.fullmatch("groups/[a-zA-Z0-9_-]+", umbrella))
    for owner in sorted(expected):
        email = mapped[owner]
        require(email.endswith("@" + domain))
        group = api.read(IDENTITY + "groups:lookup", **{"groupKey.id": email})["name"]
        require(group != umbrella and re.fullmatch("groups/[a-zA-Z0-9_-]+", group))
        details = api.read(IDENTITY + group)
        require(details["groupKey"]["id"] == email)
        membership = api.read(
            IDENTITY + umbrella + "/memberships:lookup", **{"memberKey.id": email}
        )["name"]
        require(membership.startswith(umbrella + "/memberships/"))
    return "Mapped tenant groups resolve as direct members of the GKE security group."


def _grants(api, target, member):
    if target.startswith("folders/"):
        policy = api.read(
            CRM + target + ":getIamPolicy",
            body={"options": {"requestedPolicyVersion": 3}},
        )
        expected = {"roles/compute.xpnAdmin", "roles/resourcemanager.projectCreator"}
    else:
        policy = api.read(
            BILLING + target + ":getIamPolicy", **{"options.requestedPolicyVersion": 3}
        )
        expected = {"roles/billing.user"}
    direct = {
        b["role"]
        for b in policy.get("bindings", [])
        if not b.get("condition") and member in b.get("members", [])
    }
    missing = expected - direct
    if missing:
        return (
            "Controller lacks direct " + ", ".join(sorted(missing)) + ".",
            None,
            "fail",
        )
    return "Controller has the required direct bindings."


def _service_account(api, project, name):
    email = f"{name}@{project}.iam.gserviceaccount.com"
    url = IAM + f"projects/{project}/serviceAccounts/{email}"
    item = api.read(url)
    require(
        item["projectId"] == project
        and item["email"] == email
        and not item.get("disabled")
    )
    require(not api.read(url + "/keys", keyTypes="USER_MANAGED").get("keys"))
    return f"{name} is active and has no user-managed keys."


def _bucket(api, gcp, project):
    name = gcp["stateBucket"]
    require(name == gcp["managementProject"] + "-state")
    path = STORAGE + quote(name, safe="")
    meta = api.read(path, fields="name,projectNumber,versioning")
    require(
        meta["name"] == name and "projects/" + str(meta["projectNumber"]) == project
    )
    require(meta.get("versioning", {}).get("enabled") is True)
    policy = api.read(path + "/iam", optionsRequestedPolicyVersion=3)
    deployer = (
        "serviceAccount:pf-deployer@"
        + gcp["managementProject"]
        + ".iam.gserviceaccount.com"
    )
    bindings = policy.get("bindings", [])
    require(
        not any(
            {"allUsers", "allAuthenticatedUsers"}.intersection(b["members"])
            for b in bindings
        )
    )
    direct = any(
        b["role"] in {"roles/storage.objectAdmin", "roles/storage.objectUser"}
        and not b.get("condition")
        and deployer in b["members"]
        for b in bindings
    )
    if not direct:
        return (
            "Versioned bucket found. Scoped deployer object access is unconfirmed.",
            None,
            "unknown",
        )
    return "Expected versioned state bucket with a direct deployer object grant and no public binding."


def _services(api, project):
    enabled = set()
    for s in api.pages(
        USAGE + f"v1/{project}/services", "services", filter="state:ENABLED"
    ):
        require(
            s["name"].startswith(project + "/services/") and s["state"] == "ENABLED"
        )
        enabled.add(s["name"].rsplit("/", 1)[1].removesuffix(".googleapis.com"))
    missing = SERVICES - enabled
    if missing:
        return (
            "Enable " + ", ".join(sorted(missing)) + " in the management project.",
            enabled,
            "fail",
        )
    return "All required management APIs are enabled.", enabled


def _limit(rows, service, metric, dimensions):
    """A dimensionless default is never a substitute for an explicit regional bucket."""
    unit = "1/{project}" + "".join("/{" + key + "}" for key in dimensions)
    row = single(
        r for r in rows if r["metric"] == service + ".googleapis.com/" + metric
    )
    expected = "GBy" if metric.endswith("_storage") else "1"
    if row["unit"] != expected:
        raise Unavailable
    limit = single(item for item in row["consumerQuotaLimits"] if item["unit"] == unit)
    bucket = single(
        b for b in limit["quotaBuckets"] if b.get("dimensions", {}) == dimensions
    )
    raw = bucket["effectiveLimit"]
    if not re.fullmatch(r"[0-9]+", str(raw)):
        raise Unavailable
    return int(raw)


def _limits(api, project, gcp, service, management):
    url = (
        USAGE
        + f"v1beta1/{project}/services/{service}.googleapis.com/consumerQuotaMetrics"
    )
    rows = list(api.pages(url, "metrics", pageSize=200, view="FULL"))
    region, zone = {"region": gcp["region"]}, {"zone": gcp["zone"]}
    if service == "compute":
        # One temporary/surge node above two permanent two-vCPU nodes.
        floors = {
            "cpus": (region, 6),
            "cpus_all_regions": ({}, 6),
            "instances": (region, 3),
            "regional_in_use_addresses": (region, 1),
            "networks": ({}, 1),
            "routers": ({}, 1),
            "subnetworks": ({}, 1),
            "firewalls": ({}, 1),
        }
        if management:
            floors["ssd_total_storage"] = (region, 90)
    elif management:
        floors = {"clusters_per_zone": (zone, 1)}
    else:
        floors = {"clusters_per_region": (region, 1)}
    limits, missing, low = {}, [], []
    for metric, (dimension, minimum) in floors.items():
        try:
            limits[metric] = _limit(rows, service, metric, dimension)
        except (Unavailable, KeyError, TypeError):
            missing.append(metric)
            continue
        if limits[metric] < minimum:
            low.append(f"{metric} {limits[metric]} < {minimum}")
    if low:
        return (
            "Quota is below the required floor for " + ", ".join(low) + ".",
            None,
            "fail",
        )
    if missing:
        return (
            "Quota evidence is incomplete for " + ", ".join(missing) + ".",
            None,
            "unknown",
        )
    if service == "compute":
        detail = (
            f"CPU ceilings {limits['cpus']} regional and {limits['cpus_all_regions']} "
            "across regions. Floor 6 including transient capacity."
        )
    else:
        detail = f"Cluster ceiling {next(iter(limits.values()))} at the requested location. Floor 1."
    return detail + " Limits do not measure free capacity.", limits


def _available(api, gcp, compute, container):
    """Fresh bootstrap only. Count observed usage at both CPU scopes."""
    pid = gcp["managementProject"]
    base = f"https://compute.googleapis.com/compute/v1/projects/{pid}"
    region = gcp["region"]
    regional = api.read(base + "/regions/" + region, fields="quotas")["quotas"]
    global_rows = api.read(base, fields="quotas")["quotas"]
    for rows, metric, cap, minimum in (
        (regional, "CPUS", "cpus", 6),
        (global_rows, "CPUS_ALL_REGIONS", "cpus_all_regions", 6),
        (regional, "IN_USE_ADDRESSES", "regional_in_use_addresses", 1),
        (regional, "SSD_TOTAL_GB", "ssd_total_storage", 90),
        (global_rows, "NETWORKS", "networks", 1),
    ):
        item = single(row for row in rows if row["metric"] == metric)
        limit, used = float(item["limit"]), float(item["usage"])
        if not (isfinite(limit) and isfinite(used) and 0 <= used <= limit):
            raise Unavailable
        if min(limit, compute[cap]) - used < minimum:
            return f"Insufficient free {metric} for fresh bootstrap.", None, "fail"
    url = f"https://container.googleapis.com/v1/projects/{pid}/locations/{gcp['zone']}/clusters"
    data = api.read(url, fields="clusters(name),missingZones")
    if data.get("missingZones"):
        raise Unavailable
    if len(data.get("clusters", [])) >= container["clusters_per_zone"]:
        return "No free zonal cluster slot.", None, "fail"
    return "Compute usage and GKE inventory fit the initial capacity screen. No capacity is reserved."


class Report:
    def __init__(self):
        self.rows = []

    def add(self, code, status, detail, remedy=""):
        self.rows.append(
            {"id": "gcp." + code, "status": status, "detail": detail, "remedy": remedy}
        )

    def probe(self, code, remedy, fn, *args):
        try:
            result = fn(*args)
            if isinstance(result, str):
                result = (result,)
            detail, value, status = result + (None,) * (3 - len(result))
            self.add(
                code,
                status or "pass",
                detail,
                remedy if status and status != "pass" else "",
            )
            return value
        except Denied:
            self.add(code, "unknown", "Google denied this read.", remedy)
        except Missing:
            self.add(
                code, "unknown", "Resource was not found or is not visible.", remedy
            )
        except Mismatch:
            self.add(
                code,
                "fail",
                "Observed settings do not meet the expected conditions.",
                remedy,
            )
        except Exception:  # noqa: BLE001 - never emit provider diagnostics, URLs or identifiers
            self.add(code, "unknown", "The check returned incomplete evidence.", remedy)
        return None


def _inspect(report, api, config, plan):
    gcp = config["gcp"]
    org = "organizations/" + gcp["organizationId"]
    management = gcp["managementProject"]
    artifact = gcp["artifactProject"]
    planned = set(plan["projects"])
    require({management, artifact} <= planned and management != artifact)
    require(all(re.fullmatch(PROJECT_ID, p) for p in planned))
    folder_id = gcp.get("folderId")
    controller = (
        "serviceAccount:pf-management-kcc@" + management + ".iam.gserviceaccount.com"
    )
    probe = report.probe
    probe(
        "identity.operator",
        "Sign in to both gcloud and ADC as the selected operator.",
        _operator,
        api,
        gcp["account"],
    )
    if report.rows[-1]["status"] != "pass":
        return
    probe(
        "identity.organization",
        "Check organization ID, domain and organization read access.",
        _organization,
        api,
        org,
        gcp["domain"],
    )
    if report.rows[-1]["status"] != "pass":
        return

    probe(
        "environment.operator",
        "Use a folder creator for initial setup. Delegate workload roles only on the selected folder.",
        _permission_report,
        api,
        org,
        folder_id,
    )
    probe(
        "environment.groups",
        "Ask the directory admin to verify each primary group inside gke-security-groups and grant read access.",
        _groups,
        api,
        config,
    )
    folder = probe(
        "environment.folder",
        "Supply an active isolated workload folder in this organization.",
        _folder,
        api,
        org,
        folder_id,
    )
    inventory = probe(
        "environment.inventory",
        "Verify project and folder listing permissions throughout the organization.",
        _inventory,
        api,
        org,
    )
    if inventory is not None:
        probe(
            "environment.projectLimit",
            "Ask a Cloud Quotas Viewer to verify the organization project ceiling.",
            _project_limit,
            api,
            org,
            inventory,
            planned,
            management,
        )
        if folder:
            probe(
                "environment.placement",
                "Use a dedicated folder. Verify the project parent and registration before acquisition.",
                _placement,
                inventory,
                folder,
                planned - {management, artifact},
            )
    if folder:
        probe(
            "environment.folderAccess",
            "Check controller Project Creator and Shared VPC Admin directly on the workload folder.",
            _grants,
            api,
            folder,
            controller,
        )

    project = probe(
        "management.project",
        "Verify an active management project in the intended organization outside the workload folder.",
        _project,
        api,
        org,
        management,
        folder_id,
    )
    account = None
    if project:
        account = probe(
            "management.billing",
            "Verify the project link to an open billing account in this organization.",
            _billing,
            api,
            org,
            management,
        )
        if account:
            probe(
                "environment.billingLimit",
                "Confirm the linked-project ceiling with billing administration within 30 days.",
                _links,
                api,
                account,
                gcp,
                planned,
            )
            probe(
                "environment.billingAccess",
                "Verify a direct Billing Account User grant to the controller on this account.",
                _grants,
                api,
                account,
                controller,
            )
        services = probe(
            "management.services",
            "Enable missing management APIs in the intended project after approval.",
            _services,
            api,
            project,
        )
        probe(
            "management.deployer",
            "Verify pf-deployer, its federation and the absence of user-managed keys.",
            _service_account,
            api,
            management,
            "pf-deployer",
        )
        probe(
            "environment.controller",
            "Create controller identities through the reviewed core-identities workflow. Verify their bindings.",
            _service_account,
            api,
            management,
            "pf-management-kcc",
        )
        probe(
            "management.bucket",
            "Check the versioned PROJECT-state bucket, project ownership, public access and direct deployer object grant.",
            _bucket,
            api,
            gcp,
            project,
        )
        resources = {}
        for service in ("compute", "container"):
            resources[service] = probe(
                "management." + service,
                "Check the exact management quota buckets and live usage before provisioning.",
                _limits,
                api,
                project,
                gcp,
                service,
                True,
            )
        if (
            services
            and {"compute", "container"} <= services
            and all(resources.values())
        ):
            probe(
                "management.available",
                "Verify free compute and cluster capacity for all three nodes, including one transient node.",
                _available,
                api,
                gcp,
                resources["compute"],
                resources["container"],
            )

    image = probe(
        "environment.artifactProject",
        "Prepare a separate artifact project outside the workload folder with isolated access.",
        _project,
        api,
        org,
        artifact,
        folder_id,
    )
    if image and account:
        probe(
            "environment.artifactBilling",
            "Verify the artifact project uses the selected billing account and has Artifact Registry enabled.",
            _artifact,
            api,
            gcp,
            image,
            account,
        )
    for env, host in plan.get("hosts", {}).items():
        require(host in planned and env in ("development", "staging", "production"))
        if not inventory or host not in inventory:
            report.add(
                "environment." + env + ".host",
                "unknown",
                "Planned cluster host is not yet visible.",
                "Recheck host quotas after approved project creation and before cluster provisioning.",
            )
        elif folder and inventory[host][:2] == (folder, "ACTIVE"):
            report.add(
                "environment." + env + ".host",
                "pass",
                "The selected host is active in the intended workload folder.",
            )
            for service in ("compute", "container"):
                probe(
                    f"environment.{env}.{service}",
                    "Check host quotas and live usage at the requested location.",
                    _limits,
                    api,
                    inventory[host][2],
                    gcp,
                    service,
                    False,
                )
        else:
            report.add(
                "environment." + env + ".host",
                "fail" if folder else "unknown",
                "No matching active host in the intended folder.",
                "Verify the workload folder and active host project before requesting a grant.",
            )


def check(config, plan, *, reader=None):
    """Return redacted results. No IAM, API enablement or billing changes."""
    report = Report()
    if not config.get("gcp", {}).get("organizationId"):
        report.add(
            "identity.organization",
            "fail",
            "No numeric organization ID is configured.",
            "Set gcp.organizationId to the verified organization number.",
        )
        return report.rows
    try:
        api = reader if reader is not None else _connect(config["gcp"]["account"])
    except Mismatch:
        report.add(
            "identity.operator",
            "fail",
            "Active CLI identity does not match.",
            "Select the intended gcloud profile and ADC before retrying.",
        )
        return report.rows
    except Exception:  # noqa: BLE001 - credential exceptions can include secret material
        report.add(
            "identity.operator",
            "unknown",
            "Local cloud credentials cannot be verified.",
            "Install gcloud and google-auth[requests]. Verify both logins.",
        )
        return report.rows
    try:
        _inspect(report, api, config, plan)
    except Exception:  # noqa: BLE001 - never return provider response bodies
        report.add(
            "identity.inputs",
            "fail",
            "Invalid cloud inputs or inconsistent project plan.",
            "Validate the installer configuration and regenerate the plan.",
        )
    finally:
        if reader is None:
            api.session.close()
    return report.rows

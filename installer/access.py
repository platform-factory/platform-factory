"""Plan and reconcile short-lived management deployer bindings in a single run."""

import re
from datetime import UTC, datetime
from urllib.parse import quote

from . import cloud, controller, retire_gitops, runfiles, state
from .release import Problem, digest, encoded, require

STAGES = ("identities", "core", "gitops", "off", "status")
_ACCOUNTS = {
    "pf-management-nodes": ("nodes", None, "roles/iam.serviceAccountUser"),
    "pf-management-kcc": ("controller", "kcc", "roles/iam.serviceAccountAdmin"),
    "pf-child-installer": ("controller", "installer", "roles/iam.serviceAccountAdmin"),
}
_CACHE = [
    "artifactregistry.repositories.create",
    "artifactregistry.repositories.get",
    "resourcemanager.projects.get",
    "resourcemanager.projects.getIamPolicy",
    "serviceusage.services.use",
]
_STAGES = {
    "identities": ["roles/iam.serviceAccountCreator", "roles/iam.serviceAccountViewer"],
    "core": [
        "roles/compute.networkAdmin",
        "roles/container.clusterAdmin",
        "roles/iam.serviceAccountViewer",
        "roles/resourcemanager.projectIamAdmin",
    ],
    "gitops": ["roles/container.admin"],
    "off": [],
}
_IAM_SCOPE = (
    " && api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly("
    "['roles/container.defaultNodeServiceAccount', 'roles/artifactregistry.reader'])"
)
_ACCOUNT_ERROR = "The three service accounts must match their immutable identities in the current core state."
_DRIFT = "Deployer access differs from the recorded run. Inspect pf access --stage status and the access journal."
_RETRY = "Access operation incomplete. Inspect pf access --stage status before requesting a fresh plan."


def _email(project, slug):
    return f"{slug}@{project}.iam.gserviceaccount.com"


def _account_url(project, name):
    return f"{cloud.IAM}projects/{project}/serviceAccounts/{name}"


def _identity(reader, project, slug, *, allow_disabled=False):
    email = _email(project, slug)
    row = reader.read(_account_url(project, email))
    uid = row["uniqueId"]
    require(
        row["projectId"] == project
        and row["email"] == email
        and (allow_disabled or not row.get("disabled"))
        and re.fullmatch(r"[1-9][0-9]+", uid),
        _ACCOUNT_ERROR,
    )
    return uid


def _state_ids(reader, project):
    path = cloud.STORAGE + project + "-state/o/" + quote(state.CORE, safe="")
    metadata = reader.read(path, fields="generation")
    generation = metadata["generation"]
    require(generation.isdigit(), _ACCOUNT_ERROR)
    data = reader.read(path, generation=generation, alt="media")
    require(data["version"] == 4 and data["lineage"], _ACCOUNT_ERROR)
    ids = {}
    for res in data["resources"]:
        if res["type"] != "google_service_account":
            continue
        require(res["mode"] == "managed" and not res.get("module"), _ACCOUNT_ERROR)
        for instance in res["instances"]:
            fields = instance["attributes"]
            slug = fields["email"].split("@")[0]
            require(
                slug in _ACCOUNTS
                and slug not in ids
                and not instance.get("deposed")
                and instance.get("status") in (None, "ready")
                and (res["name"], instance.get("index_key")) == _ACCOUNTS[slug][:2]
                and fields["project"] == project
                and fields["email"] == _email(project, slug)
                and re.fullmatch(r"[1-9][0-9]+", fields["unique_id"]),
                _ACCOUNT_ERROR,
            )
            ids[slug] = fields["unique_id"]
    require(
        ids.keys() == _ACCOUNTS.keys() and len(set(ids.values())) == 3, _ACCOUNT_ERROR
    )
    return ids, generation


def _request(reader, method, url, **kwargs):
    # The IAM service account getIamPolicy method uses POST with query options.
    # Do not repeat ambiguous mutations or include provider bodies in errors.
    response = reader.session.request(
        method, url, timeout=30, allow_redirects=False, **kwargs
    )
    require(response.status_code == 200, _RETRY)
    body = response.json()
    require(isinstance(body, dict) and "error" not in body, _RETRY)
    return body


def _policy(reader, url):
    if url.startswith(cloud.CRM):
        data = reader.read(
            url + ":getIamPolicy", body={"options": {"requestedPolicyVersion": 3}}
        )
    else:
        data = _request(
            reader,
            "POST",
            url + ":getIamPolicy",
            params={"options.requestedPolicyVersion": 3},
        )
    bindings = data.get("bindings", [])
    require(
        data.get("etag")
        and isinstance(bindings, list)
        and all("_withcond_" not in b["role"] and b["members"] for b in bindings)
        and (not any("condition" in b for b in bindings) or data.get("version") == 3),
        "Conditional IAM bindings or the policy etag could not be verified.",
    )
    return data


def _binding(title, stop, member, role):
    expression = f"request.time < timestamp('{stop}')"
    if role == "roles/resourcemanager.projectIamAdmin":
        expression += _IAM_SCOPE
    return {
        "role": role,
        "members": [member],
        "condition": {"title": title, "expression": expression},
    }


def check_core(cfg):
    """Accept legacy direct grants or one exact, unexpired installation condition."""
    project = cfg["gcp"]["managementProject"]
    operator = cfg["gcp"]["account"]
    member = "serviceAccount:" + _email(project, "pf-deployer")
    stop = cfg["budget"]["stopAtUTC"]
    try:
        reader = cloud._connect(operator)
        with reader.session:
            cloud._operator(reader, operator)
            ids, _ = _state_ids(reader, project)
            titles = set()
            for slug, (_, _, role) in _ACCOUNTS.items():
                require(_identity(reader, project, slug) == ids[slug], _ACCOUNT_ERROR)
                policy = _policy(reader, _account_url(project, ids[slug]))
                grants = [
                    b
                    for b in policy.get("bindings", [])
                    if b["role"] == role and member in b["members"]
                ]
                require(len(grants) == 1, _ACCOUNT_ERROR)
                grant = grants[0]
                title = grant.get("condition", {}).get("title")
                if "condition" in grant:
                    require(
                        re.fullmatch("pf-install-[0-9a-f]{32}", title)
                        and datetime.fromisoformat(stop) > datetime.now(UTC)
                        and grant == _binding(title, stop, member, role),
                        _ACCOUNT_ERROR,
                    )
                titles.add(title)
            require(len(titles) == 1, _ACCOUNT_ERROR)
    except Exception:  # noqa: BLE001 - no raw policy or state in the report
        raise Problem(_ACCOUNT_ERROR) from None


def _sorted(bindings):
    return sorted(
        [{**row, "members": sorted(row["members"])} for row in bindings], key=encoded
    )


class _Access:
    def __init__(self, ctx, stage):
        self.ctx = ctx
        self.project = ctx["project"]
        self.reader = ctx["reader"]
        self.stop = ctx["config"]["budget"]["stopAtUTC"]
        self.run_id = ctx["run_id"]
        require(
            re.fullmatch("[0-9a-f]{32}", self.run_id)
            and ctx["config"]["gcp"]["managementProject"] == self.project
            and ctx["config"]["gcp"]["stateBucket"] == self.project + "-state"
            and re.fullmatch(cloud.PROJECT_ID, self.project)
            and re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", self.stop
            ),
            "The original management run and expiry are required.",
        )
        self.title = "pf-install-" + self.run_id
        self.member = "serviceAccount:" + _email(self.project, "pf-deployer")
        self.role_id = "pfCache_" + self.run_id
        self.role = f"projects/{self.project}/roles/{self.role_id}"
        self.role_spec = {
            "title": "Platform Factory temporary cache setup",
            "description": self.title,
            "stage": "GA",
            "includedPermissions": _CACHE,
        }
        self.project_url = cloud.CRM + "projects/" + ctx["number"]
        self.path = ctx["directory"] / "access.json"
        self.removing = stage in ("off", "status")
        self.deployer = self._uid("pf-deployer")
        self.identity = {
            "run": self.run_id,
            "number": ctx["number"],
            "project": self.project,
            "expires": self.stop,
            "deployer": self.deployer,
        }
        self.journal = {
            "identity": self.identity,
            "accounts": {},
            "cacheRequested": False,
            "cacheEtag": None,
            "lastVerified": None,
            "pending": None,
            "completed": [],
            "requested": {},
            "events": [],
        }
        if self.path.exists() or self.path.is_symlink():
            self.journal = runfiles.load(self.path)
            require(
                self.journal["identity"] == self.identity,
                "Unexpected access journal or replaced deployer.",
            )
        self.urls = {"project": self.project_url}
        self.ids = {}
        self.policies = {"project": _policy(self.reader, self.project_url)}
        for slug in _ACCOUNTS:
            try:
                uid = self._uid(slug)
            except cloud.Missing:
                continue
            self.ids[slug] = uid
            self.urls[slug] = _account_url(self.project, uid)
            self.policies[slug] = _policy(self.reader, self.urls[slug])
        self.cache = self._cache()
        self.owned = {}
        self.conflicts = []
        self._classify()

    def _uid(self, slug):
        return _identity(self.reader, self.project, slug, allow_disabled=self.removing)

    def _cluster(self):
        # Verify the configured immutable ID and DNS-only endpoint. Do not put
        # host information or authentication material in the approval.
        controller.endpoint(
            self.reader.session,
            self.ctx["config"],
            self.ctx["info"],
            "management",
            require_management_pool=True,
        )
        return self.ctx["config"]["clusters"]["management"]

    def _cache(self):
        try:
            row = self.reader.read(cloud.IAM + self.role)
        except cloud.Missing:
            return None
        require(row["name"] == self.role, "Unexpected custom role path.")
        return row

    def _cache_owned(self, row):
        return (
            self.journal["cacheRequested"]
            and row.get("etag")
            and all(
                row.get(key) == self.role_spec[key]
                for key in ("title", "description", "stage")
            )
            and sorted(row["includedPermissions"]) == _CACHE
            and self.journal["cacheEtag"] in (None, row["etag"])
        )

    def _grant(self, role):
        return _binding(self.title, self.stop, self.member, role)

    def _wanted(self, stage):
        result = {name: [] for name in self.policies}
        result["project"] = [self._grant(role) for role in _STAGES[stage]]
        if stage == "core":
            result["project"].append(self._grant(self.role))
            for slug, (_, _, role) in _ACCOUNTS.items():
                result[slug] = [self._grant(role)]
        return result

    def _classify(self):
        if (
            self.cache
            and not self.cache.get("deleted")
            and not self._cache_owned(self.cache)
        ):
            self.conflicts.append("custom role")
        reserved = {role for roles in _STAGES.values() for role in roles} | {self.role}
        for name, policy in self.policies.items():
            roles = reserved if name == "project" else {_ACCOUNTS[name][2]}
            requested = self.journal["requested"].get(name, [])
            proof = (
                name == "project"
                or self.journal["accounts"].get(name) == self.ids[name]
            )
            self.owned[name] = []
            for row in policy.get("bindings", []):
                if (
                    self.member not in row["members"]
                    and row["role"] != self.role
                    and row.get("condition", {}).get("title") != self.title
                ):
                    continue
                if (
                    proof
                    and row["role"] in roles
                    and row["role"] in requested
                    and row == self._grant(row["role"])
                    and policy["bindings"].count(row) == 1
                ):
                    self.owned[name].append(row)
                else:
                    self.conflicts.append(name)
            self.owned[name] = _sorted(self.owned[name])

    def status(self):
        active = bool(self.cache and not self.cache.get("deleted"))
        return {
            "project": self.project,
            "run": self.run_id,
            "deployer": self.member,
            "expires": self.stop,
            "expired": datetime.now(UTC) >= datetime.fromisoformat(self.stop),
            "current": self.owned,
            "accounts": self.ids,
            "customRole": self.role,
            "customRoleActive": active,
            "lastVerified": self.journal["lastVerified"],
            "pending": self.journal["pending"],
            "completed": self.journal["completed"],
            "conflicts": sorted(set(self.conflicts)),
            "clean": not (self.conflicts or active or any(self.owned.values())),
        }

    def _deadline(self, stage):
        if stage != "off":
            require(
                datetime.now(UTC) < datetime.fromisoformat(self.stop),
                "The permission window ended. Use status or off.",
            )

    def plan(self, stage):
        self._deadline(stage)
        generation = None
        if stage != "off":
            require(not self.conflicts, _DRIFT)
            require(
                self.journal["lastVerified"] != "off"
                and self.journal["pending"] != "off",
                "This access window has closed. Finish cleanup with off.",
            )
        if stage in ("core", "gitops"):
            expected, generation = _state_ids(self.reader, self.project)
            require(
                expected == self.ids and self.journal["accounts"] in ({}, self.ids),
                _ACCOUNT_ERROR,
            )
        if stage == "core":
            require(
                not (self.cache and self.cache.get("deleted")),
                "The custom role was already retired.",
            )
        wanted = self._wanted(stage)
        changes = []
        if stage == "core" and not self.cache:
            changes.append("create cache role")
        order = ["project", *_ACCOUNTS] if stage == "off" else [*_ACCOUNTS, "project"]
        for name in order:
            if name in self.owned and self.owned[name] != _sorted(wanted[name]):
                changes.append(name)
        if stage == "off" and self.status()["customRoleActive"] and not self.conflicts:
            changes.append("retire cache role")
        plan = {
            "stage": stage,
            "changes": changes,
            "desired": wanted,
            "cachePermissions": _CACHE if stage == "core" else [],
            "coreGeneration": generation,
            "managementCluster": self._cluster() if stage == "gitops" else None,
            **self.status(),
        }
        if stage == "gitops":
            plan["managedAddons"] = retire_gitops.capture_addons(self.ctx, self.journal)
        # Current time and provider ordering must not affect a preview digest.
        proof = {k: v for k, v in plan.items() if k != "expired"}
        proof.update(
            policyEtags={k: v["etag"] for k, v in self.policies.items()},
            roleEtag=(self.cache or {}).get("etag"),
            journal=digest(encoded(self.journal)),
            deployerID=self.deployer,
        )
        plan["approval"] = runfiles.keyed(self.ctx, proof)
        return plan

    def _guard(self, stage):
        self.ctx["fence"]()
        require(
            self._uid("pf-deployer") == self.deployer,
            "Deployment identity was replaced.",
        )
        if stage == "core":
            require(
                all(self._uid(slug) == self.ids[slug] for slug in _ACCOUNTS),
                _ACCOUNT_ERROR,
            )
        self._deadline(stage)

    def _mutate(self, stage, name, desired):
        old = self.policies[name]
        keep = [row for row in old.get("bindings", []) if row not in self.owned[name]]
        rows = keep + desired
        url = self.urls[name]
        self._guard(stage)
        if name == "project" and stage == "gitops":
            self._cluster()
            retire_gitops.capture_addons(self.ctx, self.journal)
        if name == "project" and stage == "core":
            cache = self._cache()
            require(
                cache and not cache.get("deleted") and self._cache_owned(cache), _DRIFT
            )
        require(_policy(self.reader, url)["etag"] == old["etag"], _DRIFT)
        self._deadline(stage)
        _request(
            self.reader,
            "POST",
            url + ":setIamPolicy",
            json={
                "policy": {"version": 3, "etag": old["etag"], "bindings": rows},
                "updateMask": "bindings,etag",
            },
        )
        require(
            _sorted(_policy(self.reader, url).get("bindings", [])) == _sorted(rows),
            _RETRY,
        )

    def _cache_step(self, stage, create):
        self._guard(stage)
        if create:
            require(self._cache() is None, _DRIFT)
            self._deadline(stage)
            result = _request(
                self.reader,
                "POST",
                f"{cloud.IAM}projects/{self.project}/roles",
                json={"roleId": self.role_id, "role": self.role_spec},
            )
            self.journal["cacheEtag"] = result["etag"]
            row = self._cache()
            require(row and not row.get("deleted") and self._cache_owned(row), _RETRY)
        else:
            # A changed binding elsewhere must never cause us to delete a shared role.
            require(
                not any(
                    b["role"] == self.role
                    for url in self.urls.values()
                    for b in _policy(self.reader, url).get("bindings", [])
                ),
                _DRIFT,
            )
            row = self._cache()
            require(
                row and self._cache_owned(row) and row["etag"] == self.cache["etag"],
                _DRIFT,
            )
            result = _request(
                self.reader,
                "DELETE",
                cloud.IAM + self.role,
                params={"etag": row["etag"]},
            )
            require(result["name"] == self.role and result.get("deleted"), _RETRY)
            current = self._cache()
            require(not current or current.get("deleted"), _RETRY)

    def _record(self, stage, event):
        self.journal["events"].append(
            {
                "atUTC": datetime.now(UTC).isoformat(),
                "stage": stage,
                "approval": self.journal["approval"],
                "event": event,
            }
        )
        runfiles.save(self.path, self.journal)

    def apply(self, plan):
        stage = plan["stage"]
        # Persist intent before the first request. After a lost response the
        # next plan classifies the live grants, never blindly replays a write.
        if stage == "gitops":
            self.journal["managedAddons"] = plan["managedAddons"]
        self.journal.update(pending=stage, completed=[], approval=plan["approval"])
        desired = {
            name: sorted(row["role"] for row in rows)
            for name, rows in plan["desired"].items()
        }
        self.journal["requested"] = {
            name: sorted(set(roles) | {row["role"] for row in self.owned[name]})
            for name, roles in desired.items()
        }
        if stage == "core":
            self.journal.update(accounts=self.ids, cacheRequested=True)
            if self.cache:
                self.journal["cacheEtag"] = self.cache["etag"]
        self._record(stage, "approved")
        for step in plan["changes"]:
            if step in ("create cache role", "retire cache role"):
                self._cache_step(stage, step == "create cache role")
            else:
                self._mutate(stage, step, plan["desired"][step])
            self.journal["completed"].append(step)
            self._record(stage, step)
        after = _Access(self.ctx, stage)
        status = after.status()
        require(
            after.ids == self.ids
            and after.owned == {k: _sorted(v) for k, v in plan["desired"].items()},
            _RETRY,
        )
        if stage == "off":
            require(status["clean"], _DRIFT)
        else:
            require(
                not after.conflicts and (stage != "core" or status["customRoleActive"]),
                _DRIFT,
            )
        self._deadline(stage)
        self.journal.update(pending=None, lastVerified=stage, requested=desired)
        self._record(stage, "verified")
        return {
            **status,
            "operation": "verified",
            "stage": stage,
            "lastVerified": stage,
            "pending": None,
            "completed": self.journal["completed"],
        }


def run(ctx, stage, approve=None):
    """Use the caller's locked and validated management run. Status never writes."""
    require(
        stage in STAGES and (stage != "status" or approve is None),
        "Invalid access stage or approval.",
    )
    try:
        operation = _Access(ctx, stage)
        if stage == "status":
            return {"operation": "status", **operation.status()}
        plan = operation.plan(stage)
        if approve is None:
            return {"operation": "preview", **plan}
        require(
            approve == plan["approval"],
            "Review a fresh access plan and supply its exact --approve digest.",
        )
        return operation.apply(plan)
    except Problem:
        raise
    except Exception:  # noqa: BLE001 - never attach IAM policies, state or raw provider errors
        raise Problem(_RETRY) from None

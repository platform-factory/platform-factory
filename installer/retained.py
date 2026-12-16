"""Read-only fingerprints of the trust settings that must survive retirement."""

from . import access, github, state
from .release import Problem, digest, encoded, require


def _normalize(policy):
    """Order, binding grouping and policy etags can change without access changing."""
    grants = []
    for row in policy["bindings"]:
        members = row["members"]
        require(
            isinstance(row["role"], str)
            and row["role"]
            and "_withcond_" not in row["role"]
            and isinstance(members, list)
            and members
            and all(
                isinstance(m, str)
                and m
                and m not in {"allUsers", "allAuthenticatedUsers"}
                for m in members
            )
            and (
                "condition" not in row
                or (policy.get("version") == 3 and row["condition"]["expression"])
            ),
            "Incomplete or public IAM policy.",
        )
        grants.extend([row["role"], m, row.get("condition")] for m in members)
    require(grants, "Missing IAM grants.")
    return sorted(grants, key=encoded)


def policies(ctx):
    """Hash effective direct bindings only. Do not serialize provider responses."""
    try:
        reader = ctx["reader"]
        project = ctx["project"]
        bucket = state.bucket(ctx)
        grant = _normalize(
            reader.read(bucket + "/iam", optionsRequestedPolicyVersion=3)
        )
        uid = access._identity(reader, project, "pf-deployer")
        deployer = _normalize(access._policy(reader, access._account_url(project, uid)))
        return digest(
            encoded(
                {
                    "project": ctx["number"],
                    "bucket": grant,
                    "deployerID": uid,
                    "deployer": deployer,
                }
            )
        )
    except Exception:  # noqa: BLE001 - never expose IAM members, conditions or responses
        raise Problem(
            "Cannot verify the state bucket and deployer IAM policies."
        ) from None


def _workflow_states(root):
    # The bootstrap repository pins a small, known set of workflow files.
    # Omit timestamps and synthetic GitHub jobs that do not map to those files.
    workflows = {}
    seen = set()
    total = None
    page = 1
    while total is None or len(seen) < total:
        data = github.gh(root + "/workflows?per_page=100&page=" + str(page))
        if total is None:
            total = data["total_count"]
        require(
            type(total) is int
            and total > 0
            and total == data["total_count"]
            and len(data["workflows"]) == min(100, total - len(seen)),
            "Incomplete workflow inventory.",
        )
        for row in data["workflows"]:
            path = row["path"]
            require(
                type(row["id"]) is int and row["id"] not in seen and row["state"],
                "Invalid workflow entry.",
            )
            seen.add(row["id"])
            if not path.startswith(".github/workflows/"):
                continue
            require(path not in workflows, "Repeated workflow path.")
            workflows[path] = [row["id"], row["state"]]
        page += 1
    require(
        ".github/workflows/management.yml" in workflows, "Missing management workflow."
    )
    return workflows


def actions(ctx):
    """Hash bootstrap Actions permissions and workflow states. No secrets or variables."""
    try:
        config = ctx["config"]["github"]
        root = f"repos/{config['owner']}/platform-bootstrap/actions"
        policy = root + "/permissions"
        permissions = github.gh(policy)
        allowed = permissions["allowed_actions"]
        sha = permissions["sha_pinning_required"]
        access_level = github.gh(policy + "/access")["access_level"]
        defaults = github.gh(policy + "/workflow")
        require(
            type(permissions["enabled"]) is bool
            and allowed in {"all", "local_only", "selected"}
            and type(sha) is bool
            and access_level in {"none", "user", "organization", "enterprise"}
            and defaults["default_workflow_permissions"] in {"read", "write"}
            and type(defaults["can_approve_pull_request_reviews"]) is bool,
            "Incomplete Actions permissions.",
        )
        selected = None
        if allowed == "selected":
            data = github.gh(policy + "/selected-actions")
            patterns = data["patterns_allowed"]
            require(
                type(data["github_owned_allowed"]) is bool
                and type(data["verified_allowed"]) is bool
                and isinstance(patterns, list)
                and all(isinstance(v, str) and v for v in patterns),
                "Incomplete selected-actions permissions.",
            )
            selected = {**data, "patterns_allowed": sorted(patterns)}
        return digest(
            encoded(
                {
                    "repo": config["repositories"]["platform-bootstrap"],
                    "enabled": permissions["enabled"],
                    "allowed": allowed,
                    "pinning": sha,
                    "access": access_level,
                    "defaults": defaults,
                    "selected": selected,
                    "workflows": _workflow_states(root),
                }
            )
        )
    except Exception:  # noqa: BLE001 - withhold private repository settings
        raise Problem(
            "Cannot verify bootstrap Actions permissions and workflow states."
        ) from None

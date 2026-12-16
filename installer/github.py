"""Read-only GitHub installation checks. App authentication requires explicit opt-in."""

import base64
import contextlib
import http.client
import json
import os
import re
import stat
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

CHECKS = {
    "platform-management": "render",
    "platform-config": "render and refuse",
    "platform-bootstrap": "Security mock plans and retirement",
    "platform-domains": "registry",
    "platform-workflows": "verify registered builds",
}
ROOTS = {
    "platform-management": ("PF_MANAGEMENT_APP_KEY_FILE", "apps/Chart.yaml"),
    "platform-config": ("PF_FLEET_APP_KEY_FILE", "fleet/dev/Chart.yaml"),
}
ACTIONS_ID = 15368  # GitHub.com Actions, also checked by the registration worker.
ID = re.compile("[1-9][0-9]{0,18}")
SHA = re.compile("[0-9a-f]{40}")
SLUG = re.compile("[a-z][a-z0-9-]{0,38}")


class Mismatch(ValueError):
    """A demonstrated mismatch, as distinct from an unavailable read."""


class Unavailable(RuntimeError):
    """Never include a raw provider response in a report."""


class RevocationUnconfirmed(Unavailable):
    """The installation token did not demonstrably stop working."""


def require(ok):
    if not ok:
        raise Mismatch("GitHub prerequisite mismatch")


def gh(path):
    result = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "--method", "GET", path],
        env=dict(os.environ, GH_PROMPT_DISABLED="1", GH_DEBUG=""),
        text=True,
        capture_output=True,
        check=False,
        timeout=25,
    )
    if result.returncode:
        raise Unavailable("GitHub read unavailable")
    return json.loads(result.stdout)


def expect_identity(data, g, repo):
    require(
        str(data["id"]) == g["repositories"][repo]
        and data["full_name"] == g["owner"] + "/" + repo
        and str(data["owner"]["id"]) == g["ownerId"]
        and data["private"] is True
        and data["visibility"] == "private"
        and data["archived"] is False
        and data["fork"] is False
        and data["disabled"] is False
        and data["default_branch"] == "main"
    )


def source_tree(api, path, commit, repo):
    tree = api(f"{path}/git/trees/{commit}?recursive=1")
    require(tree["truncated"] is False)
    result = {}
    for row in tree["tree"]:
        name = row["path"]
        if row["type"] == "tree":
            continue
        require(name not in result and SHA.fullmatch(row["sha"]))
        is_data = (
            name == ".github/CODEOWNERS"
            or (
                repo == "platform-workflows"
                and name
                in {
                    "registrations.json",
                    "registrations.json.sig",
                    "registrar.allowed_signers",
                }
            )
            or (
                repo == "platform-domains"
                and (
                    name == "catalog.yaml"
                    or re.fullmatch(
                        r"domains/[a-z0-9-]+/(domain|workloads/[a-z0-9-]+)\.yaml", name
                    )
                )
            )
        )
        if is_data:
            require(row["type"] == "blob" and row["mode"] == "100644")
        else:
            result[name] = (row["mode"], row["sha"])
    require(any(p.startswith(".github/workflows/") for p in result))
    return result


def check_pin(api, path, repo, pin, head):
    require(SHA.fullmatch(pin) and SHA.fullmatch(head) and int(pin, 16) > 0)
    if head == pin:
        return
    compare = api(f"{path}/compare/{pin}...{head}?per_page=1")
    require(compare["status"] == "ahead" and compare["merge_base_commit"]["sha"] == pin)
    require(source_tree(api, path, pin, repo) == source_tree(api, path, head, repo))


def rules(data, context):
    reviews, checks = (
        data["required_pull_request_reviews"],
        data["required_status_checks"],
    )
    require(isinstance(reviews, dict) and isinstance(checks, dict))
    bypass = reviews.get("bypass_pull_request_allowances", {})
    count = reviews.get("required_approving_review_count")
    require(
        data["enforce_admins"]["enabled"] is True
        and data["allow_force_pushes"]["enabled"] is False
        and data["allow_deletions"]["enabled"] is False
        and reviews.get("dismiss_stale_reviews") is True
        and reviews.get("require_code_owner_reviews") is True
        and reviews.get("require_last_push_approval") is True
        and type(count) is int
        and count >= 1
        and isinstance(bypass, dict)
        and all(v == [] for v in bypass.values())
        and checks.get("strict") is True
        and [
            r.get("app_id")
            for r in checks.get("checks", [])
            if r.get("context") == context
        ]
        == [ACTIONS_ID]
    )


def owners(api, path, owner, head):
    response = api(f"{path}/contents/.github/CODEOWNERS?ref={head}")
    require(response["type"] == "file" and response["encoding"] == "base64")
    lines = base64.b64decode(response["content"]).decode().splitlines()
    entries = [line.split("#", 1)[0].split() for line in lines]
    active = [entry for entry in entries if entry]
    require(any(row[0] == "*" for row in active))
    for row in active:
        require(
            len(row) > 1
            and all(
                re.fullmatch(rf"@{re.escape(owner)}/[a-z0-9][a-z0-9-]*", team)
                for team in row[1:]
            )
        )
    require(api(f"{path}/codeowners/errors?ref={head}")["errors"] == [])


def check_run(api, path, head, context):
    data = api(
        f"{path}/commits/{head}/check-runs?check_name={quote(context)}&filter=latest&per_page=2"
    )
    require(data["total_count"] == 1 and len(data["check_runs"]) == 1)
    row = data["check_runs"][0]
    require(
        row["name"] == context
        and row["head_sha"] == head
        and row["app"]["id"] == ACTIONS_ID
        and row["status"] == "completed"
        and row["conclusion"] == "success"
    )


def main_head(config, repo, pins):
    """Read again just before dispatching an approved workflow."""
    g = config["github"]
    validate_owner(g)
    require(repo in CHECKS)
    path = f"repos/{g['owner']}/{repo}"
    expect_identity(gh(path), g, repo)
    branch = gh(path + "/branches/main")
    require(branch["protected"] is True)
    head = branch["commit"]["sha"]
    check_pin(gh, path, repo, pins[repo], head)
    rules(gh(path + "/branches/main/protection"), CHECKS[repo])
    owners(gh, path, g["owner"], head)
    check_run(gh, path, head, CHECKS[repo])
    require(gh(path + "/branches/main")["commit"]["sha"] == head)
    return head


def validate_owner(g):
    owner = g["owner"]
    require(
        SLUG.fullmatch(owner)
        and owner != "platform-factory"
        and "--" not in owner
        and not owner.endswith("-")
        and ID.fullmatch(g["ownerId"] or "")
    )


def key_env(repo):
    return ROOTS[repo][0]


def app_key(repo):
    """Accept only an owner-private, unlinked regular file outside every Git tree."""
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    path = Path(os.getenv(key_env(repo), ""))
    require(path.is_absolute() and path.resolve(strict=True) == path)
    require(all(not (p / ".git").exists() for p in path.parents))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(fd)
        require(
            stat.S_ISREG(meta.st_mode)
            and meta.st_uid == os.getuid()
            and not meta.st_mode & 0o077
            and meta.st_nlink == 1
            and meta.st_size <= 16384
        )
        pem = f.read(16385)
    require(
        len(pem) <= 16384
        and re.fullmatch(
            rb"-----BEGIN (RSA PRIVATE KEY|PRIVATE KEY)-----[A-Za-z0-9+/=\r\n]+-----END \1-----",
            pem.strip(),
        )
    )
    key = load_pem_private_key(pem, password=None)
    require(isinstance(key, RSAPrivateKey) and key.key_size >= 2048)
    return pem


def app_settings(g, repo):
    validate_owner(g)
    app = g["apps"][repo]
    other = g["apps"][next(k for k in ROOTS if k != repo)]
    require(ID.fullmatch(g["repositories"][repo] or ""))
    require(
        all(
            ID.fullmatch(app[k] or "") and app[k] != other[k]
            for k in ("appId", "installationId")
        )
    )
    name = app["secretName"]
    require(
        re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", name)
        and name != other["secretName"]
        and not name.startswith(("argocd-", "sh.helm."))
    )
    return app


def repository_secret(config, repo):
    """Sensitive return value. Pipe only to the selected trusted controller via stdin."""
    g = config["github"]
    app = app_settings(g, repo)
    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "type": "Opaque",
        "metadata": {
            "namespace": "argocd",
            "name": app["secretName"],
            "labels": {"argocd.argoproj.io/secret-type": "repository"},
        },
        "stringData": {
            "type": "git",
            "url": f"https://github.com/{g['owner']}/{repo}.git",
            "githubAppID": app["appId"],
            "githubAppInstallationID": app["installationId"],
            "githubAppPrivateKey": app_key(repo).decode("ascii"),
        },
    }


def signed_jwt(app_id, pem):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    def encode(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b"=")

    now = int(time.time())
    claims = json.dumps({"iat": now - 60, "exp": now + 300, "iss": app_id}).encode()
    value = encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + encode(claims)
    key = load_pem_private_key(pem, password=None)
    return (
        value + b"." + encode(key.sign(value, PKCS1v15(), hashes.SHA256()))
    ).decode()


def _app_request(bearer, path, method="GET", body=None, *, status_only=False):
    # No redirects, automatic retries, raw API reports or credentials in command arguments.
    conn = http.client.HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request(
            method,
            path,
            json.dumps(body) if body else None,
            headers={
                "Authorization": f"Bearer {bearer}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "Platform-Factory-preflight",
                "Content-Type": "application/json",
            },
        )
        response = conn.getresponse()
        if status_only:
            return response.status
        if response.status not in (200, 201, 204):
            raise Unavailable("App authentication or API read failed")
        return None if response.status == 204 else json.load(response)
    finally:
        conn.close()


def app_status(bearer, path, method="GET"):
    """Read a status code without retaining the potentially private response."""
    return _app_request(bearer, path, method, status_only=True)


def _revoke(token):
    # A lost DELETE response can mean success. Test the same token against
    # the installation inventory even when the preceding request failed.
    send_delete = True
    for delay in (0, 1, 2, 4):
        if delay:
            time.sleep(delay)
        if send_delete:
            try:
                send_delete = app_status(
                    token, "/installation/token", "DELETE"
                ) not in (
                    204,
                    401,
                )
            except (OSError, http.client.HTTPException):
                pass
        try:
            status = app_status(token, "/installation/repositories?per_page=1")
            if status == 401:
                return
            if status == 200:
                send_delete = True
        except (OSError, http.client.HTTPException):
            pass
    raise RevocationUnconfirmed("Installation token revocation unconfirmed.")


def github_app(bearer, path, method="GET", body=None):
    if method == "DELETE":
        require(path == "/installation/token" and body is None)
        return _revoke(bearer)
    return _app_request(bearer, path, method, body)


def read_only(data):
    permissions = data["permissions"]
    require(
        permissions.get("contents") == "read"
        and set(permissions) <= {"contents", "metadata"}
        and set(permissions.values()) == {"read"}
    )


@contextlib.contextmanager
def installation_token(g, repo, pin, pem, *, for_controller=False):
    """Yield only a checked single-repository credential. Always revoke it."""
    require(SHA.fullmatch(pin))
    cfg = app_settings(g, repo)
    jwt = signed_jwt(cfg["appId"], pem)
    if for_controller:
        app = github_app(jwt, "/app")
        require(
            str(app["id"]) == cfg["appId"]
            and str(app["owner"]["id"]) == g["ownerId"]
            and app["owner"]["login"] == g["owner"]
        )
        read_only(app)
    installations = github_app(jwt, "/app/installations?per_page=2")
    require(len(installations) == 1)
    installation = installations[0]
    require(
        str(installation["app_id"]) == cfg["appId"]
        and str(installation["id"]) == cfg["installationId"]
        and installation["target_type"] == "Organization"
        and installation["account"]["login"] == g["owner"]
        and str(installation["account"]["id"]) == g["ownerId"]
        and installation["suspended_at"] is None
        and installation["repository_selection"] == "selected"
    )
    read_only(installation)
    # Do not narrow by repository here. Verify the App's complete granted scope.
    access = github_app(
        jwt,
        f"/app/installations/{cfg['installationId']}/access_tokens",
        "POST",
        {"permissions": {"contents": "read"}},
    )
    token = access["token"]
    try:
        require(isinstance(token, str) and token and token.isprintable())
        read_only(access)
        remaining = (
            datetime.fromisoformat(access["expires_at"]) - datetime.now(UTC)
        ).total_seconds()
        require((300 if for_controller else 60) < remaining < 3700)
        scope = github_app(token, "/installation/repositories?per_page=2")
        require(scope["total_count"] == 1 and len(scope["repositories"]) == 1)
        expect_identity(scope["repositories"][0], g, repo)
        path = f"/repos/{g['owner']}/{repo}"
        require(github_app(token, f"{path}/commits/{pin}")["sha"] == pin)
        chart = github_app(token, f"{path}/contents/{ROOTS[repo][1]}?ref={pin}")
        require(
            chart["type"] == "file"
            and chart["path"] == ROOTS[repo][1]
            and chart["size"] > 0
        )
        yield token
    finally:
        github_app(token, "/installation/token", "DELETE")


def verify_app(g, repo, pin, pem):
    with installation_token(g, repo, pin, pem):
        pass


def check(config, pins, *, signing_only=False):
    """Read immutable source pins, branch controls, workflow health and App scope."""
    g = config["github"]
    findings = []

    def add(name, status, detail, remedy):
        findings.append(
            {
                "id": "github." + name,
                "status": status,
                "detail": detail,
                "remedy": remedy,
            }
        )

    def probe(name, title, remedy, fn):
        try:
            result = fn()
        except Mismatch:
            add(name, "fail", title + " failed.", remedy)
        except Exception:  # noqa: BLE001 - never echo provider exceptions or secrets
            add(name, "unknown", title + " could not be verified.", remedy)
        else:
            add(name, "pass", title + " verified.", "")
            return True if result is None else result
        return None

    def organization():
        validate_owner(g)
        org = gh(f"orgs/{g['owner']}")
        require(org["login"] == g["owner"] and str(org["id"]) == g["ownerId"])
        return org

    org = probe(
        "organization",
        "Organization name and numeric ID",
        "Authenticate gh to github.com and confirm the installation owner ID.",
        organization,
    )
    if not org:
        return findings
    plan = (org.get("plan") or {}).get("name")
    if plan in ("team", "enterprise", "business", "business_plus"):
        add("plan", "pass", "Plan supports private branch protection.", "")
    else:
        add(
            "plan",
            "fail" if plan == "free" else "unknown",
            "Private branch protection unavailable."
            if plan == "free"
            else "GitHub plan unverified.",
            "Confirm GitHub Team or Enterprise and effective private branch rules with the owner.",
        )
    if config["signing"]["provider"] == "github-native":
        if plan in ("enterprise", "business_plus"):
            add(
                "attestations",
                "pass",
                "Private artifact attestation plan verified.",
                "",
            )
        else:
            add(
                "attestations",
                "fail" if plan in ("free", "team") else "unknown",
                "The selected GitHub native plan is unavailable or unverified.",
                "Verify Enterprise Cloud eligibility or review a new installation plan with a separate signer.",
            )
    if org.get("deploy_keys_enabled_for_repositories") is not True:
        add(
            "deployKeys",
            "warn",
            "SSH deploy keys disabled or undisclosed.",
            "Use the HTTPS GitHub App path. Leave the organization policy unchanged.",
        )
    else:
        add("deployKeys", "pass", "SSH deploy keys allowed. HTTPS uses Apps.", "")

    def repository(repo, path, context):
        def check_id():
            require(ID.fullmatch(g["repositories"][repo] or ""))
            data = gh(path)
            expect_identity(data, g, repo)

        if not probe(
            repo + ".repository",
            repo + " private repository identity",
            "Set the numeric ID and verify private, active, non-fork main under the selected owner.",
            check_id,
        ):
            return

        def read_main():
            branch = gh(path + "/branches/main")
            require(SHA.fullmatch(branch["commit"]["sha"]))
            return branch

        branch = probe(
            repo + ".branch",
            repo + " main",
            "Grant read access to the default branch and confirm main exists.",
            read_main,
        )

        def actions():
            require(gh(path + "/actions/permissions")["enabled"] is True)
            if repo == "platform-workflows":
                require(
                    gh(path + "/actions/permissions/access")["access_level"]
                    == "organization"
                )

        probe(
            repo + ".actions",
            repo + " Actions access",
            "Review workflow pins before enabling Actions. Share reusable workflows only within the organization.",
            actions,
        )
        if not branch:
            return
        head = branch["commit"]["sha"]
        probe(
            repo + ".pin",
            repo + " release ancestry and executable files",
            "Start from the pinned release and keep all workflow and platform code unchanged.",
            lambda: check_pin(gh, path, repo, pins[repo], head),
        )

        def protect():
            require(branch["protected"] is True)
            rules(gh(path + "/branches/main/protection"), context)

        probe(
            repo + ".protection",
            repo + " protected main",
            f"Require {context} from GitHub Actions, strict checks, final-head owner review, enforced administrators and no bypass.",
            protect,
        )
        probe(
            repo + ".owners",
            repo + " CODEOWNERS",
            "Set a wildcard owned by an adopter team with write access. Resolve all CODEOWNERS errors.",
            lambda: owners(gh, path, g["owner"], head),
        )
        probe(
            repo + ".checks",
            repo + " current trusted check",
            f"Run the reviewed {context} workflow successfully on the current main revision.",
            lambda: check_run(gh, path, head, context),
        )

    for repo, context in CHECKS.items():
        if signing_only and repo not in {"platform-workflows", "platform-domains"}:
            continue
        repository(repo, f"repos/{g['owner']}/{repo}", context)
    if signing_only:
        return findings
    for repo in ROOTS:
        name = repo + ".app"
        if not probe(
            repo + ".appConfig",
            repo + " dedicated App identity",
            "Configure a separate selected-repository App ID, installation ID and Secret name.",
            lambda repo=repo: app_settings(g, repo),
        ):
            add(
                name,
                "fail",
                repo + " App is not configured.",
                "Configure its read-only installation.",
            )
        elif os.getenv("PF_VERIFY_GITHUB_APPS") != "1":
            add(
                name,
                "unknown",
                repo + " installation unverified.",
                f"Supply {key_env(repo)} and opt in with PF_VERIFY_GITHUB_APPS=1.",
            )
        else:
            probe(
                name,
                repo + " App scope and pinned chart access",
                f"Check {key_env(repo)}, one selected repository, contents read only, signing and token revocation.",
                lambda repo=repo: verify_app(g, repo, pins[repo], app_key(repo)),
            )
    return findings

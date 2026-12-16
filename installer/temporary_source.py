"""Test a paused Argo CD root with one short-lived repository credential."""

import contextlib
import os
import secrets
import signal
import time
from datetime import UTC, datetime, timedelta

from . import cloud, controller, github, planning
from .release import Problem, require

APPS = "/apis/argoproj.io/v1alpha1/namespaces/argocd/applications"
SECRETS = "/api/v1/namespaces/argocd/secrets"
CREDENTIALS = (
    SECRETS
    + "?labelSelector=argocd.argoproj.io%2Fsecret-type%20in%20%28repository%2Crepo-creds%29&limit=2"
)
TAG = "platform-factory.io/source-check"
REFRESH = "argocd.argoproj.io/refresh"


@contextlib.contextmanager
def _interruptible():
    """Let an in-flight create return its identity. Keep cleanup interrupt-safe."""
    cancelled = False

    def stop(*_):
        nonlocal cancelled
        cancelled = True

    def check():
        require(not cancelled, "Source check interrupted.")

    previous = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            previous[sig] = signal.signal(sig, stop)
        yield check
        check()
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def _denied(status):
    return any(
        row["type"] == "ComparisonError"
        and any(
            marker in row["message"].lower()
            for marker in (
                "authentication required",
                "could not read username",
                "repository not found",
                "authentication failed",
                "access denied",
                "terminal prompts disabled",
            )
        )
        for row in status.get("conditions", [])
    )


class _Check:
    def __init__(self, session, cfg, info, expected, target, active):
        self.session = session
        self.cfg, self.info, self.expected = cfg, info, expected
        self.target, self.active = target, active
        self.repo = planning.TARGETS[target]
        self.name = "management-root" if target == "management" else "workload-root"
        self.pin = info["revisions"][self.repo]
        owner = cfg["github"]["owner"]
        self.url = f"https://github.com/{owner}/{self.repo}.git"
        src = expected["spec"]["source"]
        require(
            expected["metadata"]["name"] == self.name
            and expected["metadata"]["namespace"] == "argocd"
            and src["repoURL"] == self.url
            and src["path"] + "/Chart.yaml" == github.ROOTS[self.repo][1]
            and src["targetRevision"] == self.pin
            and github.SHA.fullmatch(self.pin),
            "Unexpected root, repository, chart or release pin.",
        )
        self.base = controller.endpoint(session, cfg, info, target)
        self.path = APPS + "/" + self.name
        self.uid = self.api(self.path)["metadata"]["uid"]
        self.pending_secret = None

    def api(self, path, **options):
        return controller.api(self.session, self.base + path, **options)

    def root(self):
        self.active()
        obj = self.api(self.path)
        controller.check_root(obj, self.expected)
        status, meta = obj.get("status", {}), obj["metadata"]
        require(
            self.uid
            and meta["uid"] == self.uid
            and meta["resourceVersion"]
            and not meta.get("finalizers")
            and not status.get("operationState")
            and not status.get("history")
            and status.get("sync", {}).get("status") != "Synced",
            "The selected root must be unchanged, paused and never synchronized.",
        )
        if self.target == "management":
            annotations = meta.get("annotations", {})
            require(
                annotations.get("meta.helm.sh/release-name") == self.name
                and annotations.get("meta.helm.sh/release-namespace") == "argocd",
                "Unexpected management root Helm ownership.",
            )
        return obj

    def isolated(self, secret_uid=None):
        self.active()
        require(
            controller.endpoint(self.session, self.cfg, self.info, self.target)
            == self.base,
            "Cluster endpoint changed.",
        )
        self.root()
        apps = self.api(APPS)
        require(
            [app["metadata"]["uid"] for app in apps["items"]] == [self.uid]
            and not apps.get("metadata", {}).get("continue"),
            "Use a fresh controller with only the paused root.",
        )
        creds = self.api(CREDENTIALS)
        require(
            [row["metadata"]["uid"] for row in creds["items"]]
            == ([] if secret_uid is None else [secret_uid])
            and not creds.get("metadata", {}).get("continue"),
            "Existing or concurrent repository credentials prevent an isolated check.",
        )
        if self.target == "management":
            for path in (
                "/apis/batch/v1/namespaces/environments/jobs",
                "/api/v1/namespaces/environments/pods",
            ):
                require(not self.api(path)["items"], "Environment already active.")
            require(
                self.api(
                    "/api/v1/namespaces/environments/configmaps/environment-plan",
                    missing=True,
                )
                is None,
                "Environment plan already installed.",
            )

    def request_refresh(self):
        row = self.root()
        meta = row["metadata"]
        require(
            REFRESH not in meta.get("annotations", {}), "Another refresh is pending."
        )
        previous = row.get("status", {}).get("reconciledAt")
        start = datetime.now(UTC).replace(microsecond=0)
        if previous:
            prior = datetime.fromisoformat(previous)
            # Argo timestamps have second granularity. A newer sample must
            # demonstrably follow the previous comparison.
            require(
                prior <= start + timedelta(seconds=15), "Check the controller clock."
            )
            if prior >= start:
                time.sleep((prior - start).total_seconds() + 1.1)
                start = datetime.now(UTC).replace(microsecond=0)
        self.active()
        self.api(
            self.path,
            method="PATCH",
            data={
                "metadata": {
                    "resourceVersion": meta["resourceVersion"],
                    "annotations": {REFRESH: "hard"},
                }
            },
        )
        return start, previous

    def refresh(self, phase):
        deadline = time.monotonic() + 120
        start, previous = self.request_refresh()
        while time.monotonic() < deadline:
            row = self.root()
            status = row.get("status", {})
            when = status.get("reconciledAt")
            if (
                not when
                or when == previous
                or REFRESH in row["metadata"].get("annotations", {})
            ):
                time.sleep(3)
                continue
            stamp = datetime.fromisoformat(when)
            require(
                start <= stamp <= datetime.now(UTC) + timedelta(seconds=30)
                and (not previous or stamp > datetime.fromisoformat(previous)),
                "Controller comparison timestamp is stale or invalid.",
            )
            if _denied(status):
                if phase == "authenticated":
                    # The repository credential watch can lag Secret creation.
                    time.sleep(4)
                    if time.monotonic() < deadline:
                        start, previous = self.request_refresh()
                    continue
                require(
                    not status.get("resources")
                    and status.get("sync", {}).get("status") in (None, "Unknown"),
                    "Authentication error with existing comparison data is inconclusive.",
                )
                return {"result": "access denied", "observed": when}
            require(
                phase != "anonymous",
                "Anonymous denial was not demonstrated. A cached comparison or unrelated error is inconclusive. Use a fresh isolated controller.",
            )
            require(
                controller.check_result(row, self.expected, start, False)
                and status["sync"]["status"] == "OutOfSync"
                and (
                    self.target != "management"
                    or len(status["resources"]) == self.info["managementObjects"]
                ),
                "Fresh comparison did not match the paused release and its expected objects.",
            )
            return {
                "result": "matched"
                if phase == "authenticated"
                else "comparison still available after removal",
                "observed": when,
                "revision": self.pin,
                "sync": "OutOfSync",
                "objects": len(status["resources"]),
            }
        raise Problem("No fresh result for the " + phase + " comparison.")

    def remove(self, secret, uid):
        """An ambiguous create may have succeeded. Check the marker and data too."""
        meta = secret["metadata"]
        path = SECRETS + "/" + meta["name"]
        for delay in (0, 1, 2, 4):
            if delay:
                time.sleep(delay)
            try:
                existing = self.api(path, missing=True)
                if existing is None:
                    return
                current = existing["metadata"]
                if not (
                    current["name"] == meta["name"]
                    and current["namespace"] == "argocd"
                    and current["labels"].get(TAG) == meta["labels"][TAG]
                    and current["uid"]
                    and (uid is None or current["uid"] == uid)
                ):
                    break
                uid = current["uid"]
                controller.matches(existing, secret)
                response = self.session.request(
                    "DELETE",
                    self.base + path,
                    json={
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {
                            "uid": uid,
                            "resourceVersion": current["resourceVersion"],
                        },
                    },
                    allow_redirects=False,
                    timeout=20,
                )
                if (
                    response.status_code in (200, 202, 404)
                    and self.api(path, missing=True) is None
                ):
                    return
            except Exception:  # noqa: BLE001, S112 - bounded cleanup, no raw provider errors
                continue
        raise Problem(
            "Temporary Secret cleanup unconfirmed. Inspect argocd/" + meta["name"] + "."
        )

    @contextlib.contextmanager
    def credential(self, token):
        marker = secrets.token_hex(16)
        name = "pf-source-check-" + marker
        path = SECRETS + "/" + name
        secret = {
            "apiVersion": "v1",
            "kind": "Secret",
            "type": "Opaque",
            "metadata": {
                "name": name,
                "namespace": "argocd",
                "labels": {TAG: marker, "argocd.argoproj.io/secret-type": "repository"},
            },
            "stringData": {
                "type": "git",
                "url": self.url,
                "username": "x-access-token",
                "password": token,
            },
        }
        require(
            self.api(path, missing=True) is None, "Temporary Secret name is in use."
        )
        self.active()
        uid = None
        self.pending_secret = name
        try:
            created = self.api(SECRETS, method="POST", data=secret)
            meta = created["metadata"]
            uid = meta["uid"]
            require(
                uid
                and meta["name"] == name
                and meta["namespace"] == "argocd"
                and meta["labels"].get(TAG) == marker,
                "Temporary Secret identity mismatch.",
            )
            controller.matches(created, secret)
            self.isolated(uid)
            yield uid
        finally:
            self.remove(secret, uid)
            self.pending_secret = None

    def run(self):
        self.isolated()
        anonymous = self.refresh("anonymous")
        self.isolated()
        g = self.cfg["github"]
        other = next(repo for repo in github.ROOTS if repo != self.repo)
        other_pin = self.info["revisions"][other]
        require(github.SHA.fullmatch(other_pin), "Missing opposite-repository pin.")
        try:
            with github.installation_token(
                g, self.repo, self.pin, github.app_key(self.repo), for_controller=True
            ) as token:
                self.active()
                require(
                    github.app_status(
                        token, f"/repos/{g['owner']}/{other}/commits/{other_pin}"
                    )
                    == 404,
                    "Could not confirm isolation from the other private repository.",
                )
                self.isolated()
                with self.credential(token) as uid:
                    authenticated = self.refresh("authenticated")
                    self.isolated(uid)
        except github.RevocationUnconfirmed:
            cleanup = (
                " Inspect argocd/" + self.pending_secret + "."
                if self.pending_secret
                else ""
            )
            raise Problem(
                "GitHub token revocation unconfirmed. Check the App installation."
                + cleanup
            ) from None
        self.isolated()
        post = self.refresh("removed")
        self.isolated()
        return {
            "operation": "verified temporary private source",
            "target": self.target,
            "root": self.name,
            "rootUid": self.uid,
            "anonymous": anonymous,
            "authenticated": authenticated,
            "otherPrivateCommitHTTP": 404,
            "temporarySecretRemoved": True,
            "revokedTokenHTTP": 401,
            "postRemoval": post,
            "syncedByInstaller": False,
        }


def verify(config, info, roots, target):
    """Use the staged, approved source, without installing persistent credentials."""
    require(target in planning.TARGETS, "Unsupported source check target.")
    require(
        os.getenv("PF_VERIFY_GITHUB_APPS") == "1",
        "Explicit GitHub App verification required.",
    )
    try:
        account = config["gcp"]["account"]
        reader = cloud._connect(account)
        with reader.session as session, _interruptible() as active:
            cloud._operator(reader, account)
            return _Check(
                session, config, info, roots[target + "-root.json"], target, active
            ).run()
    except Problem:
        raise
    except (KeyboardInterrupt, Exception):  # noqa: BLE001 - provider errors may contain secrets
        raise Problem(
            "Temporary source check incomplete. Check the selected cluster, App scope and connectivity. Confirm cleanup before retrying."
        ) from None

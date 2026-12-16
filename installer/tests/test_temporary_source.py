"""The controller and GitHub are separate in-memory providers. No live calls."""

import base64
import copy
import json
import os
import signal
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import github, main, release
from installer import temporary_source as probe

OWNER = "river-labs"
MGMT, FLEET = github.ROOTS
PIN = {MGMT: "a" * 40, FLEET: "b" * 40}
UID = "root-id"
ISSUED = "temporary-test-access"
PEM = "host-only-placeholder"
ORG = {"login": OWNER, "id": 1}
READ = {"contents": "read", "metadata": "read"}


def response(body=None, status=200):
    return SimpleNamespace(status_code=status, json=lambda: copy.deepcopy(body))


class Providers:
    def __init__(self, target="management"):
        self.target = target
        self.repo = probe.planning.TARGETS[target]
        self.management = self.repo == MGMT
        self.cfg = release.read(release.HERE / "example.json")
        self.cfg["clusters"][target] = "cluster-id"
        self.cfg["gcp"].update(organizationId="12345", folderId="44444")
        self.g = self.cfg["github"]
        self.g.update(owner=OWNER, ownerId="1")
        for i, name in enumerate(github.ROOTS):
            self.g["repositories"][name] = str(500 + i)
            self.g["apps"][name].update(appId=str(200 + i), installationId=str(300 + i))
        self.app = self.g["apps"][self.repo]
        self.info = {
            "zone": "us-central1-a",
            "region": "us-central1",
            "hosts": {target: "workload-host"},
            "environments": {target: {"cluster": "workload"}},
            "managementObjects": 1,
            "revisions": PIN,
        }
        self.project, self.location, self.cluster = probe.controller.location(
            self.cfg, self.info, target
        )
        self.url = "https://cluster.gke.goog"
        self.cluster_id = "cluster-id"
        self.name = "management-root" if self.management else "workload-root"
        app = {
            "metadata": {"name": self.name, "namespace": "argocd", "annotations": {}},
            "spec": {
                "project": "default",
                "destination": {
                    "namespace": "argocd",
                    "server": "https://kubernetes.default.svc",
                },
                "source": {
                    "repoURL": f"https://github.com/{OWNER}/{self.repo}.git",
                    "path": "apps" if self.management else "fleet/dev",
                    "targetRevision": PIN[self.repo],
                    "helm": {
                        "valuesObject": {"approvedDomains": [{"name": "catalog"}]}
                    },
                },
            },
        }
        if not self.management:
            app["metadata"]["annotations"]["platform.thecloudgeek.io/cluster-id"] = (
                self.cluster_id
            )
        self.roots = {target + "-root.json": app}
        self.root = copy.deepcopy(app)
        self.root["metadata"].update(uid=UID, resourceVersion="1")
        if self.management:
            self.root["metadata"]["annotations"].update(
                {
                    "meta.helm.sh/release-name": self.name,
                    "meta.helm.sh/release-namespace": "argocd",
                }
            )
        self.root["status"] = {}
        self.secret = None
        self.events = []
        self.refreshes = 0
        self.token_checks = []
        self.other_status = 404
        self.bindings = 1
        self.app_access = READ.copy()
        self.secret_payload = None
        self.cached = True
        self.revoked = True
        self.fault = None
        self.local_secret = False
        self.token_requested = False
        self.env_active = False
        self.provider_error = OSError("raw body " + ISSUED + " " + PEM)

    def verify(self):
        with (
            patch.dict(os.environ, {"PF_VERIFY_GITHUB_APPS": "1"}),
            patch.object(
                probe.cloud, "_connect", return_value=SimpleNamespace(session=self)
            ),
            patch.object(probe.cloud, "_operator"),
            patch.object(github, "app_key", return_value=PEM.encode()),
            patch.object(github, "signed_jwt", return_value="fixture-jwt"),
            patch.object(github, "_app_request", self.github),
            patch.object(probe.time, "sleep"),
        ):
            return probe.verify(self.cfg, self.info, self.roots, self.target)

    def github(self, bearer, path, method="GET", body=None, *, status_only=False):
        path_root = f"/repos/{OWNER}/{self.repo}"
        if path.startswith("/app"):
            if bearer != "fixture-jwt":
                raise AssertionError
        elif bearer != ISSUED:
            raise AssertionError
        if path == "/app":
            return {
                "id": int(self.app["appId"]),
                "owner": ORG,
                "permissions": self.app_access,
            }
        if path == "/app/installations?per_page=2":
            return [
                {
                    "app_id": self.app["appId"],
                    "id": self.app["installationId"],
                    "account": ORG,
                    "permissions": READ,
                    "suspended_at": None,
                    "repository_selection": "selected",
                    "target_type": "Organization",
                }
            ]
        if path == f"/app/installations/{self.app['installationId']}/access_tokens":
            if method != "POST" or body != {"permissions": {"contents": "read"}}:
                raise AssertionError
            self.events.append("issue")
            self.token_requested = True
            return {
                "permissions": READ,
                "token": ISSUED,
                "expires_at": (datetime.now(UTC) + timedelta(minutes=55)).isoformat(),
            }
        if path == "/installation/repositories?per_page=2":
            repo = {
                "id": self.g["repositories"][self.repo],
                "owner": ORG,
                "full_name": OWNER + "/" + self.repo,
                "private": True,
                "visibility": "private",
                "disabled": False,
                "fork": False,
                "archived": False,
                "default_branch": "main",
            }
            return {"total_count": self.bindings, "repositories": [repo]}
        if path == path_root + "/commits/" + PIN[self.repo]:
            return {"sha": PIN[self.repo]}
        chart = github.ROOTS[self.repo][1]
        if path == f"{path_root}/contents/{chart}?ref={PIN[self.repo]}":
            return {"type": "file", "path": chart, "size": 8}
        if not status_only:
            raise AssertionError
        other = FLEET if self.management else MGMT
        if path == f"/repos/{OWNER}/{other}/commits/{PIN[other]}":
            self.events.append("other")
            return self.other_status
        if path == "/installation/token" and method == "DELETE":
            self.events.append("revoke")
            if self.fault == "ambiguous-revocation":
                raise self.provider_error
            return 204
        if path == "/installation/repositories?per_page=1":
            self.events.append("confirm")
            self.token_checks.append(bearer)
            return 401 if self.revoked else 200
        raise AssertionError

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def request(
        self,
        method,
        url,
        *,
        json=None,
        timeout=None,
        allow_redirects=None,
        headers=None,
    ):
        if allow_redirects is not False or not timeout:
            raise AssertionError
        if url == probe.cloud.CRM + "projects/" + self.project:
            return response(
                {
                    "projectId": self.project,
                    "state": "ACTIVE",
                    "parent": "organizations/12345"
                    if self.management
                    else "folders/44444",
                }
            )
        if url == probe.cloud.CRM + "folders/44444":
            return response(
                {
                    "name": "folders/44444",
                    "state": "ACTIVE",
                    "parent": "organizations/12345",
                }
            )
        if (
            url
            == f"https://container.googleapis.com/v1/projects/{self.project}/locations/{self.location}/clusters/{self.cluster}"
        ):
            return response(
                {
                    "name": self.cluster,
                    "location": self.location,
                    "id": self.cluster_id,
                    "status": "RUNNING",
                    "controlPlaneEndpointsConfig": {
                        "dnsEndpointConfig": {"endpoint": "cluster.gke.goog"}
                    },
                }
            )
        if not url.startswith(self.url):
            raise AssertionError
        path = url.removeprefix(self.url)
        if path == probe.APPS + "/" + self.name:
            if method == "PATCH":
                if json != {
                    "metadata": {
                        "resourceVersion": self.root["metadata"]["resourceVersion"],
                        "annotations": {probe.REFRESH: "hard"},
                    }
                }:
                    raise AssertionError
                self.refresh()
            return response(self.root)
        if path == probe.APPS:
            return response({"items": [self.root]})
        if path == probe.CREDENTIALS:
            items = [self.secret] if self.secret else []
            if self.local_secret:
                items.append({"metadata": {"uid": "existing"}})
            return response({"items": items})
        if path.endswith(("/environments/jobs", "/environments/pods")):
            return response({"items": [{}] if self.env_active else []})
        if path.endswith("/environments/configmaps/environment-plan"):
            return response(None, 404)
        if path == probe.SECRETS and method == "POST":
            self.events.append("create")
            self.secret_payload = copy.deepcopy(json)
            self.secret = copy.deepcopy(json)
            self.secret["data"] = {
                k: base64.b64encode(v.encode()).decode()
                for k, v in self.secret.pop("stringData").items()
            }
            self.secret["metadata"].update(uid="secret-id", resourceVersion="7")
            if self.fault == "ambiguous-create":
                raise self.provider_error
            if self.fault == "interrupt":
                signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
            return response(self.secret, 201)
        if path.startswith(probe.SECRETS + "/pf-source-check-"):
            if self.secret is None:
                return response(None, 404)
            if path != probe.SECRETS + "/" + self.secret["metadata"]["name"]:
                raise AssertionError
            if method == "GET":
                return response(self.secret)
            if method == "DELETE":
                self.events.append("delete")
                if json["preconditions"] != {
                    "uid": "secret-id",
                    "resourceVersion": "7",
                }:
                    raise AssertionError
                if self.fault == "refused-delete":
                    return response(None, 403)
                self.secret = None
                if self.fault == "ambiguous-delete":
                    raise self.provider_error
                return response()
        raise AssertionError

    def refresh(self):
        self.refreshes += 1
        self.root["metadata"]["resourceVersion"] = str(1 + self.refreshes)
        phase = (
            "authenticated"
            if self.secret
            else ("removed" if self.token_requested else "anonymous")
        )
        self.events.append(phase)
        status = {
            "reconciledAt": (
                datetime.now(UTC) + timedelta(seconds=self.refreshes)
            ).isoformat()
        }
        self.root["status"] = status
        if (
            (phase == "anonymous" and self.fault != "warm")
            or (phase == "removed" and not self.cached)
            or (
                phase == "authenticated" and self.fault == "lag" and self.refreshes == 2
            )
        ):
            status.update(
                conditions=[
                    {
                        "type": "ComparisonError",
                        "message": "fatal: Authentication required",
                    }
                ],
                sync={"status": "Unknown"},
            )
            if self.fault == "network":
                status["conditions"][0]["message"] = "network timeout"
            return
        status.update(
            sync={
                "status": "OutOfSync",
                "revision": PIN[self.repo],
                "comparedTo": copy.deepcopy(self.root["spec"]),
            },
            resources=[
                {"kind": "ConfigMap", "name": "environment-plan"}
                if self.management
                else {"kind": "Namespace", "name": "catalog"}
            ],
        )
        if phase == "authenticated":
            if self.fault == "transport":
                raise self.provider_error
            if self.fault == "job":
                status["resources"].append({"kind": "Job", "name": "bootstrap"})
            if self.fault == "wrong-pin":
                status["sync"]["revision"] = "c" * 40
            if self.fault == "synced":
                status["sync"]["status"] = "Synced"
            if self.fault == "stale":
                status["reconciledAt"] = "2000-01-01T00:00:00Z"
            if self.fault == "new-root":
                self.root["metadata"]["uid"] = "different-root"
            if self.fault == "new-secret":
                self.secret["metadata"]["uid"] = "different-secret"
            if self.fault == "changed-secret":
                self.secret["data"]["password"] = "YWJj"
            if self.fault == "new-cluster":
                self.cluster_id = "different-cluster"


class TemporarySource(unittest.TestCase):
    def test_cli_separate_approval_and_preflight_before_temporary_verification(self):
        p = Providers("development")
        p.info["planSHA256"] = "1" * 64
        common = ["--component", "source-check", "--target", p.target]
        approved = main.approval(p.info, "source-check", p.target, False)
        persistent = main.approval(p.info, "source", p.target, False)
        other = main.approval(p.info, "source-check", "management", False)
        self.assertEqual(
            main.doctor.required("source-check", p.target),
            main.doctor.required("source", p.target),
        )
        self.assertIn(
            "github.platform-config.app", main.doctor.required("source-check", p.target)
        )

        def execute(*words):
            return main.execution(main.parser().parse_args([*words, *common]))

        self.addCleanup(os.umask, os.umask(0o077))
        with (
            patch.object(main, "local_tools", return_value={}),
            patch.object(main.config, "load", return_value=p.cfg),
            patch.object(release, "pins", return_value=PIN),
            patch.object(main.planning, "build", return_value=(p.info, p.roots)),
            patch.object(main.planning, "verify_bundle") as staged,
            patch.object(
                main.doctor, "assess", return_value={"ready": False, "checks": []}
            ) as assess,
            patch.object(probe, "verify", return_value={"verified": True}) as verify,
            patch.object(main.controller, "controller") as persistent_install,
            patch.object(main.dispatch, "dispatch") as dispatch,
        ):
            self.assertEqual(execute("plan")[0]["approval"], approved)
            for args in [
                ("--live",),
                ("--live", "--approve", persistent),
                ("--live", "--approve", other),
                ("--approve", approved),
                ("--live", "--apply", "--approve", approved),
            ]:
                with self.assertRaises(release.Problem):
                    execute("install", *args)
            assess.assert_not_called()
            staged.assert_not_called()
            self.assertEqual(execute("doctor", "--live")[1], 3)
            assess.assert_called_once_with(
                p.cfg, p.info, True, "source-check", p.target
            )
            self.assertEqual(execute("install", "--live", "--approve", approved)[1], 3)
            verify.assert_not_called()
            assess.return_value = {"ready": True}
            self.assertEqual(
                execute("install", "--live", "--approve", approved),
                ({"verified": True}, 0),
            )
            self.assertEqual(staged.call_count, 2)
            verify.assert_called_once_with(p.cfg, p.info, p.roots, p.target)
            persistent_install.assert_not_called()
            dispatch.assert_not_called()

    def test_complete_checks_and_disposable_credentials(self):
        for target in ("management", "development", "staging"):
            with self.subTest(target):
                p = Providers(target)
                result = p.verify()
                self.assertEqual(
                    p.events,
                    [
                        "anonymous",
                        "issue",
                        "other",
                        "create",
                        "authenticated",
                        "delete",
                        "revoke",
                        "confirm",
                        "removed",
                    ],
                )
                self.assertEqual(p.token_checks, [ISSUED])
                self.assertIsNone(p.secret)
                self.assertEqual(result["authenticated"]["revision"], PIN[p.repo])
                self.assertEqual(
                    result["postRemoval"]["result"],
                    "comparison still available after removal",
                )
                self.assertIs(result["temporarySecretRemoved"], True)
                self.assertIs(result["syncedByInstaller"], False)
                self.assertEqual(result["revokedTokenHTTP"], 401)
                self.assertEqual(
                    p.secret_payload["stringData"],
                    {
                        "type": "git",
                        "url": f"https://github.com/{OWNER}/{p.repo}.git",
                        "username": "x-access-token",
                        "password": ISSUED,
                    },
                )
                self.assertNotIn(PEM, json.dumps(p.secret_payload))
                self.assertNotIn(ISSUED, json.dumps(result))
                self.assertNotIn(PEM, json.dumps(result))

    def test_denial_after_removal(self):
        p = Providers()
        p.cached = False
        self.assertEqual(p.verify()["postRemoval"]["result"], "access denied")

    def test_explicit_opt_in_and_target_required(self):
        p = Providers()
        with (
            patch.dict(os.environ, {"PF_VERIFY_GITHUB_APPS": ""}),
            patch.object(probe.cloud, "_connect") as connect,
        ):
            for target in ("management", "production"):
                with self.assertRaises(release.Problem):
                    probe.verify(p.cfg, p.info, p.roots, target)
            connect.assert_not_called()

    def test_anonymous_denial_required_before_issuance(self):
        for outcome in ("warm", "network"):
            p = Providers()
            p.fault = outcome
            with self.assertRaisesRegex(release.Problem, "Anonymous denial"):
                p.verify()
            self.assertEqual(p.events, ["anonymous"])

    def test_refuse_before_changes(self):
        for edit in (
            lambda p: p.root["spec"].update(syncPolicy={"automated": {}}),
            lambda p: p.root.update(operation={"sync": {}}),
            lambda p: p.root["spec"]["source"].update(repoURL="https://other.invalid"),
            lambda p: p.root.update(status={"history": [{}]}),
            lambda p: p.root["metadata"].update(finalizers=["cascade"]),
            lambda p: setattr(p, "env_active", True),
            lambda p: setattr(p, "local_secret", True),
            lambda p: setattr(p, "cluster_id", "replacement"),
        ):
            p = Providers()
            edit(p)
            with self.assertRaises(release.Problem):
                p.verify()
            self.assertEqual(p.events, [])

    def test_wrong_app_permissions_block_issuance(self):
        p = Providers()
        p.app_access["contents"] = "write"
        with self.assertRaises(release.Problem):
            p.verify()
        self.assertEqual(p.events, ["anonymous"])

    def test_opposite_access_and_wrong_scope(self):
        for field, value in (
            ("other_status", 200),
            ("other_status", 500),
            ("bindings", 2),
        ):
            p = Providers()
            setattr(p, field, value)
            with self.assertRaises(release.Problem):
                p.verify()
            self.assertNotIn("create", p.events)
            self.assertEqual(p.events[-2:], ["revoke", "confirm"])

    def test_failure_after_creation_cleans_both_credentials_without_disclosure(self):
        for fault in (
            "wrong-pin",
            "job",
            "synced",
            "stale",
            "new-root",
            "new-cluster",
            "transport",
            "ambiguous-create",
            "interrupt",
        ):
            with self.subTest(fault):
                previous = signal.getsignal(signal.SIGTERM)
                p = Providers()
                p.fault = fault
                with self.assertRaises(release.Problem) as error:
                    p.verify()
                self.assertNotIn(ISSUED, str(error.exception))
                self.assertNotIn(PEM, str(error.exception))
                self.assertIsNone(p.secret)
                self.assertEqual(p.events[-3:], ["delete", "revoke", "confirm"])
                self.assertEqual(previous, signal.getsignal(signal.SIGTERM))

    def test_changed_secret_never_removed(self):
        for fault in ("new-secret", "changed-secret"):
            p = Providers()
            p.fault = fault
            with self.assertRaisesRegex(release.Problem, "Secret cleanup unconfirmed"):
                p.verify()
            self.assertNotIn("delete", p.events)
            self.assertEqual(p.events[-2:], ["revoke", "confirm"])

    def test_refused_cleanup_revokes_token_and_reports_secret(self):
        p = Providers()
        p.fault = "refused-delete"
        with self.assertRaisesRegex(release.Problem, "argocd/pf-source-check-"):
            p.verify()
        self.assertEqual(p.events.count("delete"), 4)
        self.assertEqual(p.events[-2:], ["revoke", "confirm"])

    def test_revocation_requires_401(self):
        p = Providers()
        p.revoked = False
        with self.assertRaisesRegex(release.Problem, "revocation unconfirmed"):
            p.verify()
        self.assertEqual(len(p.token_checks), 4)
        self.assertIsNone(p.secret)
        self.assertNotIn("removed", p.events)

    def test_ambiguous_delete_requires_confirmed_absence(self):
        for fault in ("ambiguous-delete", "ambiguous-revocation"):
            p = Providers()
            p.fault = fault
            self.assertEqual(p.verify()["revokedTokenHTTP"], 401)
            self.assertIsNone(p.secret)

    def test_credential_watcher_lag(self):
        p = Providers()
        p.fault = "lag"
        self.assertEqual(p.verify()["authenticated"]["result"], "matched")
        self.assertEqual(p.events.count("authenticated"), 2)

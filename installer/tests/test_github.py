"""No live GitHub access. Every HTTP exchange is an explicit fixture."""

import base64
import copy
import json
import os
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

import yaml
from cryptography.hazmat.primitives import serialization as fmt
from cryptography.hazmat.primitives.asymmetric import rsa

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import github as gh

PIN = "1" * 40
HEAD = "2" * 40
PINS = dict.fromkeys(gh.CHECKS, PIN)
MGMT, FLEET = gh.ROOTS
OWNER = "river-labs"
ROOT = f"repos/{OWNER}/{MGMT}"


def config():
    cfg = json.loads(Path(gh.__file__).with_name("example.json").read_text())
    g = cfg["github"]
    g.update(owner=OWNER, ownerId="501")
    g["repositories"] = {key: str(n) for n, key in enumerate(gh.CHECKS, 30)}
    for idx, app in enumerate(g["apps"].values()):
        app.update(appId=str(4000 + idx), installationId=str(6000 + idx))
    return cfg


def identity(g, repo):
    return {
        "id": int(g["repositories"][repo]),
        "owner": {"id": 501},
        "full_name": OWNER + "/" + repo,
        "private": True,
        "visibility": "private",
        "archived": False,
        "disabled": False,
        "default_branch": "main",
        "fork": False,
    }


def rule(context):
    return {
        "enforce_admins": {"enabled": True},
        "allow_force_pushes": {"enabled": False},
        "allow_deletions": {"enabled": False},
        "required_pull_request_reviews": {
            "require_last_push_approval": True,
            "require_code_owner_reviews": True,
            "required_approving_review_count": 1,
            "dismiss_stale_reviews": True,
            "bypass_pull_request_allowances": {"users": [], "teams": [], "apps": []},
        },
        "required_status_checks": {
            "strict": True,
            "checks": [{"context": context, "app_id": 15368}],
        },
    }


def tree():
    return {
        "truncated": False,
        "tree": [
            {"path": name, "mode": "100644", "type": "blob", "sha": PIN}
            for name in (
                ".github/workflows/validate.yml",
                ".github/CODEOWNERS",
                "apps/files/plan.py",
            )
        ],
    }


class GitHub(unittest.TestCase):
    def setUp(self):
        self.cfg = config()
        self.g = self.cfg["github"]
        self.org = {
            "login": OWNER,
            "id": 501,
            "plan": {"name": "enterprise"},
            "deploy_keys_enabled_for_repositories": False,
        }
        self.overrides = {}
        self.calls = []
        self.head = HEAD
        stub = patch.object(gh, "gh", side_effect=self.read)
        stub.start()
        self.addCleanup(stub.stop)
        env = patch.dict(os.environ, {"PF_VERIFY_GITHUB_APPS": ""})
        env.start()
        self.addCleanup(env.stop)

    def read(self, path):
        self.calls.append(path)
        if path in self.overrides:
            return self.overrides[path]
        if path == f"orgs/{OWNER}":
            return self.org
        _, org, repo, *rest = path.split("/")
        self.assertEqual(org, OWNER)
        tail = "/".join(rest)
        if not tail:
            return identity(self.g, repo)
        if tail == "branches/main":
            return {"protected": True, "commit": {"sha": self.head}}
        if tail.startswith("compare/"):
            return {"status": "ahead", "merge_base_commit": {"sha": PIN}}
        if tail.startswith("git/trees/"):
            return tree()
        if tail == "actions/permissions":
            return {"enabled": True}
        if tail == "actions/permissions/access":
            return {"access_level": "organization"}
        if tail == "branches/main/protection":
            return rule(gh.CHECKS[repo])
        if tail.startswith("contents/.github/CODEOWNERS"):
            return {
                "type": "file",
                "encoding": "base64",
                "content": base64.b64encode(b"* @river-labs/platform").decode(),
            }
        if tail.startswith("codeowners/errors"):
            return {"errors": []}
        if tail.startswith(f"commits/{self.head}/check-runs"):
            self.assertIn("check_name=" + gh.CHECKS[repo], unquote(tail))
            return {
                "total_count": 1,
                "check_runs": [
                    {
                        "name": gh.CHECKS[repo],
                        "app": {"id": 15368},
                        "head_sha": self.head,
                        "conclusion": "success",
                        "status": "completed",
                    }
                ],
            }
        self.fail(path)

    def results(self):
        rows = gh.check(self.cfg, PINS)
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertTrue(
            all(set(r) == {"id", "status", "detail", "remedy"} for r in rows)
        )
        self.assertTrue(all(r["remedy"] for r in rows if r["status"] != "pass"))
        return {r["id"].removeprefix("github."): r["status"] for r in rows}

    def test_all_controls_and_explicit_app_opt_in(self):
        with patch.object(gh, "github_app") as remote:
            status = self.results()
            remote.assert_not_called()
        self.assertEqual(status.pop("deployKeys"), "warn")
        for repo in gh.ROOTS:
            self.assertEqual(status.pop(repo + ".app"), "unknown")
        self.assertEqual(set(status.values()), {"pass"})
        self.assertEqual(gh.main_head(self.cfg, MGMT, PINS), HEAD)

    def test_required_contexts_exist_on_main_push_and_pull_request(self):
        root = Path(gh.__file__).resolve().parents[2]
        for repo, context in gh.CHECKS.items():
            triggers = []
            for path in (root / repo / ".github/workflows").glob("*.y*ml"):
                doc = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
                for label, job in doc["jobs"].items():
                    if job.get("name", label) == context:
                        triggers.append(doc["on"])
            with self.subTest(repo=repo):
                self.assertEqual(len(triggers), 1)
                self.assertIn("main", triggers[0]["push"]["branches"])
                self.assertIn("pull_request", triggers[0])

    def test_team_supports_protection_but_not_private_attestations(self):
        self.org["plan"]["name"] = "team"
        self.assertNotIn("attestations", self.results())
        self.cfg["signing"]["provider"] = "github-native"
        outcomes = self.results()
        self.assertEqual(outcomes["plan"], "pass")
        self.assertEqual(outcomes["attestations"], "fail")
        del self.org["plan"]
        self.assertEqual(self.results()["attestations"], "unknown")

    def test_signing_only_requires_team_and_avoids_controller_checks(self):
        self.org["plan"]["name"] = "team"
        for provider in ("openbao", "gcp-kms", "github-native"):
            self.cfg["signing"]["provider"] = provider
            with self.subTest(provider=provider):
                rows = gh.check(self.cfg, PINS, signing_only=True)
                statuses = {r["id"]: r["status"] for r in rows}
                self.assertEqual(statuses["github.plan"], "pass")
                if provider == "github-native":
                    self.assertEqual(statuses["github.attestations"], "fail")
                else:
                    self.assertNotIn("github.attestations", statuses)
                self.assertIn("github.platform-workflows.checks", statuses)
                self.assertIn("github.platform-domains.checks", statuses)
        self.assertFalse(
            any(
                "platform-management" in call or "platform-config" in call
                for call in self.calls
            )
        )

    def test_private_unprotected_wrong_owner_free_and_disabled_actions(self):
        self.head = PIN
        self.org["plan"]["name"] = "free"
        self.overrides.update(
            {
                ROOT + "/actions/permissions": {"enabled": False},
                ROOT + "/branches/main": {"protected": False, "commit": {"sha": PIN}},
                f"repos/{OWNER}/{FLEET}": dict(
                    identity(self.g, FLEET), owner={"id": 999}
                ),
            }
        )
        s = self.results()
        self.assertEqual(s[MGMT + ".pin"], "pass")
        for check in (
            "plan",
            MGMT + ".actions",
            MGMT + ".protection",
            FLEET + ".repository",
        ):
            self.assertEqual(s[check], "fail")
        self.assertNotIn(FLEET + ".pin", s)

    def test_wrong_organization_stops_before_any_repo_or_app(self):
        self.org["id"] = 50
        self.assertEqual(self.results(), {"organization": "fail"})
        self.assertEqual(len(self.calls), 1)
        self.g["owner"] = "../arbitrary"
        self.assertEqual(self.results(), {"organization": "fail"})
        self.assertEqual(len(self.calls), 1)

    def test_replacement_public_or_archived_refused(self):
        for change in (
            {"private": False},
            {"id": 88},
            {"archived": True},
            {"disabled": True},
            {"fork": True},
            {"default_branch": "release"},
            {"visibility": "internal"},
        ):
            self.overrides[ROOT] = dict(identity(self.g, MGMT), **change)
            self.assertEqual(self.results()[MGMT + ".repository"], "fail")
            with self.assertRaises(gh.Mismatch):
                gh.main_head(self.cfg, MGMT, PINS)

    def test_program_or_workflow_drift_and_truncated_tree(self):
        for idx in (0, 2):
            new = tree()
            new["tree"][idx]["sha"] = HEAD
            self.overrides[ROOT + f"/git/trees/{HEAD}?recursive=1"] = new
            self.assertEqual(self.results()[MGMT + ".pin"], "fail")
        new = tree()
        new["tree"][1]["sha"] = HEAD
        self.overrides[ROOT + f"/git/trees/{HEAD}?recursive=1"] = new
        self.assertEqual(self.results()[MGMT + ".pin"], "pass")
        new["truncated"] = True
        self.assertEqual(self.results()[MGMT + ".pin"], "fail")

    def test_enrollment_files_only_in_builder_and_regular_files_only(self):
        proof = tree()
        for name in (
            "registrations.json",
            "registrations.json.sig",
            "registrar.allowed_signers",
        ):
            proof["tree"].append(
                {"type": "blob", "mode": "100644", "path": name, "sha": HEAD}
            )

        def api(path):
            return proof if HEAD in path else tree()

        self.assertEqual(
            gh.source_tree(api, ROOT, PIN, "platform-workflows"),
            gh.source_tree(api, ROOT, HEAD, "platform-workflows"),
        )
        self.assertNotEqual(
            gh.source_tree(api, ROOT, PIN, MGMT), gh.source_tree(api, ROOT, HEAD, MGMT)
        )
        proof["tree"][-1]["mode"] = "120000"
        with self.assertRaises(gh.Mismatch):
            gh.source_tree(api, ROOT, HEAD, "platform-workflows")

    def test_bypass_stale_reviews_bad_source(self):
        for change in (
            {"require_last_push_approval": False},
            {"dismiss_stale_reviews": False},
            {"require_code_owner_reviews": False},
            {"required_approving_review_count": True},
            {"bypass_pull_request_allowances": {"users": ["admin"]}},
        ):
            policy = rule("render")
            policy["required_pull_request_reviews"].update(change)
            with self.assertRaises(gh.Mismatch):
                gh.rules(policy, "render")
        for identity_id in (0, None, 15369):
            policy = rule("render")
            policy["required_status_checks"]["checks"][0]["app_id"] = identity_id
            with self.assertRaises(gh.Mismatch):
                gh.rules(policy, "render")

    def test_stale_or_forged_check(self):
        for change in (
            {"head_sha": PIN},
            {"app": {"id": 3}},
            {"conclusion": "skipped"},
        ):
            run = {
                "name": "render",
                "app": {"id": 15368},
                "head_sha": HEAD,
                "status": "completed",
                "conclusion": "success",
            }
            run.update(change)
            with self.assertRaises(gh.Mismatch):
                gh.check_run(
                    lambda _, entry=run: {"check_runs": [entry], "total_count": 1},
                    ROOT,
                    HEAD,
                    "render",
                )

    def test_bad_codeowners_and_unavailable_response(self):
        for content in (
            b"* @platform-factory/platform",
            b"/docs @river-labs/platform",
            b"* @river-labs/platform\n/foo",
        ):
            self.overrides[ROOT + f"/contents/.github/CODEOWNERS?ref={HEAD}"] = {
                "type": "file",
                "encoding": "base64",
                "content": base64.b64encode(content).decode(),
            }
            self.assertEqual(self.results()[MGMT + ".owners"], "fail")
        with patch.object(gh, "gh", side_effect=ValueError("credential-like-value")):
            rows = gh.check(self.cfg, PINS)
            self.assertEqual(rows[0]["status"], "unknown")
            self.assertNotIn("credential-like-value", json.dumps(rows))


class App(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pem = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        ).private_bytes(fmt.Encoding.PEM, fmt.PrivateFormat.PKCS8, fmt.NoEncryption())

    def setUp(self):
        self.cfg = config()
        self.g = self.cfg["github"]
        self.repos = [identity(self.g, MGMT)]
        self.calls = []
        self.installation = {
            "app_id": 4000,
            "id": 6000,
            "target_type": "Organization",
            "account": {"login": OWNER, "id": 501},
            "suspended_at": None,
            "repository_selection": "selected",
            "permissions": {"contents": "read", "metadata": "read"},
        }
        self.expires = 3600
        self.remote = patch.object(gh, "github_app", side_effect=self.read)
        self.remote.start()
        self.addCleanup(self.remote.stop)

    def read(self, token, path, method="GET", body=None):
        self.calls.append((method, path))
        if path.startswith("/app/"):
            self.assertEqual(len(token.split(".")), 3)
        else:
            self.assertEqual(token, "ephemeral")
        if path == "/app/installations?per_page=2":
            return [self.installation]
        if path == "/app/installations/6000/access_tokens":
            self.assertEqual(
                (method, body), ("POST", {"permissions": {"contents": "read"}})
            )
            return {
                "token": "ephemeral",
                "permissions": self.installation["permissions"],
                "expires_at": (
                    datetime.now(UTC) + timedelta(seconds=self.expires)
                ).isoformat(),
            }
        if path == "/installation/repositories?per_page=2":
            return {"total_count": len(self.repos), "repositories": self.repos}
        if path == "/" + ROOT + "/commits/" + PIN:
            return {"sha": PIN}
        if path == "/" + ROOT + "/contents/apps/Chart.yaml?ref=" + PIN:
            return {"path": "apps/Chart.yaml", "type": "file", "size": 120}
        if path == "/installation/token" and method == "DELETE":
            return None
        self.fail(path)

    def test_scope_exact_pin_and_revocation(self):
        gh.verify_app(self.g, MGMT, PIN, self.pem)
        self.assertEqual(self.calls[-1], ("DELETE", "/installation/token"))
        self.assertIn(
            ("GET", "/" + ROOT + "/contents/apps/Chart.yaml?ref=" + PIN), self.calls
        )

    def test_suspended_organization_mismatch_and_overprivileged_app(self):
        for change in (
            {"suspended_at": "now"},
            {"repository_selection": "all"},
            {"app_id": 4001},
            {"id": 6001},
            {"account": {"id": 502, "login": OWNER}},
            {"permissions": {"contents": "write"}},
            {"permissions": {"contents": "read", "checks": "read"}},
        ):
            original = copy.deepcopy(self.installation)
            self.installation.update(change)
            with self.assertRaises(gh.Mismatch):
                gh.verify_app(self.g, MGMT, PIN, self.pem)
            self.assertFalse(any(m == "POST" for m, p in self.calls))
            self.installation = original

    def test_wrong_repo_extra_repo_or_stale_token_still_revoked(self):
        self.repos = [identity(self.g, FLEET)]
        for repos, seconds in (
            (self.repos, 3600),
            (self.repos + [identity(self.g, MGMT)], 3600),
            ([identity(self.g, MGMT)], -1),
        ):
            self.repos = repos
            self.expires = seconds
            with self.assertRaises(gh.Mismatch):
                gh.verify_app(self.g, MGMT, PIN, self.pem)
            self.assertEqual(self.calls[-1], ("DELETE", "/installation/token"))

    def test_only_private_regular_files_outside_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            path = home / "key"
            path.write_bytes(self.pem)
            path.chmod(0o600)
            with patch.dict(os.environ, {gh.key_env(MGMT): str(path)}):
                manifest = gh.repository_secret(self.cfg, MGMT)
                self.assertEqual(manifest["metadata"]["namespace"], "argocd")
                self.assertEqual(
                    manifest["metadata"]["labels"],
                    {"argocd.argoproj.io/secret-type": "repository"},
                )
                self.assertEqual(
                    manifest["stringData"]["url"],
                    f"https://github.com/{OWNER}/{MGMT}.git",
                )
                self.assertEqual(
                    manifest["stringData"]["githubAppPrivateKey"], self.pem.decode()
                )
                self.assertEqual(manifest["stringData"]["githubAppID"], "4000")
                self.assertEqual(
                    manifest["stringData"]["githubAppInstallationID"], "6000"
                )
                path.chmod(0o644)
                with self.assertRaises(gh.Mismatch):
                    gh.app_key(MGMT)
                path.chmod(0o600)
                (home / ".git").mkdir()
                with self.assertRaises(gh.Mismatch):
                    gh.app_key(MGMT)
            link = home / "link"
            link.symlink_to(path)
            with (
                patch.dict(os.environ, {gh.key_env(MGMT): str(link)}),
                self.assertRaises(gh.Mismatch),
            ):
                gh.app_key(MGMT)

    def test_refuse_shared_app_or_secret(self):
        for key in ("appId", "installationId", "secretName"):
            settings = copy.deepcopy(self.g)
            settings["apps"][FLEET][key] = settings["apps"][MGMT][key]
            with self.assertRaises(gh.Mismatch):
                gh.app_settings(settings, MGMT)


if __name__ == "__main__":
    unittest.main()

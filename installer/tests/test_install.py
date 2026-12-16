"""Adopter-level tests. No GitHub, GCP or cluster writes."""

import base64
import copy
import json
import os
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from installer import config, controller, dispatch, doctor, main, planning, release


def sample():
    return release.read(release.HERE / "example.json")


def built(cfg):
    return planning.build(
        config.validate(cfg),
        release.read(release.HERE / "manifest.json")["repositories"],
    )


class InputTests(unittest.TestCase):
    def test_missing_git_diagnostic(self):
        with (
            patch.object(main.shutil, "which", return_value=None),
            self.assertRaisesRegex(release.Problem, "Install Git"),
        ):
            main.local_tools()

    def test_missing_or_unexpected_helm_diagnostic(self):
        with (
            patch.dict(os.environ, {"HELM": "/nonexistent/helm"}),
            self.assertRaisesRegex(release.Problem, "Use Helm"),
        ):
            main.local_tools()
        with patch.object(main.subprocess, "run") as version:
            version.return_value.stdout = "v4.0.0"
            with self.assertRaisesRegex(release.Problem, "Use Helm"):
                main.local_tools()
            version.return_value.stdout = "v3.18.0"
            self.assertEqual(main.local_tools()["status"], "warn")

    def test_does_not_replace_or_accept_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "setup.json"
            config.initialize(path)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(release.Problem):
                config.initialize(path)
            link = path.parent / "alias"
            link.symlink_to(path)
            with self.assertRaises(release.Problem):
                config.load(link)

    def test_strict_inputs_and_safe_errors(self):
        for who in (
            "platform-factory",
            "team-",
            "bad/path",
            "-team",
            "A",
            "x--y",
            "a\n",
        ):
            c = sample()
            c["github"]["owner"] = who
            with self.subTest(who), self.assertRaises(release.Problem):
                config.validate(c)
        for section, key, value in [
            ("github", "token", "CONFIDENTIAL"),
            ("gcp", "billingAccount", "CONFIDENTIAL"),
            ("gcp", "zone", "us-west1-a"),
            ("budget", "rateDate", "2026-02-30"),
            ("budget", "hours", 1.0),
            ("budget", "hours", 0),
            ("gcp", "stateBucket", "another-mgmt-state"),
            ("gcp", "artifactProject", "sample-mgmt"),
            ("groups", "catalog-team", "grp@foreign.example"),
        ]:
            c = sample()
            c[section][key] = value
            with self.subTest(key), self.assertRaises(release.Problem) as ctx:
                config.validate(c)
            self.assertNotIn("CONFIDENTIAL", str(ctx.exception))

    def test_reject_ambiguous_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "setup.json"
            f.write_text('{"version":1,"version":1}')
            with self.assertRaises(release.Problem):
                config.load(f)

    def test_distinct_private_identities(self):
        c = sample()
        for row in c["github"]["apps"].values():
            row["appId"] = "123456"
        with self.assertRaises(release.Problem):
            config.validate(c)
        c = sample()
        c["github"]["repositories"].update(
            {"platform-config": "872", "platform-management": "872"}
        )
        with self.assertRaises(release.Problem):
            config.validate(c)

    def test_control_repo_reuse(self):
        c = sample()
        c["github"]["repositories"]["platform-management"] = "876"
        c["registry"]["revision"] = "1" * 40
        for name, number in (("platform-bootstrap", "899"), ("worker", "876")):
            c["registry"]["bindings"] = [
                dict(
                    c["registry"]["domains"][0],
                    domain="catalog",
                    name=name,
                    repositoryId=number,
                    reviewTeam="review-team",
                    profile="worker",
                    repository="example-adopter/" + name,
                    registryRevision="1" * 40,
                    registrationRevision="2" * 40,
                )
            ]
            with self.assertRaisesRegex(release.Problem, "Repeated workload"):
                built(c)


class PlanTests(unittest.TestCase):
    def test_independent_org_per_environment_membership(self):
        c = sample()
        c["github"]["owner"] = "river-east"
        c["environments"] = ["development", "staging", "production"]
        c["registry"]["domains"][0]["environments"] += ["staging", "production"]
        c["registry"]["domains"].append(
            {
                "name": "billing",
                "ownerGroup": "billing-owners",
                "environments": ["staging"],
            }
        )
        info, roots = built(c)
        self.assertEqual(len(info["projects"]), 10)
        self.assertEqual(info["clusterCount"], 4)
        self.assertEqual(
            set(info["environments"]["staging"]["domains"]), {"catalog", "billing"}
        )
        self.assertTrue(info["environments"]["production"]["planOnly"])
        self.assertTrue(all(not v["bootstrap"] for v in info["environments"].values()))
        self.assertIsNone(info["environments"]["development"]["domainRevision"])
        self.assertEqual(
            info["environments"]["development"]["managementTarget"],
            release.digest(c["gcp"]["managementProject"].encode()),
        )
        self.assertNotIn("production-root.json", roots)
        for root in roots.values():
            spec = root["spec"]
            self.assertIn("/river-east/", spec["source"]["repoURL"])
            self.assertNotIn("automated", spec.get("syncPolicy", {}))

    def test_plan_repeat_and_stale_bundle(self):
        plan, roots = built(sample())
        self.assertEqual((plan, roots), built(sample()))
        self.assertEqual(len(plan["projects"]), 5)
        self.assertEqual(plan["vCPUPerCluster"], [2, 4])
        self.assertLess(
            float(plan["cost"]["oneNodePerCluster"]),
            float(plan["cost"]["twoNodesPerCluster"]),
        )
        files = planning.contents(plan, roots)
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "bundle"
            self.assertEqual(planning.install_bundle(dest, files), "installed")
            self.assertEqual(planning.install_bundle(dest, files), "unchanged")
            (dest / "plan.json").write_text("drift")
            with self.assertRaises(release.Problem):
                planning.install_bundle(dest, files)
            self.assertEqual((dest / "plan.json").read_text(), "drift")
            (dest / "plan.json").write_bytes(files["plan.json"])
            (dest / "extra").touch()
            with self.assertRaises(release.Problem):
                planning.verify_bundle(dest, files)

    def test_no_implicit_network(self):
        c = sample()
        info, _ = built(c)
        with (
            patch.object(doctor.cloud, "check") as gc,
            patch.object(doctor.github, "check") as gh,
        ):
            status = doctor.assess(c, info, False)
            gc.assert_not_called()
            gh.assert_not_called()
            self.assertFalse(status["ready"])

    def test_approval_scope(self):
        info, _ = built(sample())
        tokens = {
            main.approval(info, k, t, a)
            for k, t, a in [
                ("core", "management", True),
                ("core", "management", False),
                ("gitops", "management", True),
                ("source", "development", False),
                ("source", "staging", False),
            ]
        }
        self.assertEqual(len(tokens), 5)

    def test_budget_rejects_stale_or_unfunded(self):
        cfg = sample()
        now = datetime.now(UTC)
        cfg["budget"].update(
            stopAtUTC=(now - timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            cleanupOwner="ops@example.org",
            limitUSD=1,
            rateDate="2000-01-01",
        )
        info, _ = built(cfg)
        result = {v["id"]: v["status"] for v in doctor.local(cfg, info, now)}
        self.assertEqual(
            [result["budget." + k] for k in ("limit", "window", "rates")],
            ["fail", "fail", "unknown"],
        )


class Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = sample()
        cls.plan, _ = built(cls.cfg)

    def decision(self, missing=None, unknown=None):
        ids = doctor.required("identity", "management")
        values = [
            doctor.result(k, "unknown" if k == unknown else "pass", "ok")
            for k in ids
            if k not in (missing, "trust.federation")
        ]
        with (
            patch.object(
                doctor.cloud,
                "check",
                return_value=[r for r in values if r["id"].startswith("gcp.")],
            ),
            patch.object(
                doctor.github,
                "check",
                return_value=[r for r in values if r["id"].startswith("github.")],
            ),
            patch.object(
                doctor,
                "trust",
                return_value=doctor.result("trust.federation", "pass", "ok"),
            ),
        ):
            return doctor.assess(self.cfg, self.plan, True, "identity")

    def test_phase_specific_complete_evidence(self):
        self.assertTrue(self.decision()["ready"])

    def test_pilot_pull_needs_existing_active_selected_host(self):
        for action, env in (("dev-pull", "development"), ("staging-pull", "staging")):
            required = doctor.required(action, "management")
            host = f"gcp.environment.{env}.host"
            self.assertIn(host, required)
            rows = [
                doctor.result(k, "warn" if k.endswith(".placement") else "pass", "ok")
                for k in required
                if k != "trust.federation"
            ]
            with (
                patch.object(doctor, "local", return_value=[]),
                patch.object(doctor.cloud, "check", return_value=rows),
                patch.object(doctor.github, "check", return_value=[]),
                patch.object(
                    doctor,
                    "trust",
                    return_value=doctor.result("trust.federation", "pass", "ok"),
                ),
            ):
                self.assertTrue(
                    doctor.assess(self.cfg, self.plan, True, action)["ready"]
                )
                next(v for v in rows if v["id"] == host)["status"] = "unknown"
                self.assertFalse(
                    doctor.assess(self.cfg, self.plan, True, action)["ready"]
                )

    def test_missing_or_unknown_cannot_pass(self):
        self.assertFalse(self.decision(missing="gcp.management.bucket")["ready"])
        self.assertFalse(
            self.decision(unknown="github.platform-bootstrap.pin")["ready"]
        )

    def test_source_requires_controller_authority(self):
        required = doctor.required("source", "development")
        self.assertTrue(
            {
                "github.platform-config.app",
                "gcp.environment.groups",
                "environment.registry",
            }
            <= required
        )
        self.assertNotIn("github.attestations", required)
        self.assertIn(
            "github.attestations", doctor.required("all", "management", "github-native")
        )
        for provider in ("gcp-kms", "openbao"):
            gate = doctor.required("all", "management", provider)
            self.assertNotIn("github.attestations", gate)
            self.assertTrue({"signing.health", "signing.enrollment"} <= gate)

    def test_block_before_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "inputs.json"
            config.initialize(cfg)
            args = main.parser().parse_args(
                ["install", "--config", str(cfg), "--component", "identity", "--live"]
            )
            with (
                patch.object(main.release, "pins", return_value=self.plan["revisions"]),
                patch.object(main.dispatch, "dispatch") as send,
                patch.object(main.doctor, "assess", return_value={"ready": False}),
                patch.object(planning, "verify_bundle"),
            ):
                with self.assertRaises(release.Problem):
                    main.execution(args)
                args.approve = main.approval(self.plan, "identity", "management", False)
                self.assertEqual(main.execution(args)[1], 3)
                send.assert_not_called()

    def test_hosted_completion_bound_to_requested_head(self):
        cfg = sample()
        gh = cfg["github"]
        gh["ownerId"] = "52"
        gh["repositories"]["platform-bootstrap"] = "15"
        chosen = {
            "GCP_PROJECT": "sample-mgmt",
            "GCP_PROVIDER": "provider",
            "GCP_DEPLOYER": "deployer",
            "GCP_STATE_BUCKET": "bucket",
            "MANAGEMENT_REVISION": "2" * 40,
        }
        sha = "6" * 40
        row = {
            "event": "workflow_dispatch",
            "head_branch": "main",
            "head_sha": sha,
            "display_title": "Management identity " + "1" * 32,
            "repository": {"full_name": "example-adopter/platform-bootstrap", "id": 15},
            "run_attempt": 1,
            "id": 154,
            "status": "completed",
            "conclusion": "success",
        }
        with (
            patch.object(dispatch, "settings", return_value=chosen),
            patch.object(dispatch.github, "main_head", return_value=sha),
            patch.object(dispatch.github, "gh", return_value={"workflow_runs": [row]}),
            patch.object(dispatch.secrets, "token_hex", return_value="1" * 32),
            patch.object(subprocess, "run") as send,
        ):
            self.assertEqual(
                dispatch.dispatch(cfg, self.plan, "identity", False)["operation"],
                "identity checked",
            )
            self.assertEqual(send.call_count, 1)
            self.assertEqual(
                json.loads(send.call_args.kwargs["input"])["inputs"]["expected_head"],
                sha,
            )
            for change in [
                {"run_attempt": 2},
                {"head_sha": "8" * 40},
                {"conclusion": "skipped"},
            ]:
                saved = copy.deepcopy(row)
                row.update(change)
                with self.assertRaises(release.Problem):
                    dispatch.dispatch(cfg, self.plan, "identity", False)
                row.update(saved)


class RootChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = sample()
        cls.plan, cls.files = built(cfg)

    def live_root(self):
        desired = self.files["management-root.json"]
        obj = copy.deepcopy(desired)
        obj["metadata"].update(annotations={}, uid="stable", resourceVersion="1")
        obj["status"] = {
            "reconciledAt": datetime.now(UTC).isoformat(),
            "resources": [{"kind": "ConfigMap", "name": "environment-plan"}],
            "sync": {
                "status": "OutOfSync",
                "revision": desired["spec"]["source"]["targetRevision"],
                "comparedTo": copy.deepcopy(desired["spec"]),
            },
        }
        return desired, obj

    def test_no_stale_comparison_or_wrong_destination(self):
        desired, obj = self.live_root()
        start = datetime.now(UTC) - timedelta(minutes=1)
        self.assertTrue(controller.check_result(obj, desired, start, False))
        self.assertFalse(controller.check_result(obj, desired, start, True))
        obj["metadata"]["annotations"]["argocd.argoproj.io/refresh"] = "hard"
        self.assertFalse(controller.check_result(obj, desired, start, False))
        obj["metadata"]["annotations"] = {}
        obj["status"]["sync"]["comparedTo"]["destination"]["server"] = (
            "https://elsewhere"
        )
        self.assertFalse(controller.check_result(obj, desired, start, False))
        self.assertFalse(
            controller.check_result(obj, desired, start + timedelta(days=3), False)
        )

    def test_managed_secret_never_overwritten(self):
        desired = {"stringData": {"url": "expected"}}
        stored = {
            "data": {"url": base64.b64encode(b"expected").decode()},
            "type": "Opaque",
            "metadata": {"labels": {"argocd.argoproj.io/secret-type": "repository"}},
        }
        controller.matches(stored, desired)
        stored["data"]["url"] = base64.b64encode(b"other").decode()
        with self.assertRaises(release.Problem):
            controller.matches(stored, desired)

    def test_no_secret_to_other_project(self):
        cfg = sample()
        cfg["gcp"]["organizationId"] = "123456"
        cfg["clusters"]["management"] = "expected123"
        with patch.object(
            controller,
            "api",
            return_value={
                "projectId": "sample-mgmt",
                "parent": "organizations/99999",
                "state": "ACTIVE",
            },
        ) as api:
            with self.assertRaises(release.Problem):
                controller.endpoint(None, cfg, self.plan, "management")
            self.assertEqual(api.call_count, 1)

    def test_hard_refresh_no_sync(self):
        desired, obj = self.live_root()
        new = copy.deepcopy(obj)
        new["status"]["reconciledAt"] = (
            datetime.now(UTC) + timedelta(seconds=2)
        ).isoformat()
        secret = {
            "stringData": {"githubAppPrivateKey": "fake-key"},
            "metadata": {"name": "repo"},
        }
        stored = {
            "data": {"githubAppPrivateKey": base64.b64encode(b"fake-key").decode()},
            "type": "Opaque",
            "metadata": {"labels": {"argocd.argoproj.io/secret-type": "repository"}},
        }
        with (
            patch.dict(os.environ, {"PF_VERIFY_GITHUB_APPS": "1"}),
            patch.object(
                controller, "endpoint", return_value="https://example.invalid"
            ),
            patch.object(controller.github, "repository_secret", return_value=secret),
            patch.object(controller.github, "verify_app"),
            patch.object(
                controller, "api", side_effect=[obj, None, {}, stored, {}, new]
            ) as api,
        ):
            result = controller.run(
                None,
                sample(),
                self.plan,
                {"management-root.json": desired},
                "management",
                install=True,
            )
            self.assertFalse(result["syncedByInstaller"])
            writes = [
                c.kwargs["method"] for c in api.call_args_list if "method" in c.kwargs
            ]
            self.assertEqual(writes, ["POST", "PATCH"])
            self.assertEqual(set(api.call_args_list[4].kwargs["data"]), {"metadata"})
            self.assertNotIn("fake-key", json.dumps(result))

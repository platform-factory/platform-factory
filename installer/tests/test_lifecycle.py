"""Offline rehearsal through the lifecycle CLI with simulated provider boundaries."""

import os
import tempfile
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import unquote

from installer import (
    access,
    cloud,
    dispatch,
    github,
    lifecycle,
    main,
    planning,
    release,
    retained,
    retire_core,
    retire_gitops,
    runfiles,
    state,
)


def stamp(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def example():
    cfg = release.read(release.HERE / "example.json")
    now = datetime.now(UTC)
    cfg["budget"].update(
        stopAtUTC=stamp(now + timedelta(minutes=45)),
        hours=1,
        rateDate=now.date().isoformat(),
        cleanupOwner="ops@example.org",
        limitUSD=30,
        variableAllowanceUSD=1,
    )
    cfg["github"]["ownerId"] = "61234"
    cfg["github"]["repositories"]["platform-bootstrap"] = "61235"
    cfg["gcp"].update(account="ops@example.org", organizationId="123456")
    return cfg


def replace(test, obj, attr, **kwargs):
    p = patch.object(obj, attr, **kwargs)
    test.addCleanup(p.stop)
    return p.start()


class LocalSafety(unittest.TestCase):
    def test_private_files_and_exclusive_operation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "baseline"
            with runfiles.locked(path, create=True) as d:
                p = d / "run.json"
                runfiles.save(p, {"old": True})
                runfiles.save(p, {"old": False})
                self.assertEqual(runfiles.load(p), {"old": False})
                with self.assertRaises(release.Problem), runfiles.locked(d):
                    pass
                p.chmod(0o644)
                with self.assertRaises(release.Problem):
                    runfiles.load(p)
                p.chmod(0o600)
                os.link(p, d / "other")
                with self.assertRaises(release.Problem):
                    runfiles.save(p, [])
                (d / "other").unlink()
                (d / "alias").symlink_to(p)
                with self.assertRaises(release.Problem):
                    runfiles.save(d / "alias", [])
                self.assertEqual(runfiles.load(p), {"old": False})
            with self.assertRaises(release.Problem), runfiles.locked(path, create=True):
                pass
            path.chmod(0o755)
            with self.assertRaises(release.Problem), runfiles.locked(path):
                pass

    def test_profile_binds_everything_except_observed_management_id(self):
        cfg = example()
        info = {"guide": "abc", "revisions": {}}
        original = lifecycle.profile(cfg, info)
        cfg["clusters"]["management"] = "cluster123"
        self.assertEqual(original, lifecycle.profile(cfg, info))
        cfg["clusters"]["development"] = "tenant123"
        self.assertNotEqual(original, lifecycle.profile(cfg, info))

    def test_approval_scope(self):
        args = main.parser().parse_args(
            ["retire", "--live", "--state", "archive", "--run-dir", "run"]
        )
        self.assertIsNone(args.approve)
        self.assertEqual(args.state, "archive")
        cfg = example()
        info = {"projects": [], "clusterCount": 1, "cost": {"twoNodesPerCluster": "2"}}
        lifecycle.check_window(cfg, info, datetime.now(UTC))
        for field, bad in [
            ("stopAtUTC", "2020-01-01T00:00:00Z"),
            ("limitUSD", 1),
            ("rateDate", "2020-01-01"),
        ]:
            with self.subTest(field), self.assertRaises(release.Problem):
                c = deepcopy(cfg)
                c["budget"][field] = bad
                lifecycle.check_window(c, info, datetime.now(UTC))
        cfg["environments"].append("production")
        with self.assertRaises(release.Problem):
            lifecycle.check_window(cfg, info, datetime.now(UTC))

    def test_paused_private_workflow(self):
        cfg = example()
        replace(self, github, "expect_identity")
        wf = {
            "id": 100,
            "path": ".github/workflows/management.yml",
            "state": "disabled_manually",
        }
        get = replace(self, github, "gh")
        for count, rows in [
            (1, ["queued"]),
            (1, ["in_progress"]),
            (2, ["completed"]),
            (1, ["completed"]),
        ]:
            get.side_effect = [
                {},
                wf,
                {"total_count": count, "workflow_runs": [{"status": s} for s in rows]},
            ]
            if rows == ["completed"] and count == 1:
                self.assertEqual(
                    lifecycle.workflow({"config": cfg}, {lifecycle.DISABLED})["id"], 100
                )
            else:
                with self.assertRaises(release.Problem):
                    lifecycle.workflow({"config": cfg}, {lifecycle.DISABLED})
        get.side_effect = [{}, {**wf, "state": "active"}]
        with self.assertRaises(release.Problem):
            lifecycle.workflow({"config": cfg}, {lifecycle.DISABLED})

    def test_federation_requires_protected_matching_head_and_plan(self):
        cfg = example()
        ctx = {"config": cfg, "number": "123", "info": {"revisions": {}}}
        api = replace(self, github, "gh")
        repo = replace(self, github, "main_head", return_value="abc")
        trust = replace(self, dispatch, "settings")
        for name in ["free", "team"]:
            api.return_value = {
                "login": cfg["github"]["owner"],
                "id": 61234,
                "plan": {"name": name},
            }
            if name == "free":
                with self.assertRaises(release.Problem):
                    lifecycle.bootstrap(ctx, {"state": lifecycle.DISABLED})
                repo.assert_not_called()
            else:
                lifecycle.bootstrap(ctx, {"state": lifecycle.DISABLED})
                trust.assert_called_once_with(
                    cfg, {}, workflow_state=lifecycle.DISABLED, project_number="123"
                )


class Scenario(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "run"
        self.profile = Path(tmp.name) / "profile.json"
        self.cfg = example()
        self.plan = {
            "project": self.cfg["gcp"]["managementProject"],
            "revisions": {},
            "guide": "abc",
            "region": "us-central1",
            "cost": {"twoNodesPerCluster": "1.20"},
            "projects": [],
            "clusterCount": 1,
        }
        replace(self, main, "local_tools")
        replace(self, planning, "build", return_value=(self.plan, {}))
        replace(self, release, "pins", return_value={})
        replace(self, release, "git", return_value="abc")
        self.reader = MagicMock()
        self.reader.pages.side_effect = lambda *a, **k: deepcopy(self.objects)
        self.reader.read.side_effect = self.read
        self.reader.session.delete.side_effect = self.archive
        replace(self, cloud, "_connect", return_value=self.reader)
        replace(self, lifecycle, "cloud_identity", return_value="223")
        self.workflow = replace(
            self,
            lifecycle,
            "workflow",
            return_value={"state": "disabled_manually", "id": 42},
        )
        self.head = replace(self, lifecycle, "bootstrap", return_value="pin")
        self.actions = replace(self, retained, "actions", return_value="recorded")
        self.foundation = replace(
            self, lifecycle, "foundation", return_value={"services": ["container"]}
        )
        self.access = replace(
            self, access, "run", return_value={"clean": True, "operation": "status"}
        )
        replace(self, retire_core, "baseline", return_value={})
        replace(self, retire_core, "inspect", side_effect=lambda *_: dict(self.cloud))
        replace(self, retire_core, "actions", side_effect=lambda _, found: list(found))
        replace(self, retire_core, "delete", side_effect=self.delete)
        self.verify = replace(
            self, retire_core, "verify", return_value={"matched": True}
        )
        replace(self, retire_gitops, "inspect", side_effect=self.helm)
        replace(self, retire_gitops, "uninstall", side_effect=self.uninstall)
        self.cloud = {}
        self.releases = {}
        self.objects = []
        self.writes = []
        self.fail_after = None
        self.versioning = True
        self.generation_shift = False
        self.records = {state.CORE: [], state.GITOPS: []}

    def invoke(self, command, *args):
        self.profile.write_bytes(release.encoded(self.cfg))
        parsed = main.parser().parse_args(
            [
                command,
                "--live",
                "--run-dir",
                str(self.path),
                "--config",
                str(self.profile),
                *args,
            ]
        )
        value, rc = main.execution(parsed)
        self.assertEqual(rc, 0)
        return value

    def retire(self, approval=None, decision="archive"):
        return self.invoke(
            "retire",
            "--state",
            decision,
            *(["--approve", approval] if approval is not None else []),
        )

    def read(self, url, **params):
        if "/o/" in url:
            name = unquote(url.split("/o/")[-1])
            self.assertEqual(params["alt"], "media")
            self.assertTrue(
                any(obj["generation"] == params["generation"] for obj in self.objects)
            )
            return {
                "version": 4,
                "lineage": "PRIVATE-CONTENT",
                "serial": 3,
                "resources": self.records[name],
            }
        return {
            "name": self.cfg["gcp"]["stateBucket"],
            "projectNumber": "223",
            "location": "US-CENTRAL1",
            "timeCreated": "2025-01-01T00:00:00Z",
            "versioning": {"enabled": self.versioning},
            "iamConfiguration": {
                "publicAccessPrevention": "enforced",
                "uniformBucketLevelAccess": {"enabled": True},
            },
        }

    def create(self):
        result = self.invoke("baseline")
        self.assertFalse(result["hostedChanges"])
        self.cfg["clusters"]["management"] = "observed-cluster"
        self.cloud = {"clusters": "observed-cluster", "networks": "network-1"}
        self.releases = {"helm/management-root": "root", "helm/argo-cd": "cd"}
        self.objects.extend(
            [
                {
                    "name": k,
                    "generation": str(i),
                    "size": "120",
                    "timeCreated": datetime.now(UTC).isoformat(),
                }
                for i, k in enumerate(state.STATES, 1)
            ]
        )
        self.records[state.GITOPS] = [
            {
                "mode": "data",
                "type": "terraform_remote_state",
                "name": "core",
                "instances": [
                    {
                        "attributes": {
                            "backend": "gcs",
                            "config": {
                                "value": {
                                    "bucket": self.cfg["gcp"]["stateBucket"],
                                    "prefix": "management/core",
                                },
                                "type": ["object", {}],
                            },
                            "outputs": {"project_id": self.plan["project"]},
                        }
                    }
                ],
            },
        ] + [
            {
                "mode": "managed",
                "type": "helm_release",
                "name": slug,
                "instances": [
                    {
                        "attributes": {
                            "namespace": "argocd",
                            "name": name,
                            "chart": "./charts/management-root"
                            if slug == "root"
                            else "argo-cd",
                            "repository": None
                            if slug == "root"
                            else "https://argoproj.github.io/argo-helm",
                            "version": "0.1.0" if slug == "root" else "10.2.2",
                        }
                    }
                ],
            }
            for slug, name in [("root", "management-root"), ("argocd", "argo-cd")]
        ]

    def helm(self, ctx, names):
        self.assertEqual(names, {"management-root", "argo-cd"})
        return dict(self.releases)

    def wrote(self, key):
        receipt = runfiles.load(self.path / "retirement.json")
        self.assertEqual(receipt["pending"], key)
        self.writes.append(key)
        if self.fail_after == key:
            raise OSError("PRIVATE-CONTENT")

    def uninstall(self, ctx, key):
        del self.releases[key]
        self.wrote(key)

    def delete(self, ctx, key, found, *, before_submit=None):
        if before_submit:
            before_submit()
        self.assertFalse(self.releases)
        self.assertEqual(found, self.cloud)
        del self.cloud[key]
        self.wrote(key)
        return {"confirmedAbsent": True}

    def archive(self, url, **kwargs):
        self.assertFalse(self.cloud)
        self.assertTrue(self.verify.called)
        name = unquote(url.split("/o/")[-1])
        row = next(x for x in self.objects if x["name"] == name)
        self.assertEqual(kwargs["params"], {"ifGenerationMatch": row["generation"]})
        self.assertFalse(kwargs["allow_redirects"])
        if self.generation_shift:
            return MagicMock(status_code=412)
        row["timeDeleted"] = datetime.now(UTC).isoformat()
        self.wrote("archive/" + name)
        return MagicMock(status_code=204)

    def test_archive_recovery_and_repeat(self):
        self.create()
        p = self.retire()
        self.assertEqual(self.retire(), p)
        self.assertFalse((self.path / "retirement.json").exists())
        with self.assertRaises(release.Problem):
            self.retire("wrong")
        with self.assertRaises(release.Problem):
            self.retire(p["approval"], "retain")
        self.assertFalse(self.writes)
        result = self.retire(p["approval"])
        self.assertEqual(
            self.writes,
            [
                "helm/management-root",
                "helm/argo-cd",
                "clusters",
                "networks",
                "archive/" + state.GITOPS,
                "archive/" + state.CORE,
            ],
        )
        self.assertEqual(result["state"]["live"], {})
        self.assertEqual(result["state"]["versions"], 2)
        self.assertNotIn("PRIVATE-CONTENT", (self.path / "retirement.json").read_text())
        self.assertFalse(self.retire(p["approval"])["hostedChanges"])
        self.assertEqual(self.retire()["result"], "verified")

    def test_resume_after_ambiguous_cluster_delete(self):
        self.create()
        approval = self.retire()["approval"]
        self.fail_after = "clusters"
        with self.assertRaisesRegex(release.Problem, "interrupted"):
            self.retire(approval)
        self.assertEqual(self.retire()["remaining"][0], "networks")
        self.assertEqual(self.retire(approval)["result"], "verified")
        self.assertEqual(self.writes.count("clusters"), 1)

    def test_lost_archive_reply_reconciles_exact_history(self):
        self.create()
        approval = self.retire()["approval"]
        self.fail_after = "archive/" + state.GITOPS
        with self.assertRaises(release.Problem):
            self.retire(approval)
        self.assertEqual(self.retire()["remaining"], ["archive/" + state.CORE])
        self.retire(approval)
        self.assertEqual(len(set(self.writes)), len(self.writes))

    def test_pending_action_never_skips_other_drift(self):
        self.create()
        approval = self.retire()["approval"]
        self.fail_after = "helm/management-root"
        with self.assertRaises(release.Problem):
            self.retire(approval)
        self.releases.clear()
        with self.assertRaisesRegex(release.Problem, "targets changed"):
            self.retire(approval)
        self.assertEqual(len(self.writes), 1)

    def test_no_archive_until_inventory_verified(self):
        self.create()
        approval = self.retire()["approval"]
        self.verify.side_effect = release.Problem("Unrelated addition")
        with self.assertRaisesRegex(release.Problem, "Unrelated addition"):
            self.retire(approval)
        self.assertEqual(self.writes[-1], "networks")
        self.assertFalse(self.reader.session.delete.called)

    def test_retention_is_explicit(self):
        self.create()
        p = self.retire(decision="retain")
        result = self.retire(p["approval"], "retain")
        self.assertEqual(len(result["state"]["live"]), 2)
        self.reader.session.delete.assert_not_called()
        with self.assertRaises(release.Problem):
            self.retire(decision="archive")

    def test_locks_and_foreign_objects_fail_closed(self):
        self.create()
        for name in ("management/core/default.tflock", "other.tfstate"):
            self.objects.append(dict(self.objects[0], name=name))
            with self.assertRaises(release.Problem):
                self.retire()
            self.objects.pop()
        self.records[state.GITOPS].append(
            {"mode": "managed", "type": "other", "name": "foreign"}
        )
        with self.assertRaisesRegex(release.Problem, "Unrelated"):
            self.retire()

    def test_archive_does_not_force_a_generation(self):
        self.create()
        self.generation_shift = True
        with self.assertRaisesRegex(release.Problem, "archive was refused"):
            self.retire(self.retire()["approval"])
        self.assertEqual(self.writes[-1], "networks")

    def test_reject_new_generation_and_replacement(self):
        self.create()
        original = self.retire()["approval"]
        self.objects[0]["generation"] = "20"
        with self.assertRaises(release.Problem):
            self.retire(original)
        self.objects[0]["generation"] = "1"
        self.releases["helm/management-root"] = "other"
        with self.assertRaises(release.Problem):
            self.retire(original)
        self.assertFalse(self.writes)

    def test_expiry_allows_off_and_retirement_only(self):
        self.create()
        with patch.object(
            lifecycle, "check_window", side_effect=release.Problem("expired")
        ):
            with self.assertRaisesRegex(release.Problem, "expired"):
                self.invoke("access", "--stage", "core")
            self.invoke("access", "--stage", "off")
            self.retire(self.retire()["approval"])
        with self.assertRaisesRegex(release.Problem, "already begun"):
            self.invoke("access", "--stage", "identities")

    def test_off_ignores_stale_lock_and_status_does_not_need_github(self):
        self.create()
        self.objects.append(
            dict(self.objects[0], name="management/core/default.tflock")
        )
        self.invoke("access", "--stage", "off")
        self.workflow.side_effect = RuntimeError("PRIVATE-CONTENT")
        self.assertTrue(self.invoke("access", "--stage", "status")["clean"])
        with self.assertRaisesRegex(release.Problem, "Management check"):
            self.retire()

    def test_block_iam_or_baseline_drift(self):
        self.create()
        approval = self.retire()["approval"]
        self.access.return_value = {"clean": False}
        with self.assertRaisesRegex(release.Problem, "remove temporary"):
            self.retire(approval)
        self.cfg["gcp"]["organizationId"] = "11111111"
        with self.assertRaisesRegex(release.Problem, "baseline"):
            self.retire(approval)
        self.assertFalse(self.writes)

    def test_versioning_mandatory_before_changes(self):
        self.create()
        self.versioning = False
        with self.assertRaisesRegex(release.Problem, "versioned"):
            self.retire()

    def test_preserve_prior_noncurrent_history(self):
        self.objects.append(
            {
                "name": state.CORE,
                "generation": "998",
                "size": "10",
                "timeCreated": "2020-04-05T10:11:12Z",
                "timeDeleted": "2021-12-10T01:01:01Z",
            }
        )
        self.create()
        self.assertEqual(self.retire()["plan"]["state"]["versions"], 3)
        self.objects.pop(0)
        with self.assertRaisesRegex(release.Problem, "history"):
            self.retire()

    def test_fence_on_writer_appearance(self):
        self.create()
        approval = self.retire()["approval"]
        ok = self.workflow.return_value
        self.workflow.side_effect = [ok, ok, dict(ok, state="active")]
        with self.assertRaisesRegex(release.Problem, "workflow"):
            self.retire(approval)
        self.assertFalse(self.writes)

    def test_empty_private_directory_reusable_after_baseline_error(self):
        self.actions.side_effect = release.Problem("Actions unavailable")
        with self.assertRaisesRegex(release.Problem, "Actions unavailable"):
            self.invoke("baseline")
        self.actions.side_effect = None
        self.create()
        with self.assertRaisesRegex(release.Problem, "empty"):
            self.invoke("baseline")

    def test_expired_run_cannot_claim_later_state(self):
        self.create()
        self.cloud = {"pf-child-installer": "123"}
        self.cfg["clusters"]["management"] = None
        self.objects = [o for o in self.objects if o["name"] == state.CORE]
        self.objects[0]["timeCreated"] = (
            datetime.now(UTC) + timedelta(minutes=50)
        ).isoformat()

        class Later(datetime):
            @classmethod
            def now(cls, tz):
                return datetime.now(tz) + timedelta(hours=1)

        with (
            patch.object(state, "datetime", Later),
            self.assertRaisesRegex(release.Problem, "outside this run"),
        ):
            self.retire()
        self.assertFalse(self.writes)

    def test_gitops_must_match_release_and_core_backend(self):
        self.create()
        original = deepcopy(self.records[state.GITOPS])
        for index, change in [
            (0, {"backend": "local"}),
            (0, {"config": {"bucket": "other", "prefix": "management/core"}}),
            (
                0,
                {
                    "config": {
                        "bucket": self.cfg["gcp"]["stateBucket"],
                        "prefix": "foreign",
                    }
                },
            ),
            (0, {"outputs": {"project_id": "another-project"}}),
            (1, {"chart": "../charts/management-root"}),
            (2, {"chart": "other-chart"}),
            (2, {"version": "10.1.0"}),
            (2, {"repository": "https://example.org"}),
        ]:
            with (
                self.subTest(index=index, change=change),
                self.assertRaises(release.Problem),
            ):
                self.records[state.GITOPS] = deepcopy(original)
                self.records[state.GITOPS][index]["instances"][0]["attributes"].update(
                    change
                )
                self.retire()
        self.records[state.GITOPS] = original[1:]
        with self.assertRaisesRegex(release.Problem, "Missing core state"):
            self.retire()
        self.assertFalse(self.writes)

    def test_last_moment_replacement_stops_helm_or_cluster(self):
        self.create()
        for remaining in [{"helm/management-root": "root", "helm/argo-cd": "cd"}, {}]:
            self.releases = remaining
            approval = self.retire()["approval"]
            self.workflow.reset_mock()

            def replace_release(*args):
                if self.workflow.call_count == 3:
                    self.releases["helm/management-root"] = "changed"
                return self.workflow.return_value

            self.workflow.side_effect = replace_release
            with self.assertRaisesRegex(release.Problem, "contents changed"):
                self.retire(approval)
            self.assertFalse(self.writes)
            self.workflow.side_effect = None
            (self.path / "retirement.json").unlink()

    def test_retained_access_must_match_even_when_current_grants_clean(self):
        self.create()
        approval = self.retire()["approval"]
        for mock, drift in [
            (self.actions, "broadened"),
            (self.foundation, {}),
            (self.head, "new"),
        ]:
            original = mock.return_value
            mock.return_value = drift
            with self.assertRaises(release.Problem):
                self.retire(approval)
            self.invoke("access", "--stage", "off")
            mock.return_value = original
        self.assertFalse(self.writes)

    def test_completed_journal_does_not_override_current_inventory(self):
        self.create()
        self.retire(self.retire()["approval"])
        self.verify.side_effect = release.Problem("inventory drift")
        with self.assertRaisesRegex(release.Problem, "inventory drift"):
            self.retire()

    def test_approval_pins_addon_inventory_and_restart_preserves_it(self):
        self.create()
        self.access.return_value = {"clean": True, "operation": "status"}
        journal = self.path / "access.json"
        addons = {"sha256": "a" * 64, "cluster": "observed-cluster"}
        runfiles.save(journal, {"managedAddons": addons})
        first = self.retire()
        self.assertEqual(first["plan"]["managedAddons"], addons)
        runfiles.save(journal, {"managedAddons": {**addons, "sha256": "b" * 64}})
        with self.assertRaisesRegex(release.Problem, "approval|approve"):
            self.retire(first["approval"])
        self.assertFalse(self.writes)
        runfiles.save(journal, {"managedAddons": addons})
        self.fail_after = "clusters"
        with self.assertRaisesRegex(release.Problem, "interrupted"):
            self.retire(first["approval"])
        runfiles.save(journal, {"managedAddons": None})
        with self.assertRaisesRegex(release.Problem, "add-on receipt"):
            self.retire(first["approval"])
        runfiles.save(journal, {"managedAddons": addons})
        self.assertEqual(self.retire(first["approval"])["result"], "verified")

    def test_account_interruption_requires_independent_confirmation(self):
        self.create()
        key = retire_core.NODE
        self.cloud[key] = "123"
        self.fail_after = key
        approval = self.retire()["approval"]
        with self.assertRaisesRegex(release.Problem, "interrupted"):
            self.retire(approval)
        self.assertEqual(self.writes[-1], key)
        pending = runfiles.load(self.path / "retirement.json")
        self.assertEqual(pending["pending"], key)
        proof = {"submission": "prior request", "readbacks": 2, "confirmedAbsent": True}
        confirm = replace(
            self,
            retire_core,
            "confirm_account_absent",
            side_effect=release.Problem("IAM disagreement"),
        )
        with self.assertRaisesRegex(release.Problem, "disagreement"):
            self.retire(approval)
        self.assertFalse(self.reader.session.delete.called)
        self.assertEqual(runfiles.load(self.path / "retirement.json"), pending)
        self.assertEqual(confirm.call_args.args[1:], (key, "123"))
        confirm.side_effect = None
        confirm.return_value = proof
        self.assertEqual(
            self.retire()["remaining"], ["archive/" + name for name in state.STATES]
        )
        self.assertEqual(runfiles.load(self.path / "retirement.json"), pending)
        result = self.retire(approval)
        self.assertEqual(result["accountChecks"][key], proof)
        self.assertEqual(self.writes.count(key), 1)
        self.assertEqual(result["result"], "verified")

    def test_no_replay_on_ambiguous_request_with_account_still_present(self):
        self.invoke("baseline")
        key = retire_core.NODE
        self.cloud[key] = "123"
        preview = self.retire()

        def ambiguous(*args, before_submit):
            before_submit()
            raise release.Problem("pending request")

        with patch.object(retire_core, "delete", side_effect=ambiguous) as delete:
            with self.assertRaisesRegex(release.Problem, "pending request"):
                self.retire(preview["approval"])
            with (
                patch.object(
                    retire_core,
                    "confirm_account_absent",
                    side_effect=release.Problem("Still present"),
                ),
                self.assertRaisesRegex(release.Problem, "Still present"),
            ):
                self.retire(preview["approval"])
            with (
                patch.object(
                    retire_core,
                    "confirm_account_absent",
                    return_value={"confirmedAbsent": True},
                ),
                self.assertRaisesRegex(release.Problem, "still in inventory"),
            ):
                self.retire(preview["approval"])
            self.assertEqual(delete.call_count, 1)
        self.assertEqual(runfiles.load(self.path / "retirement.json")["pending"], key)

    def test_account_precheck_refusal_does_not_create_false_submission(self):
        self.invoke("baseline")
        key = retire_core.NODE
        self.cloud[key] = "123"
        approval = self.retire()["approval"]
        with (
            patch.object(
                retire_core,
                "delete",
                side_effect=retire_core.AccountPrecheckFailed("Denied before request"),
            ),
            self.assertRaisesRegex(release.Problem, "Denied before request"),
        ):
            self.retire(approval)
        self.assertIsNone(runfiles.load(self.path / "retirement.json")["pending"])
        with patch.object(retire_core, "confirm_account_absent") as confirm:
            self.assertEqual(self.retire()["remaining"], [key])
            self.assertEqual(self.retire(approval)["result"], "verified")
            confirm.assert_not_called()
        self.assertEqual(self.writes, [key])

    def test_recheck_preserves_original_confirmed_submission(self):
        self.invoke("baseline")
        key = retire_core.NODE
        self.cloud[key] = "123"
        approval = self.retire()["approval"]
        proof = {"submission": "HTTP 200", "readbacks": 2, "confirmedAbsent": True}

        def delete(ctx, key, cloud, *, before_submit):
            self.delete(ctx, key, cloud, before_submit=before_submit)
            self.workflow.side_effect = release.Problem("fence interrupted")
            return proof

        with (
            patch.object(retire_core, "delete", side_effect=delete),
            self.assertRaisesRegex(release.Problem, "interrupted"),
        ):
            self.retire(approval)
        self.workflow.side_effect = None
        with patch.object(
            retire_core,
            "confirm_account_absent",
            return_value={
                "submission": "prior request",
                "readbacks": 1,
                "confirmedAbsent": True,
            },
        ) as confirm:
            result = self.retire(approval)
            confirm.assert_called_once()
            self.assertEqual(result["accountChecks"][key], proof)
        self.assertEqual(self.writes, [key])

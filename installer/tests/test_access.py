"""Staged IAM tests use fake Google APIs. No credentials or cloud requests."""

import json
import tempfile
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from installer import access, cloud, release, runfiles

CLUSTER = "e" * 64
PROJECT = "adopter-mgmt"
PROJECT_URL = cloud.CRM + "projects/30303"
IAM = cloud.IAM + "projects/" + PROJECT
ACCOUNTS = IAM + "/serviceAccounts/"
STATE = cloud.STORAGE + PROJECT + "-state/o/management%2Fcore%2Fdefault.tfstate"
RUN = "2b" * 16
ROLE = "projects/" + PROJECT + "/roles/pfCache_" + RUN
ADMIN = "roles/iam.serviceAccountAdmin"
MEMBER = "serviceAccount:pf-deployer@adopter-mgmt.iam.gserviceaccount.com"
NODE = "pf-management-nodes"
KCC = "pf-management-kcc"
CHILD = "pf-child-installer"
NAMES = {NODE: "111", KCC: "222", CHILD: "333"}
OTHER = {
    "role": "roles/viewer",
    "members": ["user:other@example.org"],
    "condition": {"title": "Unrelated", "expression": "true"},
}
KSA = {
    "role": "roles/iam.workloadIdentityUser",
    "members": [
        "serviceAccount:adopter-mgmt.svc.id.goog[environments/child-installer]"
    ],
}


def reply(row):
    return Mock(status_code=200, json=Mock(return_value=deepcopy(row)))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.reader = cloud.Reader(MagicMock())
        self.reader.session.request.side_effect = self.intercept
        self.now = datetime.now(UTC).replace(microsecond=0)
        self.stop = (self.now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.cfg = release.read(release.HERE / "example.json")
        self.cfg["budget"]["stopAtUTC"] = self.stop
        self.cfg["gcp"]["organizationId"] = "22222"
        self.cfg["clusters"]["management"] = CLUSTER
        self.cluster_id = CLUSTER
        self.pools = [
            {
                "name": "management",
                "status": "RUNNING",
                "config": {
                    "shieldedInstanceConfig": {
                        "enableSecureBoot": True,
                        "enableIntegrityMonitoring": True,
                    }
                },
            }
        ]
        self.nodes = [
            {
                "metadata": {"labels": {"cloud.google.com/gke-nodepool": "management"}},
                "status": {
                    "conditions": [{"type": "Ready", "status": "True"}],
                    "addresses": [{"type": "InternalIP"}],
                },
            }
        ]
        self.disabled = set()
        self.cfg["gcp"].update(
            managementProject=PROJECT, stateBucket=PROJECT + "-state"
        )
        self.ctx = {
            "config": self.cfg,
            "info": {"zone": "us-central1-a"},
            "project": PROJECT,
            "number": "30303",
            "reader": self.reader,
            "run_id": RUN,
            "baseline_sha": "a" * 64,
            "directory": self.path,
            "start": self.now,
            "fence": Mock(),
        }
        self.writes = []
        self.fail_at = None
        self.accounts = {"pf-deployer": "101"}
        self.policies = {
            PROJECT_URL: {
                "etag": "project",
                "version": 3,
                "bindings": [deepcopy(OTHER)],
            }
        }
        self.cache = None
        self.generation = "550"
        self.records = []

    def provision(self):
        # Terraform creates nodes once and the two controllers via for_each.
        self.accounts.update(NAMES)
        attrs = []
        for slug, uid in NAMES.items():
            self.policies[ACCOUNTS + uid] = {"etag": uid}
            attrs.append(
                {
                    "attributes": {
                        "unique_id": uid,
                        "email": slug + "@adopter-mgmt.iam.gserviceaccount.com",
                        "project": PROJECT,
                    }
                }
            )
        attrs[1]["index_key"] = "kcc"
        attrs[2]["index_key"] = "installer"
        self.records = [
            {
                "mode": "managed",
                "name": "nodes",
                "type": "google_service_account",
                "instances": attrs[:1],
            },
            {
                "mode": "managed",
                "name": "controller",
                "type": "google_service_account",
                "instances": attrs[1:],
            },
        ]

    def intercept(self, method, url, **kwargs):
        self.assertFalse(kwargs["allow_redirects"])
        self.assertGreater(kwargs["timeout"], 0)
        if method == "GET":
            if url.startswith("https://a.gke.goog/"):
                rows = []
                if url.endswith("/nodes"):
                    rows = self.nodes
                if url.endswith("/namespaces"):
                    rows = [
                        {"metadata": {"name": n}} for n in ("kube-system", "default")
                    ]
                return reply({"items": rows})
            if url == cloud.CRM + "projects/" + PROJECT:
                return reply(
                    {
                        "state": "ACTIVE",
                        "parent": "organizations/22222",
                        "projectId": PROJECT,
                    }
                )
            if (
                url
                == "https://container.googleapis.com/v1/projects/adopter-mgmt/locations/us-central1-a/clusters/pf-management"
            ):
                return reply(
                    {
                        "id": self.cluster_id,
                        "nodePools": self.pools,
                        "name": "pf-management",
                        "location": "us-central1-a",
                        "status": "RUNNING",
                        "controlPlaneEndpointsConfig": {
                            "dnsEndpointConfig": {"endpoint": "a.gke.goog"},
                            "ipEndpointsConfig": {"enabled": False},
                        },
                    }
                )
            if url.startswith(ACCOUNTS):
                email = url.removeprefix(ACCOUNTS)
                slug = email.split("@")[0]
                self.assertEqual(email, slug + "@adopter-mgmt.iam.gserviceaccount.com")
                if slug not in self.accounts:
                    return Mock(status_code=404)
                return reply(
                    {
                        "email": email,
                        "disabled": slug in self.disabled,
                        "projectId": PROJECT,
                        "uniqueId": self.accounts[slug],
                    }
                )
            if url == STATE:
                if kwargs["params"] == {"fields": "generation"}:
                    return reply({"generation": self.generation})
                self.assertEqual(
                    kwargs["params"], {"generation": self.generation, "alt": "media"}
                )
                return reply(
                    {
                        "version": 4,
                        "serial": 1,
                        "lineage": "PRIVATE-STATE",
                        "resources": self.records,
                    }
                )
            if url == cloud.IAM + ROLE:
                return reply(self.cache) if self.cache else Mock(status_code=404)
            if url == cloud.USER:
                return reply(
                    {"email": self.cfg["gcp"]["account"], "verified_email": True}
                )
            self.fail("Unknown read " + url)
        if url.endswith(":getIamPolicy"):
            resource = url.removesuffix(":getIamPolicy")
            self.assertEqual(method, "POST")
            if resource == PROJECT_URL:
                self.assertEqual(
                    kwargs["json"], {"options": {"requestedPolicyVersion": 3}}
                )
            else:
                self.assertEqual(
                    kwargs["params"], {"options.requestedPolicyVersion": 3}
                )
                self.assertNotIn("json", kwargs)
            return reply(self.policies[resource])
        self.writes.append((method, url))
        self.assertTrue((self.path / "access.json").exists())
        self.assertTrue(runfiles.load(self.path / "access.json")["pending"])
        if method == "POST" and url == IAM + "/roles":
            self.assertIsNone(self.cache)
            payload = kwargs["json"]
            self.assertEqual(payload["roleId"], "pfCache_" + RUN)
            self.cache = {**payload["role"], "name": ROLE, "etag": "cache"}
            output = self.cache
        elif method == "DELETE" and url == cloud.IAM + ROLE:
            self.assertEqual(kwargs["params"]["etag"], self.cache["etag"])
            self.cache.update(deleted=True)
            output = self.cache
        elif method == "POST" and url.endswith(":setIamPolicy"):
            resource = url.removesuffix(":setIamPolicy")
            policy = kwargs["json"]["policy"]
            self.assertEqual(kwargs["json"]["updateMask"], "bindings,etag")
            self.assertEqual(policy["version"], 3)
            self.assertEqual(policy["etag"], self.policies[resource]["etag"])
            self.policies[resource] = dict(policy, etag="new-" + str(len(self.writes)))
            output = self.policies[resource]
        else:
            self.fail("Unknown write " + url)
        if len(self.writes) == self.fail_at:
            raise OSError("PRIVATE-RESPONSE")
        return reply(output)

    def apply(self, stage):
        proposal = access.run(self.ctx, stage)
        return access.run(self.ctx, stage, proposal["approval"])

    def status(self):
        return access.run(self.ctx, "status")

    def check(self):
        with patch.object(cloud, "_connect", return_value=self.reader):
            access.check_core(self.cfg)


class Stages(Fixture):
    def test_preview_repeats_without_mutation_and_requires_exact_approval(self):
        self.assertTrue(self.status()["clean"])
        before = access.run(self.ctx, "identities")
        self.assertEqual(before, access.run(self.ctx, "identities"))
        self.assertEqual(before["changes"], ["project"])
        for stage, approval in [
            ("status", "a"),
            ("identities", "bad"),
            ("off", before["approval"]),
        ]:
            with self.assertRaises(release.Problem):
                access.run(self.ctx, stage, approval)
        self.policies[PROJECT_URL]["etag"] = "updated"
        with self.assertRaises(release.Problem):
            access.run(self.ctx, "identities", before["approval"])
        self.assertFalse(self.writes)
        self.assertFalse(list(self.path.iterdir()))

    def test_full_cycle(self):
        identities = self.apply("identities")
        self.assertEqual(
            {b["role"] for b in identities["current"]["project"]},
            {"roles/iam.serviceAccountViewer", "roles/iam.serviceAccountCreator"},
        )
        self.assertEqual(self.policies[PROJECT_URL]["bindings"][0], OTHER)
        self.assertFalse(self.status()["clean"])
        self.provision()
        core = self.apply("core")
        self.assertEqual(core["accounts"], NAMES)
        self.assertEqual(len(core["current"]["project"]), 5)
        self.assertEqual(
            core["current"][NODE][0]["role"], "roles/iam.serviceAccountUser"
        )
        for name in (KCC, CHILD):
            self.assertEqual(core["current"][name][0]["role"], ADMIN)
        self.assertEqual(
            set(self.cache["includedPermissions"]),
            {
                "artifactregistry.repositories.create",
                "artifactregistry.repositories.get",
                "resourcemanager.projects.get",
                "resourcemanager.projects.getIamPolicy",
                "serviceusage.services.use",
            },
        )
        for bindings in core["current"].values():
            for b in bindings:
                self.assertEqual(b["members"], [MEMBER])
                self.assertEqual(b["condition"]["title"], "pf-install-" + RUN)
                expression = f"request.time < timestamp('{self.stop}')"
                if b["role"] == "roles/resourcemanager.projectIamAdmin":
                    expression += " && api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly(['roles/container.defaultNodeServiceAccount', 'roles/artifactregistry.reader'])"
                self.assertEqual(b["condition"]["expression"], expression)
        self.check()
        self.assertEqual(self.apply("core")["completed"], [])
        # Terraform's own bindings must survive the change to GitOps and off.
        child = self.policies[ACCOUNTS + "333"]
        child["bindings"].append(deepcopy(KSA))
        child["etag"] = "terraform"
        node = {
            "role": "roles/artifactregistry.reader",
            "members": [
                "serviceAccount:pf-management-nodes@adopter-mgmt.iam.gserviceaccount.com"
            ],
        }
        self.policies[PROJECT_URL]["bindings"].append(node)
        self.policies[PROJECT_URL]["etag"] = "terraform"
        gitops = self.apply("gitops")
        self.assertEqual(
            [b["role"] for b in gitops["current"]["project"]], ["roles/container.admin"]
        )
        self.assertFalse(any(gitops["current"][slug] for slug in NAMES))
        self.assertTrue(self.apply("off")["clean"])
        self.assertTrue(self.cache["deleted"])
        self.assertEqual(self.policies[PROJECT_URL]["bindings"], [OTHER, node])
        self.assertEqual(self.policies[ACCOUNTS + "333"]["bindings"], [KSA])
        self.assertEqual(self.ctx["fence"].call_count, len(self.writes))
        self.assertEqual(self.apply("off")["completed"], [])
        with self.assertRaises(release.Problem):
            self.apply("identities")
        self.accounts = {"pf-deployer": "101"}
        self.assertTrue(self.status()["clean"])
        journal = self.path / "access.json"
        self.assertEqual(journal.stat().st_mode & 0o777, 0o600)
        events = runfiles.load(journal)["events"]
        self.assertEqual(
            [evt["stage"] for evt in events if evt["event"] == "verified"],
            ["identities", "core", "core", "gitops", "off", "off"],
        )
        for marker in ["user:other@example.org", "PRIVATE-STATE", "PRIVATE-RESPONSE"]:
            self.assertNotIn(marker, journal.read_text() + json.dumps(core))

    def test_replaced_identity_or_state_rejected_before_any_access(self):
        self.provision()
        other = deepcopy(self.records)
        for mutate in (
            lambda s: s[0]["instances"][0]["attributes"].update(unique_id="789"),
            lambda s: s[0]["instances"][0]["attributes"].update(project="different"),
            lambda s: s[1]["instances"][0].update(index_key="installer"),
            lambda s: s[1].update(module="different"),
            lambda s: s[1]["instances"][0].update(status="tainted"),
            lambda s: s[1]["instances"].pop(),
            lambda s: s.append(deepcopy(s[0])),
        ):
            self.records = deepcopy(other)
            mutate(self.records)
            with self.assertRaises(release.Problem):
                self.apply("core")
        self.assertFalse(self.writes)

    def test_gitops_refuses_transitional_or_unprotected_nodes(self):
        self.provision()
        pools, nodes = deepcopy(self.pools), deepcopy(self.nodes)
        for mutate in [
            lambda: self.pools.clear(),
            lambda: self.pools[0].update(name="default-pool"),
            lambda: self.pools[0].update(status="PROVISIONING"),
            lambda: self.pools[0]["config"]["shieldedInstanceConfig"].update(
                enableSecureBoot=False
            ),
            lambda: self.pools[0]["config"]["shieldedInstanceConfig"].pop(
                "enableIntegrityMonitoring"
            ),
            lambda: self.nodes.clear(),
            lambda: self.nodes[0]["status"]["conditions"][0].update(status="False"),
            lambda: self.nodes[0]["status"]["addresses"].append({"type": "ExternalIP"}),
            lambda: self.nodes[0]["metadata"].update(
                labels={"cloud.google.com/gke-nodepool": "default-pool"}
            ),
        ]:
            self.pools, self.nodes = deepcopy(pools), deepcopy(nodes)
            mutate()
            with self.assertRaises(release.Problem):
                self.apply("gitops")
        self.assertFalse(self.writes)

    def test_gitops_approval_and_off_preserve_addon_receipt(self):
        self.provision()
        first = {"sha256": "first"}
        other = {"sha256": "changed"}
        with patch.object(
            access.retire_gitops, "capture_addons", return_value=first
        ) as capture:
            preview = access.run(self.ctx, "gitops")
            self.assertEqual(preview["managedAddons"], first)
            self.assertFalse((self.path / "access.json").exists())
            capture.return_value = other
            with self.assertRaisesRegex(release.Problem, "fresh access plan"):
                access.run(self.ctx, "gitops", preview["approval"])
            self.assertFalse(self.writes)
            capture.return_value = first
            self.apply("gitops")
            self.apply("off")
        self.assertEqual(
            runfiles.load(self.path / "access.json")["managedAddons"], first
        )

    def test_gitops_requires_matching_immutable_cluster(self):
        self.provision()
        self.cluster_id = "d" * 64
        with self.assertRaises(release.Problem):
            self.apply("gitops")
        self.cluster_id = CLUSTER
        plan = access.run(self.ctx, "gitops")
        self.assertEqual(plan["managementCluster"], CLUSTER)
        self.ctx["fence"].side_effect = lambda: setattr(self, "cluster_id", "d" * 64)
        with self.assertRaises(release.Problem):
            access.run(self.ctx, "gitops", plan["approval"])
        self.assertFalse(self.writes)

    def test_disabled_accounts_cannot_gain_but_can_lose_access(self):
        self.provision()
        self.apply("core")
        self.disabled.update([NODE, "pf-deployer"])
        self.assertFalse(self.status()["clean"])
        with self.assertRaises(release.Problem):
            self.apply("core")
        self.assertTrue(self.apply("off")["clean"])

    def test_replaced_controller_mid_apply_aborts_before_grant(self):
        self.provision()
        self.ctx["fence"].side_effect = lambda: self.accounts.update({CHILD: "919"})
        with self.assertRaises(release.Problem):
            self.apply("core")
        self.assertFalse(self.writes)

    def test_generation_changes_invalidate_preview(self):
        self.provision()
        plan = access.run(self.ctx, "core")
        self.generation = "551"
        with self.assertRaises(release.Problem):
            access.run(self.ctx, "core", plan["approval"])
        self.assertFalse(self.writes)

    def test_replaced_deployer_invalidates_approval_and_journal(self):
        proposal = access.run(self.ctx, "identities")
        self.accounts["pf-deployer"] = "999"
        with self.assertRaises(release.Problem):
            access.run(self.ctx, "identities", proposal["approval"])
        self.assertFalse(self.writes)
        self.apply("identities")
        self.accounts["pf-deployer"] = "888"
        with self.assertRaises(release.Problem):
            self.apply("off")

    def test_changed_policy_etag_while_applying(self):
        self.ctx["fence"].side_effect = lambda: self.policies[PROJECT_URL].update(
            etag="other"
        )
        with self.assertRaises(release.Problem):
            self.apply("identities")
        self.assertEqual(self.status()["pending"], "identities")
        self.assertFalse(self.writes)

    def test_legacy_and_conditional_account_checks(self):
        self.provision()
        self.apply("core")
        self.check()
        self.policies[ACCOUNTS + "222"]["bindings"][0]["condition"]["expression"] = (
            "true"
        )
        with self.assertRaises(release.Problem):
            self.check()
        for uid in NAMES.values():
            del self.policies[ACCOUNTS + uid]["bindings"][0]["condition"]
        self.check()
        self.accounts[CHILD] = "555"
        with self.assertRaises(release.Problem):
            self.check()

    def test_expiry_blocks_new_access_and_not_removal(self):
        self.provision()
        self.apply("core")
        with patch.object(access, "datetime", wraps=datetime) as t:
            t.now.return_value = self.now + timedelta(hours=3)
            self.assertTrue(self.status()["expired"])
            with self.assertRaises(release.Problem):
                self.check()
            with self.assertRaises(release.Problem):
                self.apply("gitops")
            self.assertTrue(self.apply("off")["clean"])

    def test_expiry_between_writes_recovers(self):
        self.provision()
        with patch.object(access, "datetime", wraps=datetime) as t:
            t.now.return_value = self.now

            def expire():
                if self.writes:
                    t.now.return_value = self.now + timedelta(hours=3)

            self.ctx["fence"].side_effect = expire
            with self.assertRaises(release.Problem):
                self.apply("core")
            self.assertEqual(len(self.writes), 1)
            self.assertEqual(self.status()["pending"], "core")
            self.assertTrue(self.apply("off")["clean"])


class Recovery(Fixture):
    def test_lost_response_after_role_creation(self):
        self.provision()
        self.fail_at = 1
        with self.assertRaises(release.Problem) as error:
            self.apply("core")
        self.assertNotIn("PRIVATE-RESPONSE", str(error.exception))
        self.assertTrue(self.status()["customRoleActive"])
        self.assertEqual(self.status()["pending"], "core")
        self.assertTrue(self.apply("off")["clean"])
        self.assertEqual(len(self.writes), 2)

    def test_lost_response_after_account_policy(self):
        self.provision()
        self.fail_at = 3
        with self.assertRaises(release.Problem):
            self.apply("core")
        status = self.status()
        self.assertEqual(status["pending"], "core")
        self.assertTrue(status["current"][KCC])
        self.assertEqual(status["completed"], ["create cache role", NODE])
        self.assertEqual(self.apply("core")["completed"], [CHILD, "project"])
        self.assertEqual(len(self.writes), 5)
        self.assertTrue(self.apply("off")["clean"])

    def test_lost_response_after_off(self):
        self.provision()
        self.apply("core")
        self.fail_at = len(self.writes) + 5
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertEqual(self.status()["pending"], "off")
        self.assertEqual(self.apply("off")["completed"], [])
        self.assertTrue(self.status()["clean"])

    def test_unrecognized_grant_preserved_and_blocks_escalation(self):
        self.apply("identities")
        foreign = {"role": "roles/owner", "members": [MEMBER]}
        self.policies[PROJECT_URL]["bindings"].append(deepcopy(foreign))
        self.assertEqual(self.status()["conflicts"], ["project"])
        with self.assertRaises(release.Problem):
            self.apply("identities")
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertEqual(self.policies[PROJECT_URL]["bindings"], [OTHER, foreign])
        self.assertFalse(self.status()["clean"])

    def test_unapproved_binding_with_matching_title_is_never_deleted(self):
        self.apply("identities")
        foreign = deepcopy(self.status()["current"]["project"][0])
        foreign["role"] = "roles/container.admin"
        self.policies[PROJECT_URL]["bindings"].append(deepcopy(foreign))
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertEqual(self.policies[PROJECT_URL]["bindings"], [OTHER, foreign])

    def test_missing_journal_cannot_claim_existing_grants(self):
        self.apply("identities")
        (self.path / "access.json").unlink()
        self.assertFalse(self.status()["clean"])
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertEqual(len(self.writes), 1)

    def test_role_collision_or_drift_refuses_use_and_deletion(self):
        self.provision()
        self.cache = {"name": ROLE, "etag": "foreign"}
        with self.assertRaises(release.Problem):
            self.apply("core")
        self.assertFalse(self.writes)
        self.cache = None
        self.apply("core")
        self.cache.update(etag="changed")
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertFalse(self.cache.get("deleted"))
        self.assertEqual(self.policies[PROJECT_URL]["bindings"], [OTHER])
        self.assertEqual(self.status()["conflicts"], ["custom role"])

    def test_added_principal_protects_custom_role_from_deletion(self):
        self.provision()
        self.apply("core")
        foreign = {"role": ROLE, "members": ["group:other@example.org"]}
        self.policies[PROJECT_URL]["bindings"].append(foreign)
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertFalse(self.cache.get("deleted"))
        self.assertEqual(self.policies[PROJECT_URL]["bindings"], [OTHER, foreign])
        self.assertFalse(self.status()["clean"])

    def test_changed_binding_cannot_be_adopted_or_deleted(self):
        self.provision()
        self.apply("core")
        target = self.policies[ACCOUNTS + "333"]["bindings"][0]
        target["condition"]["expression"] = "true"
        with self.assertRaises(release.Problem):
            self.apply("gitops")
        with self.assertRaises(release.Problem):
            self.apply("off")
        self.assertEqual(self.status()["conflicts"], [CHILD])
        self.assertEqual(self.policies[ACCOUNTS + "333"]["bindings"], [target])

    def test_ambiguous_or_unsafe_policies_and_journals(self):
        self.policies[PROJECT_URL]["version"] = 1
        with self.assertRaises(release.Problem):
            self.apply("identities")
        self.policies[PROJECT_URL]["version"] = 3
        self.policies[PROJECT_URL].pop("etag")
        with self.assertRaises(release.Problem):
            self.apply("identities")
        self.policies[PROJECT_URL]["etag"] = "project"
        (self.path / "access.json").symlink_to(self.path / "missing")
        with self.assertRaises(release.Problem):
            self.apply("identities")
        self.assertFalse(self.writes)

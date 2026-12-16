"""Offline ownership, drift and command checks for disposable management projects."""

import json
import os
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import cloud
from installer import retire_core as core
from installer.release import Problem

PROJECT = "sample-mgmt"
ZONE = "us-central1-a"
REGION = "us-central1"
NUMBER = "123456789"
ROOT = "projects/" + PROJECT
REGIONAL = ROOT + "/regions/" + REGION
VPC = ROOT + "/global/networks/pf-management"
SUBNET = REGIONAL + "/subnetworks/pf-management"
ZONAL = ROOT + "/zones/" + ZONE
CLUSTER = "abcdef123456"
NAME = "pf-management"
OPERATOR = "operator@example.org"


def fixtures():
    now = datetime.now(UTC)
    start = now - timedelta(minutes=5)
    at = (now - timedelta(minutes=2)).isoformat()
    gcp = {
        "account": OPERATOR,
        "managementProject": PROJECT,
        "region": REGION,
        "zone": ZONE,
    }
    ctx = {
        "project": PROJECT,
        "number": NUMBER,
        "run_id": "a" * 32,
        "start": start,
        "config": {
            "gcp": gcp,
            "budget": {"stopAtUTC": (now + timedelta(hours=1)).isoformat()},
            "clusters": {"management": CLUSTER},
        },
        "info": {
            "project": PROJECT,
            "region": REGION,
            "zone": ZONE,
            "managementRanges": {
                "master": "172.30.255.240/28",
                "nodes": "10.240.0.0/24",
            },
        },
    }
    original = {kind: [] for kind in core.CATEGORIES}
    original.update(
        networks=[{"id": "1", "name": "default", "labels": {"private": "omit-me"}}],
        subnets=[{"id": "2", "name": "default"}, {"id": "3", "name": "default"}],
        serviceAccounts=[{"email": core._email(ctx, "pf-deployer"), "uniqueId": "4"}],
        instances=[
            {"id": "5", "name": "unrelated", "metadata": {"private": "omit-me"}}
        ],
        repositories=[
            {
                "name": ROOT + "/locations/" + REGION + "/repositories/customer",
                "createTime": at,
            }
        ],
        policy={
            "bindings": [
                {"role": "roles/owner", "members": ["user:omit-me@example.org"]}
            ]
        },
    )
    live = deepcopy(original)
    tf = {"version": 4, "lineage": "abc", "serial": 4, "resources": []}

    def managed(kind, attrs, name="management", index=None):
        tf["resources"].append(
            {
                "mode": "managed",
                "type": "google_" + kind,
                "name": name,
                "instances": [{"index_key": index, "attributes": attrs}],
            }
        )

    for i, (kind, type_, path) in enumerate(
        [
            ("networks", "network", VPC),
            ("subnets", "subnetwork", SUBNET),
            ("routers", "router", REGIONAL + "/routers/" + NAME),
        ],
        10,
    ):
        live[kind].append(
            {
                "name": NAME,
                "id": str(i),
                "selfLink": "https://www.googleapis.com/compute/v1/" + path,
                "ipCidrRange": "10.240.0.0/24",
                "network": VPC,
                "region": REGIONAL,
                "creationTimestamp": at,
            }
        )
        attrs = {"name": NAME, "id": path, "project": PROJECT}
        if kind == "networks":
            attrs.update(numeric_id=str(i), network_id=str(i))
        else:
            attrs.update(creation_timestamp=at, ip_cidr_range="10.240.0.0/24")
        managed("compute_" + type_, attrs)
    live["routers"][0]["nats"] = [
        {
            "name": NAME,
            "natIpAllocateOption": "AUTO_ONLY",
            "sourceSubnetworkIpRangesToNat": "LIST_OF_SUBNETWORKS",
            "subnetworks": [{"name": SUBNET}],
        }
    ]
    managed("compute_router_nat", {"name": NAME, "router": NAME, "region": REGION})
    pe = "gke-pf-management-26bc875d-pe-subnet"
    pe_path = REGIONAL + "/subnetworks/" + pe
    live["subnets"].append(
        {
            "name": pe,
            "id": "20",
            "selfLink": pe_path,
            "network": VPC,
            "region": REGIONAL,
            "creationTimestamp": at,
            "ipCidrRange": "172.30.255.240/28",
            "description": "Control Plane Endpoint Subnetwork",
            "purpose": "PRIVATE",
        }
    )
    live["clusters"].append(
        {
            "name": NAME,
            "id": CLUSTER,
            "location": ZONE,
            "status": "RUNNING",
            "network": NAME,
            "subnetwork": SUBNET,
            "createTime": at,
            "workloadIdentityConfig": {"workloadPool": PROJECT + ".svc.id.goog"},
            "nodePools": [
                {
                    "name": "management",
                    "config": {"serviceAccount": core._email(ctx, core.NODE)},
                }
            ],
            "masterAuth": {"clusterCaCertificate": "CA"},
            "controlPlaneEndpointsConfig": {
                "dnsEndpointConfig": {"endpoint": "test.gke.goog"},
                "ipEndpointsConfig": {"privateEndpointSubnetwork": pe_path},
            },
        }
    )
    managed(
        "container_cluster",
        {
            "name": NAME,
            "location": ZONE,
            "id": ROOT + "/locations/" + ZONE + "/clusters/" + NAME,
            "master_auth": [{"cluster_ca_certificate": "CA"}],
            "control_plane_endpoints_config": [
                {"dns_endpoint_config": [{"endpoint": "test.gke.goog"}]}
            ],
        },
    )
    managed(
        "container_node_pool", {"name": "management", "cluster": NAME, "location": ZONE}
    )
    for slug, source in core.CACHES.items():
        path = ROOT + "/locations/" + REGION + "/repositories/" + slug
        live["repositories"].append(
            {
                "name": path,
                "createTime": at,
                "mode": "REMOTE_REPOSITORY",
                "format": "DOCKER",
                "remoteRepositoryConfig": {"commonRepository": {"uri": source}},
            }
        )
        managed(
            "artifact_registry_repository",
            {"id": path, "repository_id": slug, "location": REGION, "create_time": at},
            "image_cache",
            slug,
        )
    policies = {}
    for idx, (slug, (name, key)) in enumerate(core.ACCOUNTS.items(), 30):
        email = core._email(ctx, slug)
        live["serviceAccounts"].append(
            {"email": email, "uniqueId": str(idx), "projectId": PROJECT}
        )
        managed("service_account", {"unique_id": str(idx), "email": email}, name, key)
        policies[email] = {}
        if key:
            ksa = core._ksa(ctx, key)
            policies[email] = {
                "bindings": [{"role": core.WORKLOAD_ROLE, "members": [ksa]}]
            }
            managed(
                "service_account_iam_member",
                {
                    "service_account_id": ROOT + "/serviceAccounts/" + email,
                    "member": ksa,
                    "role": core.WORKLOAD_ROLE,
                },
                "workload",
                key,
            )
    for role in core.NODE_ROLES:
        member = "serviceAccount:" + core._email(ctx, core.NODE)
        live["policy"]["bindings"].append({"role": role, "members": [member]})
        managed("project_iam_member", {"member": member, "role": role}, "nodes", role)
    pool = "gke-pf-management-management-51d37adc"
    disk = ZONAL + "/disks/" + pool + "-a4q7"
    for idx, (kind, name) in enumerate(
        [
            ("instances", pool + "-a4q7"),
            ("disks", pool + "-a4q7"),
            ("templates", pool),
            ("groups", pool + "-grp"),
            ("addresses", "nat-auto-ip-9182"),
            ("firewalls", "gke-" + NAME + "-" + CLUSTER[:8] + "-vms"),
            ("routes", "default-route-1234"),
        ],
        40,
    ):
        live[kind].append(
            {
                "id": str(idx),
                "creationTimestamp": at,
                "name": name,
                "network": VPC,
                "zone": ZONAL,
                "region": REGIONAL,
            }
        )
    live["instances"][-1].update(
        networkInterfaces=[{"network": VPC}],
        serviceAccounts=[{"email": core._email(ctx, core.NODE)}],
        disks=[{"source": disk, "boot": True, "autoDelete": True}],
    )
    live["disks"][0].update(selfLink=disk)
    live["addresses"][0].update(addressType="EXTERNAL")
    return ctx, original, live, tf, policies


class Core(unittest.TestCase):
    def setUp(self):
        self.ctx, self.original, self.live, self.tf, self.policies = fixtures()
        self.inventory = self.enterContext(
            patch.object(core, "_inventory", return_value=self.original)
        )
        self.gcloud = self.enterContext(
            patch.object(core, "_gcloud", side_effect=self.gcp)
        )
        self.before = core.baseline(self.ctx)
        self.inventory.return_value = self.live

    def gcp(self, _ctx, *cmd, write=False):
        if write:
            self.fail("Unexpected write")
        if cmd == ("iam", "service-accounts", "list"):
            return self.live["serviceAccounts"]
        if cmd[:3] == ("iam", "service-accounts", "keys"):
            return []
        if cmd[:3] == ("iam", "service-accounts", "get-iam-policy"):
            return self.policies[cmd[3]]
        self.fail("Unexpected provider call")

    def inspect(self):
        return core.inspect(self.ctx, self.before, self.tf, CLUSTER)

    def test_whole_core_and_redaction(self):
        found = self.inspect()
        self.assertEqual(len(found), 15)
        self.assertEqual(len(self.tf["resources"]), 16)
        self.assertEqual(
            core.actions(self.ctx, found),
            [
                "clusters",
                "nat",
                "routers",
                "subnets",
                "networks",
                *core.CACHES,
                *core.NODE_ROLES,
                "ksa-kcc",
                "ksa-installer",
                *core.ACCOUNTS,
            ],
        )
        self.assertEqual(found["clusters"], CLUSTER)
        self.assertEqual(found["ksa-installer"], found["pf-child-installer"])
        self.assertNotIn("omit-me", json.dumps(self.before))
        self.assertNotIn("unrelated", json.dumps(found))
        self.assertNotIn("pf-deployer", json.dumps(found))
        self.assertNotIn("pe-subnet", json.dumps(found))

    def test_preexisting_collision_is_preserved(self):
        for kind in (
            "networks",
            "routers",
            "subnets",
            "repositories",
            "serviceAccounts",
            "clusters",
        ):
            candidate = deepcopy(self.original)
            candidate[kind] = self.live[kind]
            self.inventory.return_value = candidate
            with self.subTest(kind=kind), self.assertRaises(Problem):
                core.baseline(self.ctx)

    def test_no_cluster_or_state_before_install(self):
        self.inventory.return_value = self.original
        self.assertFalse(core.inspect(self.ctx, self.before, None, None))
        self.assertTrue(core.verify(self.ctx, self.before)["matched"])

    def test_early_identity_install(self):
        only = deepcopy(self.original)
        only["serviceAccounts"] = self.live["serviceAccounts"]
        self.inventory.return_value = only
        self.policies = {key: {} for key in self.policies}
        self.tf["resources"] = [
            r for r in self.tf["resources"] if r["type"] == "google_service_account"
        ]
        self.assertEqual(
            set(core.inspect(self.ctx, self.before, self.tf, None)), set(core.ACCOUNTS)
        )

    def test_agent_exception_requires_exact_identity(self):
        after = deepcopy(self.original)
        after["subnets"].reverse()
        self.inventory.return_value = after
        for role, agent in core.AGENTS.items():
            after["policy"]["bindings"].append(
                {
                    "role": role,
                    "members": [
                        f"serviceAccount:service-{NUMBER}@gcp-sa-{agent}.iam.gserviceaccount.com"
                    ],
                }
            )
        report = core.verify(self.ctx, self.before)
        self.assertEqual(len(report["categories"]), 18)
        self.assertEqual(report["googleManagedAdditions"], sorted(core.AGENTS))
        after["policy"]["bindings"][-1]["members"] = [
            "serviceAccount:custom@example.org"
        ]
        with self.assertRaises(Problem):
            core.verify(self.ctx, self.before)

    def test_survivors_and_iam_drift(self):
        for kind in core.CATEGORIES:
            candidate = deepcopy(self.original)
            candidate[kind].append(
                {
                    "id": "991",
                    "uniqueId": "992",
                    "name": "foreign",
                    "createTime": "2025-01-01T00:00:00Z",
                }
            )
            self.inventory.return_value = candidate
            with self.subTest(kind=kind), self.assertRaises(Problem):
                core.verify(self.ctx, self.before)
        self.inventory.return_value = deepcopy(self.original)
        self.inventory.return_value["policy"]["bindings"].clear()
        with self.assertRaises(Problem):
            core.verify(self.ctx, self.before)

    def test_ownership_attack_refused(self):
        for desc, edit in [
            ("network substitution", lambda x: x["networks"][-1].update(id="997")),
            (
                "router substitution",
                lambda x: x["routers"][0].update(
                    creationTimestamp=self.ctx["start"].isoformat()
                ),
            ),
            ("extra NAT", lambda x: x["routers"][0]["nats"].append({"name": "other"})),
            ("another network", lambda x: x["routers"][0].update(network="foreign")),
            ("pe subnet", lambda x: x["subnets"][-1].update(purpose="different")),
            (
                "wrong IP range",
                lambda x: x["subnets"][-2].update(ipCidrRange="10.0.0.0/24"),
            ),
            (
                "mixed owner",
                lambda x: x["networks"][-1].update(peerings=[{"name": "other"}]),
            ),
            ("different GKE", lambda x: x["clusters"][0].update(id="foreign")),
            (
                "wrong CA",
                lambda x: x["clusters"][0]["masterAuth"].update(
                    clusterCaCertificate="foreign"
                ),
            ),
            (
                "extra node",
                lambda x: x["clusters"][0]["nodePools"].append({"name": "other"}),
            ),
            (
                "extra disk",
                lambda x: x["instances"][-1]["disks"].append({"name": "other"}),
            ),
            (
                "wrong cache mode",
                lambda x: x["repositories"][-1].update(mode="STANDARD_REPOSITORY"),
            ),
            (
                "replaced cache",
                lambda x: x["repositories"][-1].update(
                    createTime=self.ctx["start"].isoformat()
                ),
            ),
            (
                "foreign project",
                lambda x: x["serviceAccounts"][-1].update(projectId="other"),
            ),
            (
                "replaced identity",
                lambda x: x["serviceAccounts"][-1].update(uniqueId="999"),
            ),
            ("baseline missing", lambda x: x["subnets"].pop(0)),
            (
                "extra grants",
                lambda x: x["policy"]["bindings"].append(
                    {"role": "roles/editor", "members": ["allUsers"]}
                ),
            ),
            (
                "conditional node grant",
                lambda x: x["policy"]["bindings"][-1].update(
                    condition={"expression": "false"}
                ),
            ),
            (
                "load balancer",
                lambda x: x["forwardingRules"].append(
                    {"id": "800", "name": "external"}
                ),
            ),
            (
                "too old",
                lambda x: x["clusters"][0].update(createTime="2020-01-01T00:00:00Z"),
            ),
            (
                "post deadline",
                lambda x: x["networks"][-1].update(
                    creationTimestamp="2999-01-01T00:00:00Z"
                ),
            ),
        ]:
            candidate = deepcopy(self.live)
            edit(candidate)
            self.inventory.return_value = candidate
            with self.subTest(desc=desc), self.assertRaises(Problem):
                self.inspect()

    def test_all_resources_require_matching_state(self):
        for row in self.tf["resources"]:
            altered = deepcopy(self.tf)
            altered["resources"].remove(row)
            with self.subTest(resource=row["type"]), self.assertRaises(Problem):
                core.inspect(self.ctx, self.before, altered, CLUSTER)
        self.tf["resources"].append(deepcopy(self.tf["resources"][0]))
        with self.assertRaises(Problem):
            self.inspect()

    def test_fail_closed_without_cluster_id(self):
        with self.assertRaises(Problem):
            core.inspect(self.ctx, self.before, self.tf, None)

    def test_ksa_permissions_protected(self):
        self.policies[core._email(self.ctx, "pf-child-installer")]["bindings"][0][
            "members"
        ].append("allUsers")
        with self.assertRaises(Problem):
            self.inspect()

    def test_user_keys_protected(self):
        self.gcloud.side_effect = None
        self.gcloud.return_value = [{"key": "KEY"}]
        with self.assertRaises(Problem):
            self.inspect()

    def test_gke_dependent_drain(self):
        self.live["clusters"].clear()
        after = deepcopy(self.live)
        for kind in ("instances", "groups", "templates", "disks", "firewalls"):
            after[kind] = self.original[kind]
        after["subnets"].pop()
        self.inventory.side_effect = [self.live, after]
        with patch.object(core.time, "sleep") as pause:
            found = self.inspect()
        pause.assert_called_once()
        self.assertNotIn("clusters", found)
        self.assertEqual(core.actions(self.ctx, found)[0], "nat")

    def test_stuck_dependencies_stop_cleanup(self):
        self.live["clusters"].clear()
        with (
            patch.object(core.time, "monotonic", side_effect=[0, 301]),
            self.assertRaises(Problem),
        ):
            self.inspect()

    def test_late_cleanup_allowed(self):
        self.ctx["config"]["budget"]["stopAtUTC"] = (
            datetime.now(UTC) - timedelta(minutes=1)
        ).isoformat()
        self.assertEqual(len(self.inspect()), 15)

    def test_full_retirement_then_unchanged_replay(self):
        def account(value):
            return next(
                sa
                for sa in self.live["serviceAccounts"]
                if value in (sa["email"], sa["uniqueId"])
            )

        writes = []

        def read_account(method, url, **kwargs):
            self.assertEqual(method, "GET")
            try:
                row = account(url.rsplit("/", 1)[-1])
            except StopIteration:
                return Mock(status_code=404)
            return Mock(status_code=200, json=Mock(return_value=row))

        def delete_account(method, url, **kwargs):
            self.assertEqual(method, "DELETE")
            uid = url.rsplit("/", 1)[-1]
            self.assertTrue(uid.isdecimal())
            sa = account(uid)
            self.assertFalse(self.policies[sa["email"]])
            writes.append((method, url))
            self.live["serviceAccounts"].remove(sa)
            return Mock(status_code=200)

        def provider(ctx, *cmd, write=False):
            kind, op = cmd[:2]
            if not write:
                if "describe" not in cmd:
                    return self.gcp(ctx, *cmd)
                if kind == "iam":
                    return account(cmd[3])
                if kind == "artifacts":
                    return next(
                        r
                        for r in self.live["repositories"]
                        if r["name"].endswith("/" + cmd[3])
                    )
                resource = "subnets" if cmd[2] == "subnets" else op
                return next(r for r in self.live[resource] if r["name"] == NAME)
            self.assertNotIn("pf-deployer", " ".join(cmd))
            self.assertNotIn("customer", " ".join(cmd))
            writes.append(cmd)
            if kind == "container":
                for category in (
                    "clusters",
                    "instances",
                    "disks",
                    "templates",
                    "firewalls",
                    "groups",
                    "addresses",
                ):
                    self.live[category] = deepcopy(self.original[category])
                self.live["subnets"].pop()
            elif kind == "compute":
                if cmd[2] == "nats":
                    self.live["routers"][0]["nats"] = []
                else:
                    resource = "subnets" if cmd[2] == "subnets" else op
                    self.live[resource].pop()
                    if resource == "networks":
                        self.live["routes"] = []
            elif kind == "artifacts":
                self.live["repositories"] = [
                    r
                    for r in self.live["repositories"]
                    if not r["name"].endswith("/" + cmd[3])
                ]
            elif kind == "projects":
                self.live["policy"]["bindings"] = [
                    r
                    for r in self.live["policy"]["bindings"]
                    if "--role=" + r["role"] not in cmd
                ]
            elif kind == "iam":
                self.assertTrue(cmd[3].isdigit())
                sa = account(cmd[3])
                self.assertEqual(cmd[2], "remove-iam-policy-binding")
                self.policies[sa["email"]] = {}
            else:
                self.fail("Unexpected service")

        self.gcloud.side_effect = provider
        remaining = self.inspect()
        self.ctx["reader"] = cloud.Reader(Mock(request=Mock(side_effect=read_account)))
        with (
            patch.object(core, "_profile"),
            patch("google.auth.transport.requests.AuthorizedSession") as client,
        ):
            client.return_value.request.side_effect = delete_account
            for key in core.actions(self.ctx, remaining):
                core.delete(self.ctx, key, remaining)
                remaining.pop(key)
                self.assertEqual(remaining, self.inspect())
        self.assertEqual(len(writes), 15)
        self.assertFalse(self.inspect())
        self.assertTrue(core.verify(self.ctx, self.before)["matched"])
        self.assertEqual(self.original, self.live)

    def test_one_verified_command_only(self):
        found = self.inspect()
        with (
            patch.object(core, "_profile"),
            patch.object(core, "_gcloud", return_value={"id": CLUSTER}) as cloud,
        ):
            core.delete(self.ctx, "clusters", found)
            writes = [c for c in cloud.call_args_list if c.kwargs.get("write")]
            self.assertEqual(len(writes), 1)
            self.assertEqual(
                writes[0].args[1:],
                ("container", "clusters", "delete", NAME, "--zone=" + ZONE),
            )
            with self.assertRaises(Problem):
                core.delete(self.ctx, "networks", found)
            with self.assertRaises(Problem):
                core.delete(self.ctx, "unknown", {"unknown": "id"})

    def test_replacement_at_last_read_aborts(self):
        found = self.inspect()
        with (
            patch.object(core, "_profile"),
            patch.object(core, "_gcloud", return_value={"id": "changed"}) as cloud,
            self.assertRaises(Problem),
        ):
            core.delete(self.ctx, "clusters", found)
        self.assertFalse(any(call.kwargs.get("write") for call in cloud.call_args_list))


class AccountDeletion(unittest.TestCase):
    """The provider may commit a request even when its reply is lost."""

    def setUp(self):
        self.ctx, *_ = fixtures()
        self.uid = "1" + "0" * 20
        self.email = core._email(self.ctx, core.NODE)
        self.row = {"email": self.email, "uniqueId": self.uid, "projectId": PROJECT}
        self.present = self.response(200, self.row)
        self.missing = self.response(404)
        self.url = cloud.IAM + ROOT + "/serviceAccounts/"
        self.lookup = Mock()
        self.ctx["reader"] = cloud.Reader(Mock(request=self.lookup))
        self.session_patch = patch("google.auth.transport.requests.AuthorizedSession")
        self.client = self.session_patch.start()
        self.addCleanup(self.session_patch.stop)
        self.send = self.client.return_value.request
        self.send.return_value = self.response(200)
        self.sleep = self.enterContext(patch.object(core.time, "sleep"))
        self.profile = self.enterContext(patch.object(core, "_profile"))
        self.cli = self.enterContext(patch.object(core, "_gcloud"))
        self.cli.side_effect = [[], {}, []]  # keys, policy, project account list

    @staticmethod
    def response(status, data=None):
        return Mock(status_code=status, json=Mock(return_value=data), text="PRIVATE")

    def delete(self, *observations):
        self.lookup.side_effect = [self.present, self.present, *observations]
        return core.delete(self.ctx, core.NODE, {core.NODE: self.uid})

    def check_one_submission(self):
        self.client.assert_called_once_with(
            self.ctx["reader"].session.credentials, max_refresh_attempts=0
        )
        self.send.assert_called_once_with(
            "DELETE", self.url + self.uid, allow_redirects=False, timeout=30
        )
        for op in self.cli.call_args_list:
            self.assertFalse(op.kwargs.get("write"))
        for read in self.lookup.call_args_list:
            self.assertEqual(read.args[0], "GET")
            self.assertFalse(read.kwargs["allow_redirects"])

    def test_lost_reply_requires_numeric_email_and_project_inventory(self):
        self.send.side_effect = TimeoutError("PRIVATE")
        report = self.delete(self.missing, self.missing)
        self.assertEqual(
            report,
            {
                "submission": "response unavailable",
                "confirmedAbsent": True,
                "readbacks": 1,
            },
        )
        self.assertEqual(
            [op.args[1] for op in self.lookup.call_args_list],
            [self.url + self.uid, self.url + self.email] * 2,
        )
        self.assertEqual(self.cli.call_args_list[-1].args[1:], core._ACCOUNT_LIST)
        self.check_one_submission()

    def test_stale_account_and_transient_provider_error_settle_on_reads_only(self):
        self.cli.side_effect = [[], {}, [self.row], [self.row], []]
        self.send.return_value = self.response(503)
        report = self.delete(
            self.present,
            self.present,
            self.response(429),
            self.missing,
            self.missing,
            self.missing,
            self.missing,
        )
        self.assertEqual(report["readbacks"], 4)
        self.assertEqual(report["submission"], "HTTP 503")
        self.assertEqual(self.sleep.call_args_list, [call(1), call(3), call(6)])
        self.check_one_submission()

    def test_stale_global_inventory_does_not_trigger_policy_lookup_on_deleted_account(
        self,
    ):
        self.delete(self.missing, self.missing)
        self.cli.side_effect = [Problem("PRIVATE"), [self.row], []]
        self.assertEqual(core._account_inventory(self.ctx), [])
        self.cli.side_effect = [[{**self.row, "uniqueId": "999"}], []]
        with self.assertRaisesRegex(Problem, "replaced"):
            core._account_inventory(self.ctx)
        self.cli.side_effect = [[self.row]] * 4
        with self.assertRaisesRegex(Problem, "propagation"):
            core._account_inventory(self.ctx)
        self.check_one_submission()

    def test_precheck_refuses_missing_key_policy_or_changed_identity(self):
        for sequence, reads in [
            ([[{"private": True}], {}], []),
            ([[], {"bindings": [{"private": True}]}], []),
            ([[], {}], [self.missing]),
            ([[], {}], [self.present, self.response(403)]),
            (
                [[], {}],
                [self.present, self.response(200, {**self.row, "uniqueId": "123"})],
            ),
            ([[], {}], [OSError("PRIVATE")]),
        ]:
            self.cli.side_effect = sequence
            self.lookup.side_effect = reads
            with (
                self.subTest(reads=reads),
                self.assertRaises(core.AccountPrecheckFailed) as exc,
            ):
                core.delete(self.ctx, core.NODE, {core.NODE: self.uid})
            self.assertIn("No delete submitted", str(exc.exception))
            self.assertNotIn("PRIVATE", str(exc.exception))
        self.send.assert_not_called()

    def test_invalid_uid_never_sent(self):
        for bad in [self.email, "123/other", "２２", "0", None]:
            with self.subTest(bad=bad), self.assertRaises(core.AccountPrecheckFailed):
                core.delete(self.ctx, core.NODE, {core.NODE: bad})
        self.lookup.assert_not_called()
        self.send.assert_not_called()

    def test_definitive_refusal_requires_both_lookups_and_list(self):
        for code in (400, 401, 403):
            with self.subTest(code=code):
                self.client.reset_mock()
                self.send.return_value = self.response(code)
                self.cli.side_effect = [[], {}, [self.row]]
                with self.assertRaisesRegex(core.AccountPrecheckFailed, f"HTTP {code}"):
                    self.delete(self.present, self.present)
                self.check_one_submission()
        self.cli.side_effect = [[], {}, []]
        self.assertTrue(self.delete(self.missing, self.missing)["confirmedAbsent"])

    def test_http_401_cannot_replay_delete_through_the_auth_transport(self):
        # Exercise the real auth client, stop at the requests HTTP adapter and
        # supply anonymous credentials so there is no token, IAM or network I/O.
        from google.auth.credentials import AnonymousCredentials
        from requests import Response

        self.session_patch.stop()
        self.ctx["reader"].session.credentials = AnonymousCredentials()
        self.cli.side_effect = [[], {}, [self.row]]
        denied = Response()
        denied.status_code = 401
        denied._content = b"PRIVATE"
        with (
            patch(
                "requests.adapters.HTTPAdapter.send", autospec=True, return_value=denied
            ) as send,
            self.assertRaisesRegex(core.AccountPrecheckFailed, "HTTP 401"),
        ):
            self.delete(self.present, self.present)
        send.assert_called_once()
        adapter, request = send.call_args.args[:2]
        self.assertEqual(adapter.max_retries.total, 0)
        self.assertEqual(request.method, "DELETE")
        self.assertEqual(request.url, self.url + self.uid)

    def test_ambiguous_outcome_stays_pending_and_sanitizes_failures(self):
        for status, observations, listed, detail in [
            (200, [self.present, self.present], [self.row], "still present"),
            (403, [self.missing, self.present], [self.row], "propagation"),
            (401, [self.response(403)], [], "GET returned HTTP 403"),
            (500, [self.missing, self.missing], [self.row], "propagation"),
            (503, [self.missing, self.missing], Problem("PRIVATE"), "list unavailable"),
            (502, [OSError("PRIVATE")], [], "GET response unavailable"),
        ]:
            self.client.reset_mock()
            self.send.return_value = self.response(status)
            self.cli.side_effect = [[], {}] + [listed] * 4
            with self.subTest(status=status), self.assertRaises(Problem) as error:
                self.delete(*(observations * 4))
            self.assertNotIsInstance(error.exception, core.AccountPrecheckFailed)
            message = str(error.exception)
            self.assertIn(f"pending (HTTP {status})", message)
            self.assertIn(detail, message)
            self.assertNotIn("PRIVATE", message)
            self.check_one_submission()

    def test_replacement_at_any_readback_is_terminal(self):
        for changes in (
            {"projectId": "foreign"},
            {"uniqueId": "999"},
            {"email": "foreign"},
        ):
            for source in ("id", "email", "list"):
                self.client.reset_mock()
                row = {**self.row, **changes}
                self.cli.side_effect = [[], {}, [row] if source == "list" else []]
                responses = [
                    self.response(200, row) if source == v else self.missing
                    for v in ("id", "email")
                ]
                with (
                    self.subTest(changes=changes, source=source),
                    self.assertRaisesRegex(Problem, "replaced") as err,
                ):
                    self.delete(*responses)
                self.assertNotIsInstance(err.exception, core.AccountPrecheckFailed)
                self.check_one_submission()
        self.sleep.assert_not_called()

    def test_resume_is_read_only_even_if_original_id_is_still_visible(self):
        self.lookup.side_effect = [self.present] * 8
        self.cli.side_effect = [[self.row]] * 4
        with self.assertRaisesRegex(Problem, "prior request"):
            core.confirm_account_absent(self.ctx, core.NODE, self.uid)
        self.lookup.side_effect = [self.missing] * 4
        self.cli.side_effect = [[self.row], []]
        report = core.confirm_account_absent(self.ctx, core.NODE, self.uid)
        self.assertEqual(
            report,
            {"confirmedAbsent": True, "submission": "prior request", "readbacks": 2},
        )
        self.send.assert_not_called()
        self.client.assert_not_called()


class CLI(unittest.TestCase):
    def test_scope_cli_arguments_and_isolate_kubeconfig(self):
        ctx, *_ = fixtures()
        with (
            patch.dict(
                os.environ,
                {"KUBECONFIG": "/home/ambient", "GH_TOKEN": "never-forward"},
                clear=True,
            ),
            patch.object(subprocess, "run", return_value=Mock(stdout=b"[]")) as run,
        ):
            core._gcloud(ctx, "compute", "instances", "list")
        command = run.call_args.args[0]
        self.assertIn("--account=" + OPERATOR, command)
        self.assertIn("--project=" + PROJECT, command)
        env = run.call_args.kwargs["env"]
        self.assertNotIn("GH_TOKEN", env)
        self.assertNotEqual(env["KUBECONFIG"], "/home/ambient")
        self.assertFalse(Path(env["KUBECONFIG"]).parent.exists())

    def test_credentials_and_endpoint_overrides(self):
        ctx, *_ = fixtures()
        for override in (
            "CLOUDSDK_API_ENDPOINT_OVERRIDES_IAM",
            "CLOUDSDK_AUTH_ACCESS_TOKEN",
        ):
            with (
                patch.dict(os.environ, {override: "bad"}),
                patch.object(subprocess, "run") as run,
                self.assertRaises(Problem),
            ):
                core._gcloud(ctx, "compute", "instances", "list")
            run.assert_not_called()
        with (
            patch.object(
                core,
                "_gcloud",
                return_value={"api_endpoint_overrides": {"compute": "bad"}},
            ),
            self.assertRaises(Problem),
        ):
            core._profile(ctx)

    def test_no_provider_output_leaks(self):
        ctx, *_ = fixtures()
        with (
            patch.object(
                subprocess,
                "run",
                side_effect=subprocess.CalledProcessError(1, ["cmd"], stderr="PRIVATE"),
            ),
            self.assertRaises(Problem) as err,
        ):
            core._gcloud(ctx, "compute", "instances", "list")
        self.assertNotIn("PRIVATE", str(err.exception))

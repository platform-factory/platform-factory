"""Verify read-only normalization and detection of access drift with fake providers."""

import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

from installer import cloud, github, release, retained


def context():
    cfg = release.read(release.HERE / "example.json")
    cfg["github"]["repositories"]["platform-bootstrap"] = "555"
    return {
        "config": cfg,
        "reader": cloud.Reader(Mock()),
        "project": "sample-mgmt",
        "number": "444",
    }


class Policies(unittest.TestCase):
    def setUp(self):
        self.ctx = context()
        self.ctx["reader"].session.request.side_effect = self.respond
        self.bucket = {
            "etag": "bucket",
            "version": 3,
            "bindings": [
                {
                    "role": "roles/storage.objectUser",
                    "members": [
                        "serviceAccount:pf-deployer@sample-mgmt.iam.gserviceaccount.com"
                    ],
                },
                {
                    "role": "roles/storage.objectViewer",
                    "members": ["user:one", "user:two"],
                    "condition": {"title": "temp", "expression": "true"},
                },
            ],
        }
        self.account = {
            "email": "pf-deployer@sample-mgmt.iam.gserviceaccount.com",
            "projectId": "sample-mgmt",
            "uniqueId": "999",
        }
        self.iam = {
            "etag": "sa",
            "bindings": [
                {
                    "role": "roles/iam.workloadIdentityUser",
                    "members": [
                        "principalSet://iam.googleapis.com/projects/444/locations/global/workloadIdentityPools/pf-github/attribute.repository_id/555"
                    ],
                }
            ],
        }

    def respond(self, method, url, **kwargs):
        self.assertFalse(kwargs["allow_redirects"])
        if url == cloud.STORAGE + "sample-mgmt-state/iam":
            self.assertEqual(method, "GET")
            self.assertEqual(kwargs["params"], {"optionsRequestedPolicyVersion": 3})
            data = self.bucket
        elif (
            url
            == cloud.IAM
            + "projects/sample-mgmt/serviceAccounts/"
            + self.account["email"]
        ):
            self.assertEqual(method, "GET")
            data = self.account
        else:
            self.assertEqual(
                url,
                cloud.IAM
                + "projects/sample-mgmt/serviceAccounts/"
                + self.account["uniqueId"]
                + ":getIamPolicy",
            )
            self.assertEqual(method, "POST")
            self.assertEqual(kwargs["params"], {"options.requestedPolicyVersion": 3})
            self.assertNotIn("json", kwargs)
            data = self.iam
        return Mock(status_code=200, json=Mock(return_value=deepcopy(data)))

    def test_order_grouping_and_etags_are_immaterial(self):
        expected = retained.policies(self.ctx)
        self.assertRegex(expected, r"^[a-f0-9]{64}$")
        self.bucket["etag"] = "other"
        self.iam["etag"] = "other"
        row = self.bucket["bindings"].pop()
        self.bucket["bindings"] = [
            {**row, "members": [m]} for m in reversed(row["members"])
        ] + self.bucket["bindings"]
        self.assertEqual(retained.policies(self.ctx), expected)

    def test_change_to_either_resource_is_detected(self):
        before = retained.policies(self.ctx)
        self.bucket["bindings"][1]["condition"]["expression"] = "false"
        self.assertNotEqual(before, retained.policies(self.ctx))
        self.bucket["bindings"][1]["condition"]["expression"] = "true"
        self.iam["bindings"][0]["members"].append("user:new")
        self.assertNotEqual(before, retained.policies(self.ctx))
        self.iam["bindings"][0]["members"].pop()
        self.account["uniqueId"] = "444"
        self.assertNotEqual(before, retained.policies(self.ctx))

    def test_missing_and_downgraded_bindings_are_rejected(self):
        for policy in (
            {"bindings": []},
            {"bindings": self.bucket["bindings"], "version": 1},
            {
                "bindings": [
                    {"role": "roles/storage.objectViewer", "members": ["allUsers"]}
                ]
            },
        ):
            with self.subTest(policy=policy), self.assertRaises(release.Problem):
                self.bucket = policy
                retained.policies(self.ctx)

    def test_provider_error_is_redacted(self):
        self.ctx["reader"].session.request.side_effect = OSError("PRIVATE")
        with self.assertRaises(release.Problem) as caught:
            retained.policies(self.ctx)
        self.assertNotIn("PRIVATE", str(caught.exception))


class GitHub(unittest.TestCase):
    def setUp(self):
        self.ctx = context()
        self.path = "repos/example-adopter/platform-bootstrap/actions/"
        self.data = {
            "permissions": {
                "enabled": True,
                "allowed_actions": "selected",
                "sha_pinning_required": True,
            },
            "permissions/selected-actions": {
                "github_owned_allowed": False,
                "verified_allowed": False,
                "patterns_allowed": [
                    "actions/checkout@" + "a" * 40,
                    "vendor/auth@" + "b" * 40,
                ],
            },
            "permissions/workflow": {
                "default_workflow_permissions": "read",
                "can_approve_pull_request_reviews": False,
            },
            "permissions/access": {"access_level": "none"},
            "workflows?per_page=100&page=1": {
                "total_count": 2,
                "workflows": [
                    {
                        "id": 1,
                        "path": ".github/workflows/management.yml",
                        "state": "disabled_manually",
                        "updated_at": "old",
                    },
                    {
                        "id": 2,
                        "path": ".github/workflows/management-tests.yml",
                        "state": "active",
                    },
                ],
            },
        }
        self.original = deepcopy(self.data)
        reader = patch.object(github, "gh", side_effect=self.read)
        self.gh = reader.start()
        self.addCleanup(reader.stop)

    def read(self, url):
        self.assertTrue(url.startswith(self.path))
        return deepcopy(self.data[url.removeprefix(self.path)])

    def test_order_and_timestamps_are_immaterial(self):
        original = retained.actions(self.ctx)
        self.assertRegex(original, r"^[a-f0-9]{64}$")
        self.data["permissions/selected-actions"]["patterns_allowed"].reverse()
        rows = self.data["workflows?per_page=100&page=1"]["workflows"]
        rows[0]["updated_at"] = "different"
        rows.reverse()
        self.assertEqual(original, retained.actions(self.ctx))

    def test_each_policy_dimension_is_checked(self):
        original = retained.actions(self.ctx)
        for name, field, value in [
            ("permissions", "enabled", False),
            ("permissions", "sha_pinning_required", False),
            ("permissions", "allowed_actions", "all"),
            ("permissions/workflow", "can_approve_pull_request_reviews", True),
            ("permissions/workflow", "default_workflow_permissions", "write"),
            ("permissions/access", "access_level", "organization"),
            ("permissions/selected-actions", "github_owned_allowed", True),
            ("permissions/selected-actions", "verified_allowed", True),
            ("permissions/selected-actions", "patterns_allowed", ["*"]),
        ]:
            with self.subTest(field=field):
                self.data = deepcopy(self.original)
                self.data[name][field] = value
                self.assertNotEqual(original, retained.actions(self.ctx))
        self.data = deepcopy(self.original)
        self.data["workflows?per_page=100&page=1"]["workflows"][0]["state"] = "active"
        self.assertNotEqual(original, retained.actions(self.ctx))

    def test_non_selected_omits_allowlist_endpoint(self):
        self.data["permissions"]["allowed_actions"] = "local_only"
        del self.data["permissions/selected-actions"]
        retained.actions(self.ctx)
        self.assertEqual(self.gh.call_count, 4)

    def test_incomplete_inventory_or_missing_policy_refused(self):
        self.data["workflows?per_page=100&page=1"]["total_count"] = 4
        with self.assertRaises(release.Problem):
            retained.actions(self.ctx)
        self.data = deepcopy(self.original)
        del self.data["permissions/selected-actions"]["patterns_allowed"]
        with self.assertRaises(release.Problem):
            retained.actions(self.ctx)

    def test_paginated_workflows_and_duplicate_entries(self):
        first = self.data["workflows?per_page=100&page=1"]
        first["total_count"] = 101
        first["workflows"] += [
            {"id": n, "path": f".github/workflows/test{n}.yml", "state": "active"}
            for n in range(3, 101)
        ]
        final = {"id": 101, "path": ".github/workflows/test101.yml", "state": "active"}
        self.data["workflows?per_page=100&page=2"] = {
            "total_count": 101,
            "workflows": [final],
        }
        before = retained.actions(self.ctx)
        final["state"] = "disabled_manually"
        self.assertNotEqual(before, retained.actions(self.ctx))
        final["id"] = 2
        with self.assertRaises(release.Problem):
            retained.actions(self.ctx)

    def test_errors_are_sanitized(self):
        self.gh.side_effect = OSError("PRIVATE")
        with self.assertRaises(release.Problem) as caught:
            retained.actions(self.ctx)
        self.assertNotIn("PRIVATE", str(caught.exception))

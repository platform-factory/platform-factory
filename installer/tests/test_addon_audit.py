"""Exercise GKE namespace attribution using synthetic Admin Activity pages only."""

import unittest
from copy import deepcopy
from datetime import UTC, datetime
from unittest.mock import Mock

from installer import addon_audit, cloud
from installer.release import Problem

PROJECT = "example-mgmt"
ZONE = "us-central1-a"
NAME = "gke-managed-cim"
OTHER = "gke-managed-filestorecsi"
CREATED = "2024-02-16T12:05:30Z"


def entry(name=NAME):
    return {
        "timestamp": "2024-02-16T12:05:31.001234567Z",
        "logName": f"projects/{PROJECT}/logs/cloudaudit.googleapis.com%2Factivity",
        "resource": {
            "type": "k8s_cluster",
            "labels": {
                "project_id": PROJECT,
                "cluster_name": "pf-management",
                "location": ZONE,
            },
        },
        "protoPayload": {
            "serviceName": "k8s.io",
            "resourceName": "core/v1/namespaces/" + name,
            "methodName": "io.k8s.core.v1.namespaces.patch",
            "authenticationInfo": {"principalEmail": "system:addon-manager"},
            "response": {
                "metadata": {"uid": "uid-" + name, "creationTimestamp": CREATED},
            },
            "status": {"code": 0},
        },
    }


def page(*items, status=200, **fields):
    response = Mock(status_code=status)
    response.json.return_value = {"entries": list(items), **fields}
    return response


class AddonAudit(unittest.TestCase):
    def setUp(self):
        self.reader = cloud.Reader(Mock())
        self.request = self.reader.session.request
        self.ctx = {
            "project": PROJECT,
            "reader": self.reader,
            "info": {"zone": ZONE},
            "config": {"budget": {"stopAtUTC": "2024-02-16T13:00:00Z"}},
            "start": datetime(2024, 2, 16, 12, tzinfo=UTC),
        }
        self.ns = {NAME: {"uid": "uid-" + NAME, "created": CREATED}}

    def test_no_namespaces_make_no_requests(self):
        self.assertIsNone(addon_audit.verify(self.ctx, {}))
        self.request.assert_not_called()

    def test_scoped_query_and_multiple_pages_including_empty(self):
        self.ns[OTHER] = {"uid": "uid-" + OTHER, "created": CREATED}
        created = entry(OTHER)
        created["protoPayload"]["methodName"] = "io.k8s.core.v1.namespaces.create"
        del created["protoPayload"]["status"]
        empty = page(nextPageToken="second")
        del empty.json.return_value["entries"]
        self.request.side_effect = [
            empty,
            page(entry(), nextPageToken="third"),
            page(created),
        ]
        self.assertIsNone(addon_audit.verify(self.ctx, self.ns))
        self.assertEqual(self.request.call_count, 3)
        for call, token in zip(
            self.request.call_args_list, [None, "second", "third"], strict=True
        ):
            self.assertEqual(
                call.args, ("POST", "https://logging.googleapis.com/v2/entries:list")
            )
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertGreater(call.kwargs["timeout"], 0)
            body = call.kwargs["json"]
            self.assertEqual(body["resourceNames"], ["projects/" + PROJECT])
            self.assertEqual(body.get("pageToken"), token)
            for term in (
                'logName="projects/example-mgmt/logs/cloudaudit.googleapis.com%2Factivity"',
                'resource.type="k8s_cluster"',
                'resource.labels.project_id="example-mgmt"',
                'resource.labels.cluster_name="pf-management"',
                'resource.labels.location="us-central1-a"',
                'timestamp>="2024-02-16T12:00:00+00:00"',
                'timestamp<="2024-02-16T13:00:00+00:00"',
                'protoPayload.resourceName="core/v1/namespaces/gke-managed-cim"',
                'protoPayload.resourceName="core/v1/namespaces/gke-managed-filestorecsi"',
            ):
                self.assertIn(term, body["filter"])

    def test_nonzero_status_is_not_positive_evidence(self):
        failed = entry()
        failed["protoPayload"]["status"] = {"code": 7}
        del failed["protoPayload"]["response"]
        self.request.return_value = page(failed)
        with self.assertRaisesRegex(Problem, "Missing"):
            addon_audit.verify(self.ctx, self.ns)
        ok = entry()
        ok["protoPayload"]["status"] = {}
        self.request.return_value = page(failed, ok)
        self.assertIsNone(addon_audit.verify(self.ctx, self.ns))

    def test_no_late_patch_can_establish_initial_ownership(self):
        late = dict(entry(), timestamp="2024-02-16T12:06:00Z")
        self.request.return_value = page(late)
        with self.assertRaisesRegex(Problem, "Missing"):
            addon_audit.verify(self.ctx, self.ns)
        self.request.return_value = page(entry(), late)
        self.assertIsNone(addon_audit.verify(self.ctx, self.ns))

    def test_every_namespace_needs_its_own_receipt(self):
        self.ns[OTHER] = {"uid": "uid-" + OTHER, "created": CREATED}
        self.request.return_value = page(entry(), entry())
        with self.assertRaisesRegex(Problem, "Missing"):
            addon_audit.verify(self.ctx, self.ns)

    def test_disagreement_on_later_page_stops_verification(self):
        for key, value in (
            ("logName", "projects/other/logs/cloudaudit.googleapis.com%2Factivity"),
            ("resource.type", "gce_instance"),
            ("resource.labels.location", "us-central1-b"),
            ("resource.labels.cluster_name", "unrelated"),
            ("resource.labels.project_id", "other-project"),
            ("timestamp", "2024-02-16T11:59:59Z"),
            ("timestamp", "2024-02-16T13:00:01Z"),
            ("protoPayload.methodName", "io.k8s.core.v1.namespaces.delete"),
            ("protoPayload.serviceName", "other-service"),
            ("protoPayload.resourceName", "core/v1/namespaces/" + OTHER),
            ("protoPayload.authenticationInfo.principalEmail", "private-owner"),
            ("protoPayload.response.metadata.uid", "replacement"),
            (
                "protoPayload.response.metadata.creationTimestamp",
                "2024-02-16T12:05:29Z",
            ),
            ("protoPayload.response", None),
            ("protoPayload.status.code", False),
            ("protoPayload.status.code", "0"),
        ):
            with self.subTest(key=key, value=value):
                changed = entry()
                fields = key.split(".")
                target = changed
                for field in fields[:-1]:
                    target = target[field]
                target[fields[-1]] = value
                self.request.side_effect = [
                    page(entry(), nextPageToken="more"),
                    page(changed),
                ]
                with self.assertRaises(Problem) as err:
                    addon_audit.verify(self.ctx, self.ns)
                self.assertNotIn("private-owner", str(err.exception))

    def test_unsound_local_scope_is_rejected_before_read(self):
        for context, namespaces in (
            (dict(self.ctx, project='other" OR true'), self.ns),
            (dict(self.ctx, info={"zone": 'us-central1-a" OR true'}), self.ns),
            (self.ctx, {'gke-managed-test" OR true': self.ns[NAME]}),
            (self.ctx, {NAME: {"uid": "", "created": CREATED}}),
            (self.ctx, {NAME: {"uid": "abc", "created": "2024-02-16T11:59:59Z"}}),
            (self.ctx, {NAME: {"uid": "abc", "created": "2024-02-16T13:00:01Z"}}),
            (self.ctx, {NAME: self.ns[NAME], OTHER: deepcopy(self.ns[NAME])}),
        ):
            with self.subTest(names=list(namespaces)), self.assertRaises(Problem):
                addon_audit.verify(context, namespaces)
        self.request.assert_not_called()

    def test_incomplete_pages_and_provider_errors_are_sanitized(self):
        broken = page()
        broken.json.side_effect = ValueError("private-body")
        for pages in (
            [page()],
            [page(entry(), nextPageToken="next"), page(nextPageToken="next")],
            [page(entry(), nextPageToken=123)],
            [page(entry(), error={"message": "private-body"})],
            [page(status=429)],
            [page(status=302)],
            [page(status=500)],
            [broken],
            [OSError("private-body")],
        ):
            self.request.side_effect = pages
            with self.assertRaises(Problem) as err:
                addon_audit.verify(self.ctx, self.ns)
            self.assertNotIn("private-body", str(err.exception))
        for code in (401, 403):
            self.request.side_effect = [page(status=code)]
            with self.assertRaisesRegex(Problem, "logging.logEntries.list"):
                addon_audit.verify(self.ctx, self.ns)

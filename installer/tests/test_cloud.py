"""Readiness evidence is scoped to the account, organization and project."""

import json
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import cloud

OWNER = "operator@example.org"
ORG = "organizations/7321"
MGMT = "acme-mgmt"
ARTIFACT = "acme-images"
HOST = "acme-dev-platform"
BILL = "billingAccounts/AAA111-BBB222-CCC333"
FOLDER = "folders/17"
PLAN = {
    "projects": [MGMT, ARTIFACT, HOST, "acme-dev-catalog"],
    "hosts": {"development": HOST},
}


def today(offset=0):
    return str(datetime.now(UTC).date() + timedelta(days=offset))


def inputs():
    return {
        "gcp": {
            "organizationId": "7321",
            "domain": "example.org",
            "account": OWNER,
            "managementProject": MGMT,
            "artifactProject": ARTIFACT,
            "folderId": "17",
            "region": "us-central1",
            "zone": "us-central1-a",
            "stateBucket": MGMT + "-state",
            "billingLinkLimit": 4,
            "billingLimitAsOf": today(),
        },
        "environments": ["development"],
        "registry": {
            "domains": [{"ownerGroup": "catalog-team", "environments": ["development"]}]
        },
        "groups": {"catalog-team": "catalog@example.org"},
    }


def responses(*objects):
    outputs = [
        Mock(status_code=status, json=Mock(return_value=obj)) for status, obj in objects
    ]
    return cloud.Reader(Mock(request=Mock(side_effect=outputs)))


def metric(name, limit, scope="region", service="compute"):
    dimensions = (
        {"region": "us-central1"}
        if scope == "region"
        else {"zone": "us-central1-a"}
        if scope == "zone"
        else {}
    )
    return {
        "metric": f"{service}.googleapis.com/{name}",
        "unit": "GBy" if name.endswith("storage") else "1",
        "consumerQuotaLimits": [
            {
                "unit": "1/{project}" + ("/{" + scope + "}" if scope else ""),
                "quotaBuckets": [
                    {"dimensions": dimensions, "effectiveLimit": str(limit)}
                ],
            }
        ],
    }


def fake_reader():
    """Use the same parser and paginated read paths as live checks."""
    c, b, s = cloud.CRM, cloud.BILLING, cloud.USAGE
    controller = "serviceAccount:pf-management-kcc@acme-mgmt.iam.gserviceaccount.com"
    deployer = "serviceAccount:pf-deployer@acme-mgmt.iam.gserviceaccount.com"
    bucket = cloud.STORAGE + MGMT + "-state"
    project = {
        "name": "projects/7331",
        "projectId": MGMT,
        "parent": ORG,
        "state": "ACTIVE",
    }
    images = dict(project, projectId=ARTIFACT, name="projects/7332")
    host = dict(project, projectId=HOST, name="projects/7333", parent=FOLDER)
    folder = {"name": FOLDER, "state": "ACTIVE", "parent": ORG}
    link = {"projectId": MGMT, "billingEnabled": True, "billingAccountName": BILL}
    access = {"members": [controller], "role": "roles/resourcemanager.projectCreator"}
    u = cloud.IDENTITY
    service = "https://compute.googleapis.com/compute/v1/projects/" + MGMT
    urls = {
        cloud.USER: {"email": OWNER, "verified_email": True},
        c + ORG: {"displayName": "example.org", "name": ORG, "state": "ACTIVE"},
        c + ORG + ":testIamPermissions": {
            "permissions": [
                "resourcemanager.folders.create",
                "resourcemanager.projects.create",
            ]
        },
        c + FOLDER: folder,
        c + FOLDER + ":getIamPolicy": {
            "bindings": [access, dict(access, role="roles/compute.xpnAdmin")]
        },
        c + "projects/" + MGMT: project,
        c + "projects/" + ARTIFACT: images,
        c + "projects/" + HOST: host,
        u + "groups/main/memberships:lookup": {"name": "groups/main/memberships/22"},
        u + "groups/catalog": {"groupKey": {"id": "catalog@example.org"}},
        b + f"projects/{MGMT}/billingInfo": link,
        b + f"projects/{ARTIFACT}/billingInfo": dict(link, projectId=ARTIFACT),
        s + "v1/projects/7332/services/artifactregistry.googleapis.com": {
            "name": "projects/7332/services/artifactregistry.googleapis.com",
            "state": "ENABLED",
        },
        b + BILL: {"name": BILL, "open": True, "parent": ORG},
        b + BILL + "/projects": {
            "projectBillingInfo": [
                link,
                dict(link, projectId=ARTIFACT),
                dict(link, projectId=HOST),
            ]
        },
        b + BILL + ":getIamPolicy": {
            "bindings": [dict(access, role="roles/billing.user")]
        },
        bucket: {
            "name": MGMT + "-state",
            "projectNumber": "7331",
            "versioning": {"enabled": True},
        },
        bucket + "/iam": {
            "bindings": [{"role": "roles/storage.objectAdmin", "members": [deployer]}]
        },
        s + "v1/projects/7331/services": {
            "services": [
                {
                    "name": "projects/7331/services/" + item + ".googleapis.com",
                    "state": "ENABLED",
                }
                for item in sorted(cloud.SERVICES)
            ]
        },
        service: {
            "quotas": [
                {"metric": "CPUS_ALL_REGIONS", "limit": 12, "usage": 5},
                {"metric": "NETWORKS", "limit": 5, "usage": 1},
            ]
        },
        service + "/regions/us-central1": {
            "quotas": [
                {"metric": "CPUS", "limit": 200, "usage": 20},
                {"metric": "IN_USE_ADDRESSES", "limit": 8, "usage": 1},
                {"metric": "SSD_TOTAL_GB", "limit": 250, "usage": 0},
            ]
        },
        "https://container.googleapis.com/v1/projects/"
        + MGMT
        + "/locations/us-central1-a/clusters": {},
    }
    for member in (controller, deployer):
        email = member.split(":")[1]
        key = cloud.IAM + "projects/" + MGMT + "/serviceAccounts/" + email
        urls[key] = {"projectId": MGMT, "email": email}
        urls[key + "/keys"] = {}
    q = (
        cloud.QUOTAS
        + ORG
        + "/locations/global/services/cloudresourcemanager.googleapis.com/quotaInfos"
    )
    urls[q] = {
        "quotaInfos": [
            {
                "metric": cloud.ORG_METRIC,
                "dimensionsInfos": [
                    {"applicableLocations": ["global"], "details": {"value": "4"}}
                ],
            }
        ]
    }
    for pid in ("7331", HOST, "7333"):
        path = s + "v1beta1/projects/" + pid + "/services/"
        urls[path + "compute.googleapis.com/consumerQuotaMetrics"] = {
            "metrics": [
                metric("cpus", 200),
                metric("cpus_all_regions", 12, ""),
                metric("instances", 5),
                metric("regional_in_use_addresses", 8),
                metric("ssd_total_storage", 250),
                *[
                    metric(x, 5, "")
                    for x in ("routers", "firewalls", "networks", "subnetworks")
                ],
            ]
        }
        urls[path + "container.googleapis.com/consumerQuotaMetrics"] = {
            "metrics": [
                metric("clusters_per_zone", 3, "zone", "container"),
                metric("clusters_per_region", 3, "region", "container"),
            ]
        }

    def read(method, url, *, params, json, allow_redirects, timeout):
        if allow_redirects or not timeout:
            raise AssertionError
        if method != "GET" and not (
            method == "POST" and url.endswith((":testIamPermissions", ":getIamPolicy"))
        ):
            raise AssertionError
        if url == c + "projects":
            data = {
                "projects": [project, images] if params["parent"] == ORG else [host]
            }
        elif url == c + "folders":
            data = {"folders": [folder] if params["parent"] == ORG else []}
        elif url == u + "groups:lookup":
            data = {
                "name": "groups/main"
                if "security" in params["groupKey.id"]
                else "groups/catalog"
            }
        else:
            data = urls[url]
        if isinstance(data, Exception):
            raise data
        return Mock(status_code=200, json=Mock(return_value=data))

    return cloud.Reader(Mock(request=Mock(side_effect=read))), urls


class CloudTests(unittest.TestCase):
    def setUp(self):
        self.config = inputs()
        self.api, self.urls = fake_reader()

    def results(self):
        rows = cloud.check(self.config, PLAN, reader=self.api)
        self.assertEqual(len(rows), len({row["id"] for row in rows}))
        self.assertTrue(
            all(set(row) == {"id", "status", "detail", "remedy"} for row in rows)
        )
        self.assertTrue(all(row["remedy"] for row in rows if row["status"] != "pass"))
        text = json.dumps(rows)
        for value in (
            BILL,
            "AAA111",
            OWNER,
            "7331",
            "private-api.example",
            "secret-material",
        ):
            self.assertNotIn(value, text)
        return {row["id"].removeprefix("gcp."): row["status"] for row in rows}

    def test_matching_identity_cost_and_permissions(self):
        statuses = self.results()
        self.assertGreater(len(statuses), 18)
        self.assertEqual(statuses.pop("environment.placement"), "warn")
        self.assertEqual(statuses["environment.development.host"], "pass")
        self.assertEqual(set(statuses.values()), {"pass"}, statuses)

    def test_host_absent_and_outside_delegation(self):
        inventory = {MGMT: (ORG, "ACTIVE", "projects/7331")}
        with patch.object(cloud, "_inventory", return_value=("Fixture", inventory)):
            self.assertEqual(self.results()["environment.development.host"], "unknown")
            inventory[HOST] = (ORG, "ACTIVE", "projects/7333")
            self.assertEqual(self.results()["environment.development.host"], "fail")

    def test_missing_org_stops_before_identity(self):
        self.config["gcp"]["organizationId"] = None
        self.assertEqual(self.results(), {"identity.organization": "fail"})
        self.api.session.request.assert_not_called()

    def test_cli_mismatch_refuses_adc(self):
        with patch.object(
            cloud.subprocess, "check_output", return_value="other@example.org\n"
        ):
            rows = cloud.check(self.config, PLAN)
        self.assertEqual(rows[0]["status"], "fail")

    def test_wrong_adc_stops_before_org(self):
        self.urls[cloud.USER]["email"] = "other@example.org"
        self.assertEqual(self.results(), {"identity.operator": "fail"})
        self.assertEqual(self.api.session.request.call_count, 1)

    def test_wrong_organization_stops_before_inventory(self):
        self.urls[cloud.CRM + ORG]["displayName"] = "other.example"
        self.assertEqual(self.results()["identity.organization"], "fail")
        self.assertEqual(self.api.session.request.call_count, 2)

    def test_wrong_project_parent(self):
        self.urls[cloud.CRM + "projects/" + MGMT]["parent"] = FOLDER
        status = self.results()
        self.assertEqual(status["management.project"], "fail")
        self.assertNotIn("management.bucket", status)

    def test_workload_folder_of_another_organization(self):
        self.urls[cloud.CRM + FOLDER]["parent"] = "organizations/27182"
        status = self.results()
        self.assertEqual(status["environment.folder"], "fail")
        self.assertNotIn("environment.folderAccess", status)

    def test_artifact_project_on_wrong_billing_account(self):
        self.urls[cloud.BILLING + f"projects/{ARTIFACT}/billingInfo"][
            "billingAccountName"
        ] = "billingAccounts/OTHER"
        self.assertEqual(self.results()["environment.artifactBilling"], "fail")

    def test_different_billing_account_owner(self):
        self.urls[cloud.BILLING + BILL]["parent"] = "organizations/7999"
        status = self.results()
        self.assertEqual(status["management.billing"], "fail")
        self.assertNotIn("environment.billingLimit", status)

    def test_link_ceiling_unknown_or_stale(self):
        for stamp in [today(1), today(-31), None, "invalid"]:
            self.config["gcp"]["billingLimitAsOf"] = stamp
            self.assertEqual(self.results()["environment.billingLimit"], "unknown")
        self.config["gcp"].update(billingLimitAsOf=today(), billingLinkLimit=None)
        self.assertEqual(self.results()["environment.billingLimit"], "unknown")

    def test_link_count_includes_unrelated(self):
        linked = self.urls[cloud.BILLING + BILL + "/projects"]["projectBillingInfo"]
        linked.append(dict(linked[0], projectId="other-project"))
        status = self.results()
        self.assertEqual(status["environment.billingLimit"], "fail")
        self.assertEqual(status["environment.projectLimit"], "pass")
        linked.append(linked[0])
        self.assertEqual(self.results()["environment.billingLimit"], "unknown")

    def test_project_limit_not_descendant_metric(self):
        q = next(v for k, v in self.urls.items() if k.startswith(cloud.QUOTAS))
        q["quotaInfos"][0]["metric"] = cloud.ORG_METRIC.replace(
            "/projects", "/descendant_projects"
        )
        self.assertEqual(self.results()["environment.projectLimit"], "unknown")

    def test_denied_read_redacts_exceptions(self):
        self.urls[cloud.BILLING + BILL + ":getIamPolicy"] = cloud.Denied(
            "secret-material"
        )
        self.urls[cloud.CRM + FOLDER] = OSError("https://private-api.example")
        status = self.results()
        self.assertEqual(status["environment.folder"], "unknown")
        self.assertEqual(status["environment.billingAccess"], "unknown")
        self.assertEqual(status["management.compute"], "pass")

    def test_conditional_grants_are_not_direct_evidence(self):
        self.urls[cloud.CRM + FOLDER + ":getIamPolicy"]["bindings"][0]["condition"] = {
            "title": "expires"
        }
        self.assertEqual(self.results()["environment.folderAccess"], "fail")

    def test_no_folder_or_human_grant(self):
        self.config["gcp"]["folderId"] = None
        self.urls[cloud.CRM + ORG + ":testIamPermissions"]["permissions"] = []
        self.config["groups"] = {}
        status = self.results()
        self.assertEqual(status["environment.operator"], "fail")
        self.assertEqual(status["environment.folder"], "fail")
        self.assertEqual(status["environment.groups"], "warn")
        self.assertNotIn("environment.folderAccess", status)

    def test_wrong_directory_group(self):
        self.urls[cloud.IDENTITY + "groups/catalog"]["groupKey"]["id"] = (
            "other@example.org"
        )
        self.assertEqual(self.results()["environment.groups"], "fail")

    def test_bucket_version_and_public_binding(self):
        bucket = cloud.STORAGE + MGMT + "-state"
        self.urls[bucket]["versioning"]["enabled"] = False
        self.assertEqual(self.results()["management.bucket"], "fail")
        self.urls[bucket]["versioning"]["enabled"] = True
        self.urls[bucket + "/iam"]["bindings"][0]["members"].append("allUsers")
        self.assertEqual(self.results()["management.bucket"], "fail")

    def test_user_managed_deployer_key(self):
        target = next(
            k for k in self.urls if "pf-deployer" in k and k.endswith("/keys")
        )
        self.urls[target] = {"keys": [{}]}
        self.assertEqual(self.results()["management.deployer"], "fail")

    def test_all_regions_cap_and_service_disabled(self):
        service = cloud.USAGE + "v1/projects/7331/services"
        self.urls[service] = {}
        sets = self.urls[
            cloud.USAGE
            + "v1beta1/projects/7331/services/compute.googleapis.com/consumerQuotaMetrics"
        ]
        sets["metrics"][1] = metric("cpus_all_regions", 4, "")
        status = self.results()
        self.assertEqual(status["management.compute"], "fail")
        self.assertEqual(status["management.services"], "fail")
        self.assertNotIn("management.available", status)

    def test_missing_or_ambiguous_dimension_is_not_pass(self):
        for what in ("default", "wrong", "duplicate", "negative"):
            m = metric("cpus", 20)
            buckets = m["consumerQuotaLimits"][0]["quotaBuckets"]
            if what == "default":
                buckets[0].pop("dimensions")
            if what == "wrong":
                buckets[0]["dimensions"] = {"region": "us-east1"}
            if what == "duplicate":
                buckets.append(buckets[0])
            if what == "negative":
                buckets[0]["effectiveLimit"] = "-1"
            with self.assertRaises(cloud.Unavailable):
                cloud._limit([m], "compute", "cpus", {"region": "us-central1"})

    def test_free_cpu_capacity_counts_transient_node(self):
        url = "https://compute.googleapis.com/compute/v1/projects/" + MGMT
        self.urls[url]["quotas"][0]["usage"] = 7
        status = self.results()
        self.assertEqual(status["management.compute"], "pass")
        self.assertEqual(status["management.available"], "fail")

    def test_live_cluster_room(self):
        url = next(url for url in self.urls if url.endswith("/clusters"))
        self.urls[url] = {"missingZones": ["us-central1-a"]}
        self.assertEqual(self.results()["management.available"], "unknown")
        self.urls[url] = {"clusters": [{"name": f"cluster-{n}"} for n in range(3)]}
        self.assertEqual(self.results()["management.available"], "fail")

    def test_insufficient_organization_project_capacity(self):
        q = next(v for k, v in self.urls.items() if k.startswith(cloud.QUOTAS))
        q["quotaInfos"][0]["dimensionsInfos"][0]["details"]["value"] = "3"
        status = self.results()
        self.assertEqual(status["environment.projectLimit"], "fail")
        self.assertEqual(status["environment.billingLimit"], "pass")

    def test_pagination_and_denials(self):
        api = responses(
            (200, {"rows": [1], "nextPageToken": "abc"}), (200, {"rows": [2]})
        )
        self.assertEqual(list(api.pages("https://test.invalid", "rows")), [1, 2])
        api = responses(
            (200, {"nextPageToken": "abc"}), (200, {"nextPageToken": "abc"})
        )
        with self.assertRaises(cloud.Unavailable):
            list(api.pages("https://test.invalid", "rows"))
        with self.assertRaises(cloud.Denied):
            responses((403, {})).read("https://test.invalid")
        with self.assertRaises(cloud.Missing):
            responses((404, {})).read("https://test.invalid")
        with self.assertRaises(cloud.Mismatch):
            api.read(cloud.CRM + ORG + ":setIamPolicy", body={})

    def test_rate_limit_retry(self):
        api = responses((429, {}), (200, {"ready": True}))
        with patch.object(cloud.time, "sleep") as delay:
            self.assertTrue(api.read(cloud.USER)["ready"])
        delay.assert_called_once_with(2)


if __name__ == "__main__":
    unittest.main()

"""Exercise disposable cluster retirement with simulated Kubernetes and Helm."""

import json
import os
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import retire_gitops as gitops
from installer.release import Problem

BASE = "https://management.gke.goog"
SECRETS = "/api/v1/namespaces/argocd/secrets"
REPOS = (
    SECRETS
    + "?labelSelector=argocd.argoproj.io%2Fsecret-type%20in%20%28repository%2Crepo-creds%29"
)
PLAN = "/api/v1/namespaces/environments/configmaps/environment-plan"
NAMESPACES = "/api/v1/namespaces"
DEPLOY = "/apis/apps/v1/deployments"
RS = "/apis/apps/v1/replicasets"
RC = "/api/v1/replicationcontrollers"
PODS = "/api/v1/pods"
ROOT = "management-root"
ARGO = "argo-cd"


def storage(name):
    return SECRETS + "/sh.helm.release.v1." + name + ".v1"


def workload(kind, suffix, parent=None):
    meta = {
        "namespace": "argocd",
        "name": "argo-cd-argocd-" + suffix,
        "uid": suffix + "-uid",
        "labels": {"app.kubernetes.io/instance": ARGO},
    }
    if parent:
        meta["ownerReferences"] = [
            {
                "kind": parent["kind"],
                "uid": parent["metadata"]["uid"],
                "name": parent["metadata"]["name"],
                "controller": True,
            }
        ]
    return {"kind": kind, "metadata": meta}


class Retirement(unittest.TestCase):
    def setUp(self):
        self.endpoint = self.enterContext(
            patch.object(gitops.controller, "endpoint", return_value=BASE)
        )
        app = {
            "metadata": {"name": ROOT, "namespace": "argocd"},
            "spec": {
                "project": "default",
                "destination": {"server": "https://kubernetes.default.svc"},
                "source": {
                    "repoURL": "https://github.com/example/platform-management.git",
                    "path": "apps",
                    "targetRevision": "b" * 40,
                },
            },
        }
        self.ctx = {
            "config": {"gcp": {"account": "operator@example.test"}},
            "info": {},
            "project": "management-example",
            "managed_addons": None,
            "reader": SimpleNamespace(session=self),
            "roots": {"management-root.json": deepcopy(app)},
        }
        app["metadata"].update(
            uid="application-id",
            annotations={
                "meta.helm.sh/release-name": ROOT,
                "meta.helm.sh/release-namespace": "argocd",
            },
        )
        self.app = app
        self.releases = []
        self.data = {
            path: {"items": []}
            for path in (
                "/api/v1/persistentvolumes",
                "/api/v1/persistentvolumeclaims",
                "/apis/networking.k8s.io/v1/ingresses",
                "/api/v1/services",
                REPOS,
                gitops.APPSETS,
                *gitops.RESOURCES,
            )
        }
        self.data[PLAN] = None
        self.data[NAMESPACES] = {
            "items": [
                {"metadata": {"name": name}}
                for name in ("kube-system", "argocd", "default")
            ]
        }
        self.data[gitops.ARGO] = {"items": [app]}
        for name, chart in [(ARGO, "argo-cd-10.2.2"), (ROOT, "management-root-0.1.0")]:
            self.releases.append(
                {
                    "name": name,
                    "namespace": "argocd",
                    "chart": chart,
                    "revision": "1",
                    "status": "deployed",
                }
            )
            self.data[storage(name)] = {
                "type": "helm.sh/release.v1",
                "metadata": {
                    "uid": name + "-id",
                    "labels": {"name": name, "owner": "helm", "status": "deployed"},
                },
            }

    def request(self, method, url, **kwargs):
        self.assertEqual(method, "GET")
        self.assertTrue(url.startswith(BASE + "/"))
        obj = self.data[url.removeprefix(BASE)]
        return SimpleNamespace(
            status_code=404 if obj is None else 200, json=lambda: deepcopy(obj)
        )

    def inspect(self, owned=(ARGO, ROOT)):
        with patch.object(
            gitops, "_helm", return_value=json.dumps(self.releases)
        ) as helm:
            result = gitops.inspect(self.ctx, set(owned))
            helm.assert_called_once_with(
                self.ctx, BASE, "list", "--all", "--all-namespaces", "--output", "json"
            )
        return result

    def test_owned_paused_root_precedes_argo_and_binds_uids(self):
        deployment = workload("Deployment", "repo-server")
        replica = workload("ReplicaSet", "repo-server-abc", deployment)
        stateful = workload("StatefulSet", "application-controller")
        job = workload("Job", "redis-secret-init")
        self.data[DEPLOY]["items"].append(deployment)
        self.data[RS]["items"].append(replica)
        self.data["/apis/apps/v1/statefulsets"]["items"].append(stateful)
        self.data["/apis/batch/v1/jobs"]["items"].append(job)
        self.data[PODS]["items"] = [
            workload("Pod", "repo-server-abc-xyz", replica),
            workload("Pod", "application-controller-0", stateful),
            workload("Pod", "redis-secret-init-abc", job),
            {"metadata": {"namespace": "kube-system", "name": "dns"}},
        ]
        result = self.inspect()
        self.assertEqual(list(result), ["helm/management-root", "helm/argo-cd"])
        self.assertEqual(
            result["helm/management-root"],
            {
                "uid": "management-root-id",
                "chart": "management-root-0.1.0",
                "applicationUID": "application-id",
            },
        )
        self.assertEqual(
            result["helm/argo-cd"], {"uid": "argo-cd-id", "chart": "argo-cd-10.2.2"}
        )

    def test_dormant_controllers_and_applicationsets_are_unsafe(self):
        for path in (RS, RC, gitops.APPSETS):
            with (
                self.subTest(path=path),
                patch.dict(
                    self.data,
                    {
                        path: {
                            "items": [
                                {
                                    "metadata": {
                                        "namespace": "default",
                                        "name": "tenant",
                                    },
                                    "spec": {"replicas": 0},
                                }
                            ]
                        },
                    },
                ),
                self.assertRaises(Problem),
            ):
                self.inspect()

    def test_release_label_does_not_prove_ownership(self):
        deployment = workload("Deployment", "repo-server")
        self.data[DEPLOY]["items"].append(deployment)
        replica = workload("ReplicaSet", "repo-server-abc", deployment)
        replica["metadata"]["ownerReferences"][0]["uid"] = "old-deployment"
        for path, row in [
            (RS, replica),
            (RS, workload("ReplicaSet", "repo-server-abc")),
            (RC, workload("ReplicationController", "repo-server")),
            (DEPLOY, workload("Deployment", "tenant")),
            (PODS, workload("Pod", "server-xyz")),
        ]:
            with (
                self.subTest(path=path),
                patch.dict(self.data, {path: {"items": [row]}}),
                self.assertRaises(Problem),
            ):
                self.inspect()

    def test_unknown_revised_or_unowned_release(self):
        with self.assertRaises(Problem):
            self.inspect(owned=(ARGO,))
        for key, value in [
            ("name", "tenant"),
            ("revision", "2"),
            ("status", "failed"),
            ("namespace", "other"),
            ("chart", "argo-cd-0.1.0"),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(self.releases[0], {key: value}),
                self.assertRaises(Problem),
            ):
                self.inspect()
        with (
            patch.dict(self.data[storage(ROOT)]["metadata"]["labels"], owner="tenant"),
            self.assertRaises(Problem),
        ):
            self.inspect()
        with patch.dict(self.data, {storage(ARGO): None}), self.assertRaises(Problem):
            self.inspect()

    def test_active_root_or_changed_owner(self):
        for obj, changes in [
            (self.app, {"operation": {}}),
            (self.app, {"status": {"history": [{"id": 1}]}}),
            (self.app, {"status": {"sync": {"status": "Synced"}}}),
            (self.app["spec"], {"syncPolicy": {"automated": {}}}),
            (self.app["metadata"], {"annotations": {}}),
            (self.app["metadata"], {"finalizers": ["cascade"]}),
        ]:
            with (
                self.subTest(fields=changes),
                patch.dict(obj, changes),
                self.assertRaises(Problem),
            ):
                self.inspect()

    def test_existing_credentials_activation_or_storage(self):
        for path, row in [
            (PLAN, {}),
            (REPOS, {"items": [{}]}),
            ("/api/v1/services", {"items": [{"spec": {"type": "LoadBalancer"}}]}),
            ("/api/v1/persistentvolumeclaims", {"items": [{}]}),
        ]:
            with (
                self.subTest(path=path),
                patch.dict(self.data, {path: row}),
                self.assertRaises(Problem),
            ):
                self.inspect()

    def test_missing_or_partial_api_inventory(self):
        for path in (gitops.ARGO, gitops.APPSETS, RS, RC, REPOS):
            for obj in (None, {}, {"items": [], "metadata": {"continue": "next"}}):
                with (
                    self.subTest(path=path, response=obj),
                    patch.dict(self.data, {path: obj}),
                    self.assertRaises(Problem),
                ):
                    self.inspect()

    def test_absent_crds_allowed_only_after_argo_is_gone(self):
        self.releases.pop()
        self.data[gitops.ARGO] = {"items": []}
        self.assertEqual(list(self.inspect()), ["helm/argo-cd"])
        self.releases.clear()
        self.data[gitops.ARGO] = self.data[gitops.APPSETS] = None
        self.assertEqual(self.inspect(), {})
        self.data[gitops.APPSETS] = {"items": [{}]}
        with self.assertRaises(Problem):
            self.inspect()

    def test_endpoint_drift(self):
        self.endpoint.side_effect = [BASE, "https://different.gke.goog"]
        with self.assertRaises(Problem):
            self.inspect()

    def test_uninstall_scoped_to_release_disables_hooks(self):
        with (
            patch.dict(
                os.environ,
                {
                    "HELM": "helm",
                    "KUBECONFIG": "/untrusted",
                    "HELM_KUBEAPISERVER": "untrusted",
                },
            ),
            patch.object(
                gitops.shutil, "which", return_value="/opt/bin/gke-gcloud-auth-plugin"
            ),
            patch.object(gitops.subprocess, "run") as run,
        ):
            with self.assertRaises(Problem):
                gitops.uninstall(self.ctx, "helm/foreign")
            run.assert_not_called()
            gitops.uninstall(self.ctx, "helm/management-root")
            args = run.call_args.args[0]
            self.assertEqual(
                args[3:],
                [
                    "--kube-context",
                    "management",
                    "uninstall",
                    ROOT,
                    "--namespace",
                    "argocd",
                    "--no-hooks",
                    "--wait",
                    "--timeout",
                    "180s",
                ],
            )
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["KUBECONFIG"], args[2])
            self.assertNotEqual(args[2], "/untrusted")
            self.assertNotIn("HELM_KUBEAPISERVER", env)
            self.assertFalse(Path(args[2]).exists())
            run.side_effect = subprocess.TimeoutExpired("helm", 250)
            with self.assertRaisesRegex(Problem, "Helm did not confirm"):
                gitops.uninstall(self.ctx, "helm/argo-cd")

    def addon_fixture(self):
        self.ctx.pop("managed_addons")
        self.audit = self.enterContext(
            patch.object(gitops.addons.addon_audit, "verify")
        )
        self.ctx.update(run_id="a" * 32, baseline_sha="b" * 64)
        self.ctx["config"]["clusters"] = {"management": "cluster-123"}
        self.ctx["gitops_started"] = False
        self.data[NAMESPACES]["items"].pop(1)
        self.releases.clear()
        self.data[gitops.ARGO]["items"].clear()

        def meta(name, ns, manager="kube-addon-manager"):
            return {
                "name": name,
                "namespace": ns,
                "uid": ns + name,
                "creationTimestamp": "2026-01-01T00:00:01Z",
                "managedFields": [{"manager": manager}],
            }

        for ns in gitops.addons.CONTROLLERS:
            self.data[NAMESPACES]["items"].append(
                {
                    "metadata": dict(
                        meta(ns, ""),
                        labels={
                            "kubernetes.io/metadata.name": ns,
                            "addonmanager.kubernetes.io/mode": "Reconcile",
                        },
                    )
                }
            )
            for kind, name in [
                ("configmaps", "kube-root-ca.crt"),
                ("serviceaccounts", "default"),
            ]:
                self.data[f"/api/v1/namespaces/{ns}/{kind}"] = {
                    "items": [
                        {
                            "metadata": meta(name, ns),
                            "data": {"sensitive": "not-for-the-journal"},
                        }
                    ]
                }
        for ns, kind, name in [
            (gitops.addons.CIM, "StatefulSet", "kube-state-metrics"),
            (gitops.addons.DRIVER, "DaemonSet", "networking-dra-driver"),
        ]:
            template = {
                "containers": [
                    {"name": "controller", "image": "example.invalid/addon:1"}
                ]
            }
            controller = {
                "metadata": meta(name, ns),
                "spec": {"template": {"spec": deepcopy(template)}},
            }
            self.data["/apis/apps/v1/" + kind.lower() + "s"]["items"].append(controller)
            pod = {
                "metadata": meta(
                    name + ("-0" if kind == "StatefulSet" else "-xyz"),
                    ns,
                    "kube-controller-manager",
                ),
                "spec": deepcopy(template),
            }
            pod["metadata"]["ownerReferences"] = [
                {
                    "apiVersion": "apps/v1",
                    "kind": kind,
                    "name": name,
                    "uid": ns + name,
                    "controller": True,
                }
            ]
            self.data[PODS]["items"].append(pod)

    def test_audited_addons_accept_controller_owned_pod_rollover(self):
        self.addon_fixture()
        record = gitops.capture_addons(self.ctx, {})
        self.assertEqual(set(record["namespaces"]), set(gitops.addons.CONTROLLERS))
        self.assertNotIn("not-for-the-journal", json.dumps(record))
        self.assertNotIn("example.invalid", json.dumps(record))
        self.assertEqual(record["cluster"], "cluster-123")
        self.ctx["managed_addons"] = record
        for row in self.data[PODS]["items"]:
            row["metadata"]["uid"] += "-new"
        self.assertEqual(self.inspect(()), {})
        self.assertEqual(self.audit.call_count, 2)
        self.audit.side_effect = Problem("Unverified audit owner")
        with self.assertRaisesRegex(Problem, "audit owner"):
            self.inspect(())

    def test_addon_inventory_refuses_new_objects_and_owner_drift(self):
        self.addon_fixture()
        self.ctx["managed_addons"] = gitops.capture_addons(self.ctx, {})
        orig = deepcopy(self.data)
        controllers = "/apis/apps/v1/statefulsets"
        scoped = "/api/v1/namespaces/" + gitops.addons.CIM
        for change in (
            lambda: self.data[scoped + "/configmaps"]["items"][0]["data"].update(
                value="changed"
            ),
            lambda: self.data[PODS]["items"][0]["spec"]["containers"][0].update(
                command=["different"]
            ),
            lambda: self.data["/api/v1/services"]["items"].append(
                {
                    "metadata": {"namespace": gitops.addons.CIM, "name": "foreign"},
                    "spec": {"type": "ClusterIP"},
                }
            ),
            lambda: self.data[controllers]["items"][0]["metadata"].update(
                uid="replacement"
            ),
            lambda: self.data[controllers]["items"][0]["spec"].update(replicas=0),
            lambda: self.data[controllers]["items"][0]["metadata"].update(
                managedFields=[]
            ),
            lambda: self.data[PODS]["items"][0]["metadata"]["ownerReferences"][
                0
            ].update(uid="other"),
            lambda: self.data[PODS]["items"][0]["metadata"].update(ownerReferences=[]),
            lambda: self.data[PODS]["items"][1]["spec"]["containers"][0].update(
                image="other"
            ),
            lambda: self.data[PODS]["items"][1]["spec"].update(
                ephemeralContainers=[{}]
            ),
            lambda: self.data[DEPLOY]["items"].append(
                {"metadata": {"namespace": gitops.addons.CIM, "name": "tenant"}}
            ),
            lambda: self.data[scoped + "/serviceaccounts"]["items"][0][
                "metadata"
            ].update(uid="replacement"),
            lambda: self.data[scoped + "/configmaps"]["items"][0]["metadata"].update(
                name="unrelated"
            ),
            lambda: self.data[scoped + "/configmaps"].update(
                metadata={"continue": "next"}
            ),
            lambda: self.data[NAMESPACES]["items"][2]["metadata"].update(labels={}),
            lambda: self.data[NAMESPACES]["items"][2]["metadata"].update(
                uid="replacement"
            ),
            lambda: self.data[NAMESPACES]["items"].append(
                {"metadata": {"name": "gke-managed-fake"}}
            ),
            lambda: self.data[NAMESPACES]["items"].pop(),
        ):
            self.data = deepcopy(orig)
            change()
            with self.subTest(change=change), self.assertRaises(Problem):
                self.inspect(())

    def test_resume_never_adopts_a_different_addon_baseline(self):
        self.addon_fixture()
        original = gitops.capture_addons(self.ctx, {})
        self.ctx["gitops_started"] = True
        with self.assertRaisesRegex(Problem, "before installing"):
            gitops.capture_addons(self.ctx, {})
        with self.assertRaisesRegex(Problem, "Missing original"):
            self.inspect(())
        journal = {"managedAddons": original}
        self.assertEqual(gitops.capture_addons(self.ctx, journal), original)
        for field in ("baseline_sha", "run_id"):
            with (
                patch.dict(self.ctx, {field: "c" * 32}),
                self.assertRaisesRegex(Problem, "inventory changed"),
            ):
                gitops.capture_addons(self.ctx, journal)
        self.ctx["config"]["clusters"]["management"] = "other-cluster"
        with self.assertRaisesRegex(Problem, "inventory changed"):
            gitops.capture_addons(self.ctx, journal)

    def test_aborted_core_can_retire_before_gitops_with_audited_inventory(self):
        self.addon_fixture()
        self.assertEqual(self.inspect(()), {})
        self.assertIn("sha256", self.ctx["managed_addons"])
        self.data[NAMESPACES]["items"][2]["metadata"]["uid"] = "other-uid"
        with self.assertRaisesRegex(Problem, "inventory changed"):
            self.inspect(())

    def test_tenant_arriving_after_inventory_blocks_final_grant(self):
        self.addon_fixture()
        prior = gitops.capture_addons(self.ctx, {})
        self.data[PODS]["items"].append(
            {"metadata": {"namespace": "default", "name": "other"}}
        )
        with self.assertRaisesRegex(Problem, "Unexpected workload"):
            gitops.capture_addons(self.ctx, {"managedAddons": prior})

    def test_missing_receipt_blocks_even_after_addons_disappear(self):
        self.ctx.pop("managed_addons")
        with self.assertRaisesRegex(Problem, "Missing original"):
            self.inspect()

    def test_failed_gitops_may_not_backfill_an_addon_record(self):
        self.addon_fixture()
        self.data[NAMESPACES]["items"].append({"metadata": {"name": "argocd"}})
        with self.assertRaisesRegex(Problem, "Missing original"):
            self.inspect(())


if __name__ == "__main__":
    unittest.main()

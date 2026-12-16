"""No hosted operations. Exercise the pinned enrollment verifier with local signatures."""

import base64
import contextlib
import copy
import io
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from installer import config, doctor, github, main, planning, release, signing

ENDPOINT = "https://sign.example.org/v1/sign"
CONTROL = "b" * 40
PINS = release.read(release.HERE / "manifest.json")["repositories"]
OPENBAO = {
    "provider": "openbao",
    "keyRef": "openbao://approved",
    "endpoint": ENDPOINT,
    "keySHA256": "a" * 64,
}
KMS = {
    **OPENBAO,
    "provider": "gcp-kms",
    "keyRef": "gcpkms://projects/sample-images/locations/us-central1/keyRings/images/cryptoKeys/artifacts/versions/1",
}
NATIVE = {
    "provider": "github-native",
    "endpoint": None,
    "keySHA256": None,
    "keyRef": None,
}


def sample():
    return release.read(release.HERE / "example.json")


class Profile(unittest.TestCase):
    def test_explicit_selection_and_provider_contract(self):
        cfg = sample()
        self.assertEqual(cfg["signing"]["provider"], "gcp-kms")
        del cfg["signing"]
        with self.assertRaisesRegex(release.Problem, "Choose a signing provider"):
            config.validate(cfg)
        sys.path.insert(0, str(release.ROOT / signing.REPO))
        try:
            from trusted_build import bundle
        finally:
            sys.path.pop(0)
        for policy in (OPENBAO, KMS, NATIVE):
            cfg["signing"] = policy
            self.assertEqual(
                config.validate(cfg)["signing"],
                bundle.validate_signing(policy, "sample-images"),
            )
        for policy in (
            {**NATIVE, "endpoint": ENDPOINT},
            {**NATIVE, "keyRef": KMS["keyRef"]},
            {**NATIVE, "keySHA256": "c" * 64},
            {**KMS, "keyRef": "openbao://key"},
            {**KMS, "keyRef": KMS["keyRef"].replace("sample-images", "other-images")},
            {**OPENBAO, "keyRef": KMS["keyRef"]},
            {**KMS, "keyRef": KMS["keyRef"][:-1] + "latest"},
            {**OPENBAO, "keyRef": "openbao://../../test"},
            {**OPENBAO, "provider": "implicit"},
            {**OPENBAO, "keySHA256": "0" * 64},
            {**OPENBAO, "keySHA256": "sha256:" + "a" * 64},
            {**OPENBAO, "token": "secret-value"},
            *(
                {**OPENBAO, "endpoint": url}
                for url in (
                    "http://sign.example.org/v1/sign",
                    "https://user@sample.example/v1/sign",
                    "https://1.2.3.4/v1/sign",
                    "https://sign.local/v1/sign",
                    "https://foo:8443/v1/sign",
                    ENDPOINT + "?a=1",
                    ENDPOINT + "#fragment",
                )
            ),
        ):
            with self.subTest(policy):
                with self.assertRaises(release.Problem) as problem:
                    config.validate({**cfg, "signing": policy})
                self.assertNotIn("secret-value", str(problem.exception))
                with self.assertRaises(ValueError):
                    bundle.validate_signing(policy, "sample-images")

    def test_provider_is_reviewed_and_changes_plan(self):
        plans = []
        for policy in (NATIVE, OPENBAO, KMS, {**OPENBAO, "keySHA256": "3" * 64}):
            cfg = config.validate({**sample(), "signing": policy})
            info, _ = planning.build(cfg, PINS)
            self.assertEqual(info["signing"], policy)
            text = main.explain({**info, "approval": None})
            self.assertIn(policy["provider"], text)
            self.assertIn(
                "Enterprise Cloud" if policy == NATIVE else "Team or higher", text
            )
            plans.append(info["planSHA256"])
        self.assertEqual(len(set(plans)), len(plans))

    def test_signing_is_a_preflight_only_component(self):
        self.assertEqual(
            main.parser().parse_args(["doctor", "--component", "signing"]).component,
            "signing",
        )
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main.parser().parse_args(["install", "--live", "--component", "signing"])


class VerifiedEnrollment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.key = Path(temp.name).resolve() / "registrar"
        cls.signers = cls.key.parent / "approved"
        subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", cls.key], check=True
        )
        cls.signers.write_bytes(
            b"pf-registrar " + cls.key.with_suffix(".pub").read_bytes()
        )
        cls.signers.chmod(0o644)

    def setUp(self):
        self.cfg = sample()
        self.cfg["signing"] = dict(OPENBAO)
        gh = self.cfg["github"]
        gh["ownerId"] = "123"
        gh["repositories"][signing.REPO] = "987"
        gh["repositories"]["platform-domains"] = "986"
        binding = {
            "domain": "catalog",
            "name": "books",
            "ownerGroup": "catalog-team",
            "environments": ["development"],
            "profile": "http",
            "repository": "example-adopter/books",
            "repositoryId": "555",
            "registryRevision": "1" * 40,
            "registrationRevision": "2" * 40,
            "reviewTeam": "catalog-review",
        }
        self.cfg["registry"].update(
            revision=binding["registryRevision"], bindings=[binding]
        )
        config.validate(self.cfg)
        now = datetime.now(UTC)
        self.body = {
            "version": 3,
            "scope": "platform-factory-managed-enrollment-v2",
            "validFrom": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires": (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "workflowRepositoryId": "987",
            "signing": dict(OPENBAO),
            "registrations": [
                {
                    **{
                        k: v
                        for k, v in binding.items()
                        if k
                        not in ("registrationRevision", "environments", "reviewTeam")
                    },
                    "ownerId": "123",
                    "project": "sample-images",
                    "number": "222",
                }
            ],
        }
        self.service = {
            "provider": "openbao",
            "keySHA256": "a" * 64,
            "keyRef": "openbao://approved",
            "ownerId": "123",
            "workflowRepositoryId": "987",
            "workflowSHA": CONTROL,
            "version": 1,
            "ready": True,
        }
        self.main = CONTROL
        self.sign()
        self.enterContext(
            patch.dict(
                os.environ,
                {"PF_REGISTRAR_SIGNERS": str(self.signers), "PF_VERIFY_SIGNER": "1"},
            )
        )
        self.enterContext(patch.object(github, "main_head", return_value=CONTROL))
        self.enterContext(patch.object(github, "gh", side_effect=self.read))
        self.health = self.enterContext(
            patch.object(signing, "health", return_value=self.service)
        )

    def sign(self):
        raw = release.encoded(self.body)
        sig = subprocess.check_output(
            [
                "ssh-keygen",
                "-q",
                "-Y",
                "sign",
                "-n",
                self.body["scope"],
                "-f",
                self.key,
            ],
            input=raw,
        )
        self.files = {
            "registrations.json": raw,
            "registrations.json.sig": sig,
            "registrar.allowed_signers": self.signers.read_bytes(),
        }

    def read(self, path):
        if path.endswith("/branches/main"):
            return {"protected": True, "commit": {"sha": self.main}}
        prefix = "repos/example-adopter/platform-workflows/contents/"
        self.assertTrue(path.startswith(prefix))
        name, suffix = path.removeprefix(prefix).split("?")
        self.assertEqual(suffix, "ref=" + CONTROL)
        data = self.files[name]
        return {
            "type": "file",
            "encoding": "base64",
            "content": base64.encodebytes(data).decode(),
            "path": name,
            "size": len(data),
        }

    def assess(self, fail=None, live=True):
        provider = self.cfg["signing"]["provider"]
        ids = doctor.required("signing", "management", provider)
        gh = [
            doctor.result(k, "fail" if k == fail else "pass", "mock")
            for k in ids
            if k.startswith("github.")
        ]
        with (
            patch.object(github, "check", return_value=gh),
            patch.object(
                doctor.registration,
                "verify",
                return_value=doctor.result("environment.registry", "pass", "mock"),
            ),
            patch.object(doctor.cloud, "check") as cloud,
            patch.object(doctor, "trust") as trust,
        ):
            result = doctor.assess(
                self.cfg,
                {
                    "revisions": PINS,
                    "projects": [],
                    "clusterCount": 1,
                    "cost": {"twoNodesPerCluster": "1"},
                    "planSHA256": "a" * 64,
                },
                live,
                "signing",
            )
            cloud.assert_not_called()
            trust.assert_not_called()
        return result

    def test_team_requires_verified_enrollment_and_opt_in(self):
        self.assertFalse(self.assess(live=False)["ready"])
        for missing in ("PF_REGISTRAR_SIGNERS", "PF_VERIFY_SIGNER"):
            with patch.dict(os.environ, {missing: ""}):
                self.assertFalse(self.assess()["ready"])
        for issue in (
            "github.plan",
            "github.platform-workflows.pin",
            "github.platform-workflows.protection",
            "github.platform-domains.owners",
        ):
            self.assertFalse(self.assess(issue)["ready"])
        self.health.assert_not_called()
        self.assertTrue(self.assess()["ready"])
        self.health.assert_called_once_with(ENDPOINT)

    def test_kms_and_native(self):
        self.cfg["signing"] = dict(KMS)
        self.assertFalse(self.assess()["ready"])
        self.health.assert_not_called()
        self.body["signing"] = dict(KMS)
        self.service.update(provider="gcp-kms", keyRef=KMS["keyRef"])
        self.sign()
        self.assertTrue(self.assess()["ready"])
        self.health.reset_mock()
        self.cfg["signing"] = dict(NATIVE)
        self.assertFalse(self.assess()["ready"])
        self.body["signing"] = dict(NATIVE)
        self.sign()
        self.assertFalse(self.assess("github.attestations")["ready"])
        self.assertTrue(self.assess()["ready"])
        self.health.assert_not_called()

    def test_actual_broker_health_contract(self):
        sys.path.insert(0, str(release.ROOT / signing.REPO))
        try:
            from trusted_build import signer
        finally:
            sys.path.pop(0)
        policy = signer.auth.Policy(CONTROL, "123", "987", self.cfg["signing"], {})
        with (
            patch.dict(
                os.environ,
                {"PF_SIGNING_POLICY": "unused", "PF_SIGNING_LEDGER": "unused"},
            ),
            patch.object(signer.auth, "load", return_value=policy),
            patch.object(signer, "preflight"),
            patch.object(signer, "issue") as issue,
        ):
            service = signer.application()
            statuses = []
            response = b"".join(
                service(
                    {"REQUEST_METHOD": "GET", "PATH_INFO": "/v1/health"},
                    lambda status, headers: statuses.append(status),
                )
            )
            self.assertEqual(statuses, ["200 OK"])
            self.health.return_value = json.loads(response)
            self.assertTrue(self.assess()["ready"])
            issue.assert_not_called()

    def test_mismatched_enrollment_never_contacts_endpoint(self):
        original = copy.deepcopy(self.body)
        for patching in (
            {"expires": "2020-01-01T00:00:00Z"},
            {"registrations": []},
            {"workflowRepositoryId": "989"},
            {"signing": {**OPENBAO, "endpoint": "https://foreign.example/v1/sign"}},
            {
                "registrations": [
                    {**original["registrations"][0], "repositoryId": "556"}
                ]
            },
        ):
            self.body = original | patching
            self.sign()
            self.assertFalse(self.assess()["ready"])
        self.body = original
        self.sign()
        for name, original_bytes in self.files.items():
            self.files[name] = original_bytes[: len(original_bytes) // 2]
            with self.subTest(file=name):
                self.assertFalse(self.assess()["ready"])
            self.files[name] = original_bytes
        self.main = "f" * 40
        self.assertFalse(self.assess()["ready"])
        self.health.assert_not_called()

    def test_exact_service_identity_and_no_secret_echo(self):
        original = dict(self.service)
        for name, value in [
            ("ready", 1),
            ("version", True),
            ("ownerId", "987"),
            ("workflowRepositoryId", "123"),
            ("keyRef", "openbao://other"),
            ("provider", "github-native"),
            ("keySHA256", "b" * 64),
            ("workflowSHA", "0" * 40),
            ("extra", "sensitive"),
        ]:
            self.service[name] = value
            with self.subTest(name), self.assertRaises(github.Mismatch):
                signing.check_health(self.cfg, CONTROL)
            self.service.clear()
            self.service.update(original)
        self.health.side_effect = RuntimeError("sensitive")
        report = self.assess()
        self.assertNotIn("sensitive", json.dumps(report))
        self.assertFalse(report["ready"])


class Endpoint(unittest.TestCase):
    def setUp(self):
        self.lookup = self.enterContext(
            patch.object(socket, "getaddrinfo", return_value=[self.address("1.1.1.1")])
        )
        self.client = self.enterContext(patch.object(socket, "socket"))
        self.conn = self.enterContext(
            patch.object(signing.http.client, "HTTPConnection")
        ).return_value
        self.tls = self.enterContext(
            patch.object(signing.ssl, "create_default_context")
        ).return_value
        self.tls.minimum_version = ssl.TLSVersion.MINIMUM_SUPPORTED
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.headers.get_content_type.return_value = "application/json"
        self.response.read.return_value = b'{"ready":true}'

    @staticmethod
    def address(ip):
        return (
            socket.AF_INET6 if ":" in ip else socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            (ip, 443),
        )

    def test_minimum_tls_is_set_before_handshake_without_lowering_stronger_defaults(
        self,
    ):
        for default, minimum in (
            (ssl.TLSVersion.MINIMUM_SUPPORTED, ssl.TLSVersion.TLSv1_2),
            (ssl.TLSVersion.TLSv1_3, ssl.TLSVersion.TLSv1_3),
        ):
            with self.subTest(default=default):
                self.tls.minimum_version = default
                self.tls.wrap_socket.side_effect = lambda *a, **kw: self.assertEqual(
                    self.tls.minimum_version, minimum
                )
                signing.health(ENDPOINT)

    def test_only_one_uncredentialed_get_to_checked_address(self):
        self.assertEqual(signing.health(ENDPOINT), {"ready": True})
        self.lookup.assert_called_once()
        raw = self.client.return_value.__enter__.return_value
        raw.connect.assert_called_once_with(("1.1.1.1", 443))
        self.tls.wrap_socket.assert_called_once_with(
            raw, server_hostname="sign.example.org"
        )
        self.conn.request.assert_called_once_with(
            "GET",
            "/v1/health",
            headers={"Accept": "application/json", "Cache-Control": "no-cache"},
        )
        self.conn.close.assert_called_once()

    def test_reject_nonpublic_or_mixed_dns_before_connecting(self):
        for ip in (
            "127.0.0.1",
            "10.0.0.1",
            "169.254.169.254",
            "::1",
            "fe80::1",
            "fc00::1",
            "::ffff:127.0.0.1",
            "224.0.0.1",
        ):
            self.lookup.return_value = [self.address("1.1.1.1"), self.address(ip)]
            with self.subTest(ip), self.assertRaises(github.Mismatch):
                signing.health(ENDPOINT)
        self.client.assert_not_called()

    def test_no_redirects_ambiguous_json_or_large_responses(self):
        for status, body in (
            (302, b"{}"),
            (200, b'{"ready":true,"ready":false}'),
            (200, b" " * 4096 + b"{}"),
        ):
            self.response.status = status
            self.response.read.return_value = body
            with self.assertRaises(ValueError):
                signing.health(ENDPOINT)

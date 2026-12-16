"""Check a real ledger and real Git history with synthetic host observations."""

import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from installer import doctor, github, registration, release


class ProtectedRegistration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(release.ROOT / "platform-domains"))
        try:
            from registry.adoption import register
        finally:
            sys.path.pop(0)
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.directory = Path(temp.name)
        example = release.read(release.BASE.parent / "fixtures/alternate.json")
        snapshot = register(
            cls.directory,
            organization=example["organization"],
            owner_id=example["ownerId"],
            entries=example["workloads"],
        )
        cls.pin = snapshot["revision"]
        cls.config = release.read(release.HERE / "example.json")
        cls.config["registry"] = {k: v for k, v in snapshot.items() if k != "gitOwner"}
        cls.config["github"].update(
            owner=example["organization"], ownerId=str(example["ownerId"])
        )

    def setUp(self):
        self.cfg = copy.deepcopy(self.config)
        self.hosts = {
            b["name"]: {
                "name": b["name"],
                "id": int(b["repositoryId"]),
                "owner": {"id": 92000, "login": "river-labs"},
                "private": True,
                "archived": False,
                "fork": False,
                "disabled": False,
                "default_branch": "main",
            }
            for b in self.cfg["registry"]["bindings"]
        }

    def evidence(self, ledger=True):
        def observed(path):
            if path.endswith("/branches/main"):
                return {"commit": {"sha": self.pin}}
            return self.hosts[path.split("/")[-1]]

        env = {
            "PATH": os.environ["PATH"],
            "PF_REGISTRY_CHECKOUT": str(self.directory / "registry"),
        }
        if ledger:
            env["PF_REGISTRY_LEDGER"] = str(self.directory / "bindings.sqlite")
        with (
            patch.dict(os.environ, env, clear=True),
            patch.object(github, "main_head", return_value=self.pin),
            patch.object(github, "gh", side_effect=observed),
        ):
            return registration.verify(self.cfg, {})["status"]

    def test_resolve_approved_bindings(self):
        self.assertEqual(self.evidence(), "pass")
        self.assertEqual(self.evidence(ledger=False), "unknown")

    def test_explicit_empty_has_no_enrollment(self):
        self.cfg["registry"]["bindings"] = []
        self.assertEqual(self.evidence(ledger=False), "pass")
        self.cfg["registry"]["domains"][0]["environments"] = ["production"]
        self.assertEqual(self.evidence(), "fail")

    def test_forged_pin_and_ledger_binding(self):
        self.cfg["registry"]["revision"] = "f" * 40
        self.assertEqual(self.evidence(), "fail")
        self.cfg["registry"]["revision"] = self.pin
        self.cfg["registry"]["bindings"][0]["reviewTeam"] = "other-team"
        self.assertEqual(self.evidence(), "fail")

    def test_replaced_workload(self):
        self.hosts["lookup-api"]["id"] += 50
        self.assertNotEqual(self.evidence(), "pass")

    def test_workload_source_requires_protected_registry(self):
        for component in ("source", "verify"):
            self.assertIn(
                "github.platform-domains.protection",
                doctor.required(component, "development"),
            )
            self.assertNotIn(
                "github.platform-domains.protection",
                doctor.required(component, "management"),
            )

"""Exercise the public download boundary with disposable local Git histories."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from installer import fetch, release


class PublicSources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "workspace"
        self.guide = self.root / "platform-factory"
        self.here = self.guide / "installer"
        self.here.mkdir(parents=True)
        self.base = self.guide / "baseline.json"
        self.enterContext(
            patch.multiple(
                release,
                ROOT=self.root,
                GUIDE=self.guide,
                HERE=self.here,
                BASE=self.base,
            )
        )
        self.pins = {k: "a" * 40 for k in release.COMPANIONS}

    def commit(self, repo):
        def run(*args):
            return fetch.git(self.home, repo, *args)

        run("init", "--quiet", "--template=")
        run("add", ".")
        run(
            "-c",
            "user.name=Tester",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "--quiet",
            "-m",
            "Example",
        )
        return run("rev-parse", "HEAD")

    def manifest(self, previous=None):
        archived = {name: "a" * 40 for name in release.ARCHIVED}
        self.base.write_bytes(
            release.encoded({"repositories": archived | (previous or self.pins)})
        )
        data = release.encoded(
            {
                "repositories": self.pins,
                "productionEnabled": False,
                "published": False,
                "parentSHA256": release.digest(self.base.read_bytes()),
            }
        )
        (self.here / "manifest.json").write_bytes(data)
        (self.here / "SHA256SUMS").write_text(
            release.digest(data) + "  manifest.json\n"
        )
        self.commit(self.guide)

    def test_requires_explicit_download(self):
        with (
            patch.object(fetch, "fetch_public") as start,
            patch("sys.argv", ["fetch.py"]),
            patch("sys.stderr"),
            self.assertRaises(SystemExit) as err,
        ):
            fetch.main()
        self.assertEqual(err.exception.code, 2)
        start.assert_not_called()

    def test_clean_environment_and_exact_url(self):
        inject = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "url.ssh://other/.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/",
            "GIT_ASKPASS": "ignored",
            "GIT_SSH_COMMAND": "ignored",
            "GIT_CONFIG_GLOBAL": "ignored",
            "GIT_TEMPLATE_DIR": "ignored",
            "GH_TOKEN": "ignored",
            "HOME": "ignored",
        }
        with (
            patch.dict(os.environ, inject),
            patch.object(subprocess, "check_output", return_value="") as run,
        ):
            fetch.download(self.home, ".github", self.pins[".github"])
        init, request, checkout = run.call_args_list
        self.assertIn("--template=", init.args[0])
        self.assertEqual(
            request.args[0][-2:],
            ["https://github.com/platform-factory/.github.git", "a" * 40],
        )
        self.assertEqual(checkout.args[0][-2:], ["--detach", "a" * 40])
        for call in run.call_args_list:
            env = call.kwargs["env"]
            self.assertEqual(env["HOME"], str(self.home))
            self.assertEqual(env["GIT_CONFIG_GLOBAL"], os.devnull)
            self.assertEqual(env["GIT_CONFIG_NOSYSTEM"], "1")
            self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "https")
            self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
            self.assertFalse((set(inject) - {"HOME", "GIT_CONFIG_GLOBAL"}) & env.keys())
            self.assertIn("core.hooksPath=" + os.devnull, call.args[0])
            self.assertIn("http.followRedirects=false", call.args[0])
            self.assertIn("credential.helper=", call.args[0])

    def test_rejects_even_consistently_rehashed_foreign_names_and_non_commits(self):
        self.pins["../other"] = self.pins.pop(".github")
        self.manifest()
        with patch.object(fetch, "download") as download:
            with self.assertRaisesRegex(release.Problem, "inventory"):
                fetch.fetch_public()
            self.pins[".github"] = self.pins.pop("../other")
            self.manifest(previous={**self.pins, ".github": "--all"})
            with self.assertRaisesRegex(release.Problem, "SHA"):
                fetch.fetch_public()
            self.pins[".github"] = "main"
            self.manifest()
            with self.assertRaisesRegex(release.Problem, "SHA"):
                fetch.fetch_public()
            download.assert_not_called()

    def test_refuses_dirty_guide_and_existing_siblings_including_symlinks(self):
        self.manifest()
        extra = self.root / "other"
        extra.mkdir()
        with patch.object(fetch, "download") as download:
            with self.assertRaisesRegex(release.Problem, "new directory"):
                fetch.fetch_public()
            extra.rmdir()
            link = self.root / ".github"
            link.symlink_to(self.home / "missing")
            with self.assertRaisesRegex(release.Problem, "new directory"):
                fetch.fetch_public()
            self.assertTrue(link.is_symlink())
            link.unlink()
            (self.guide / "notes").write_text("keep")
            with self.assertRaisesRegex(release.Problem, "clean"):
                fetch.fetch_public()
            self.assertEqual((self.guide / "notes").read_text(), "keep")
            download.assert_not_called()

    def test_refuses_manifest_drift_before_network_access(self):
        self.manifest()
        with patch.object(fetch, "download") as download:
            self.base.write_bytes(self.base.read_bytes() + b" ")
            with self.assertRaisesRegex(release.Problem, "boundary"):
                fetch.fetch_public()
            (self.here / "manifest.json").write_bytes(b"{}")
            with self.assertRaisesRegex(release.Problem, "checksum"):
                fetch.fetch_public()
            download.assert_not_called()

    def test_failure_leaves_no_partial_downloads_or_replacement(self):
        self.manifest()

        def interrupt(stage, name, pin):
            (stage / name).mkdir()
            if name == "platform-domains":
                raise release.Problem("unavailable")

        with patch.object(fetch, "download", side_effect=interrupt):
            with self.assertRaisesRegex(release.Problem, "unavailable"):
                fetch.fetch_public()
        self.assertEqual(list(self.root.iterdir()), [self.guide])

    def test_verifies_staged_ancestry_and_every_checkout(self):
        def seed(name, files):
            repo = self.home / name
            for relative, value in files.items():
                item = repo / relative
                item.parent.mkdir(parents=True, exist_ok=True)
                item.write_bytes(release.encoded(value))
            return self.commit(repo)

        empty = seed("fixture", {"file": {}})
        self.pins = {k: empty for k in release.COMPANIONS}
        self.pins["platform-domains"] = seed(
            "platform-domains",
            {
                "templates/container/file": {},
                "templates/dotnet-webapi/file": {},
                "registry/build-v1.json": {},
            },
        )
        self.pins["platform-workflows"] = seed(
            "platform-workflows",
            {
                "registrations.json": {"version": 1, "registrations": []},
                "recipes/build-v1.json": {},
            },
        )
        self.pins["platform-management"] = seed(
            "platform-management",
            {
                f"apps/files/{env}.json": {
                    "bootstrap": False,
                    "enabled": False,
                    "planOnly": True,
                }
                for env in ("dev", "staging", "prod")
            },
        )

        def stage_local(stage, name, pin):
            shutil.copytree(
                self.home / ("fixture" if pin == empty else name), stage / name
            )

        with patch.object(fetch, "download", side_effect=stage_local):
            self.manifest(previous={**self.pins, ".github": "b" * 40})
            with self.assertRaisesRegex(release.Problem, "merge-base"):
                fetch.fetch_public()
            self.assertEqual(list(self.root.iterdir()), [self.guide])
            self.manifest()
            self.assertEqual(fetch.fetch_public(), self.pins)
            self.assertEqual(release.pins(), self.pins)
            with self.assertRaisesRegex(release.Problem, "new directory"):
                fetch.fetch_public()
            self.assertEqual(release.pins(), self.pins)

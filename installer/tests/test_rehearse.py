"""Adapter tests only. No Docker engine, GitHub account or cluster required."""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from installer import rehearse as r

SHA = "a" * 40
ENV = "development"
REPO = "platform-config"
MGMT = "platform-management"
OWNER = "example-adopter"
GIT = {"owner": OWNER, "ownerId": "5522", "repositories": {MGMT: "710", REPO: "711"}}


def app(repo=REPO):
    return {
        "kind": "Application",
        "metadata": {
            "name": "workload-root" if repo == REPO else "management-root",
            "namespace": "argocd",
        },
        "spec": {
            "source": {
                "repoURL": f"https://github.com/{OWNER}/{repo}.git",
                "targetRevision": SHA,
                "path": "fleet/dev" if repo == REPO else "apps",
            },
            "destination": {
                "server": "https://kubernetes.default.svc",
                "namespace": "argocd",
            },
        },
    }


class Rehearsal(unittest.TestCase):
    def test_mirror_uses_only_public_routes_and_pipes_verifiers_to_tmpfs(self):
        expected = {MGMT: "a" * 43, REPO: "b" * 43}
        digests = [b"$6$" + char * 16 + b"$" + char * 86 for char in (b"C", b"D")]
        key = b"synthetic key"
        lab = Mock()

        def invoke(*args, **kwargs):
            if args[:2] == ("docker", "run"):
                self.assertIn("--tmpfs", args)
                self.assertIn(
                    "/run/mirror:rw,noexec,nosuid,nodev,size=1m,mode=0700", args
                )
                return "cid"
            if args[:2] == ("docker", "inspect"):
                return json.dumps({"test": {"IPAddress": "127.0.0.1"}})
            if "info" in args:
                return "libssl3-trial"
            if args[0] == "tar":
                self.assertEqual(
                    {p.name for p in work.iterdir()}, {"server.crt", "git.conf"}
                )
                Path(args[-2]).touch()
            return ""

        lab.run.side_effect = invoke
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                r.secrets, "token_urlsafe", side_effect=expected.values()
            ) as generate,
            patch.object(
                r.subprocess, "check_output", side_effect=[*digests, key]
            ) as openssl,
            patch.object(r.subprocess, "run") as send,
        ):
            work = Path(tmp) / "web"
            work.mkdir()
            (work / "server.crt").write_text("synthetic public certificate")
            with r.disposable_git(
                lab, work, "test", {MGMT: app(MGMT), REPO: app()}
            ) as server:
                self.assertEqual(server[1], expected)
                conf = (work / "git.conf").read_text()
                self.assertIn('auth.backend = "htpasswd"', conf)
                self.assertIn(
                    'auth.backend.htpasswd.userfile = "/run/mirror/users"', conf
                )
                self.assertIn('ssl.privkey = "/run/mirror/server.key"', conf)
                self.assertNotIn("plain", conf)
                for repo, password in expected.items():
                    self.assertIn("user=" + repo, conf)
                    self.assertNotIn(password, conf)
            lab.run.assert_called_with("docker", "rm", "-f", "cid")
        self.assertEqual(
            [call.args for call in generate.call_args_list], [(32,), (32,)]
        )
        first, second, certificate = openssl.call_args_list
        for call, password in zip((first, second), expected.values()):
            self.assertEqual(call.args[0], ["openssl", "passwd", "-6", "-stdin"])
            self.assertEqual(call.kwargs["input"], password.encode() + b"\n")
            self.assertEqual(call.kwargs["stderr"], r.subprocess.DEVNULL)
        cmd = certificate.args[0]
        self.assertEqual(cmd[cmd.index("-keyout") + 1], "-")
        users, private, archive = send.call_args_list
        self.assertEqual(
            users.kwargs["input"],
            b"".join(
                name.encode() + b":" + digest + b"\n"
                for name, digest in zip(expected, digests)
            ),
        )
        self.assertEqual(private.kwargs["input"], key)
        for call, name in ((users, "users"), (private, "server.key")):
            self.assertTrue(call.kwargs["capture_output"])
            self.assertEqual(call.args[0][-1], f"umask 077 && cat > /run/mirror/{name}")
            self.assertNotIn(call.kwargs["input"].decode(), str(call.args))
        self.assertIn("tar", archive.args[0])

    def test_refuses_unexpected_routes_or_malformed_password_verifiers(self):
        lab = Mock()
        with self.assertRaises(r.Problem):
            with r.disposable_git(lab, None, "test", {MGMT: app(), "unknown": app()}):
                self.fail("Unexpected repository accepted")
        lab.run.assert_not_called()
        with (
            patch.object(
                r.subprocess, "check_output", return_value=b"unexpected sensitive value"
            ),
            patch.object(r, "mirror_file") as send,
            self.assertRaises(r.Problem) as failure,
        ):
            r.mirror_credentials("cid")
        send.assert_not_called()
        self.assertNotIn("sensitive", str(failure.exception))

    def test_supported_engines(self):
        for engine, expected in (
            ("arm64", "arm64"),
            ("aarch64", "arm64"),
            ("amd64", "amd64"),
            ("x86_64", "amd64"),
        ):
            self.assertEqual(r.linux_platform("linux", engine), "linux/" + expected)
        for os_type, engine in (("linux", "s390x"), ("windows", "amd64")):
            with self.assertRaises(r.Problem):
                r.linux_platform(os_type, engine)

    def test_single_platform_save_and_import(self):
        for arch in ("amd64", "arm64"):

            def invoke(*args, platform=arch, **kwargs):
                if args[1] == "info":
                    return "linux" if args[-1] == "{{.OSType}}" else platform
                if args[1:3] == ("image", "inspect"):
                    ref = args[-1]
                    digest = ref.rsplit(":", 1)[0] + "@sha256:" + r.REFS[ref]
                    return json.dumps(
                        {
                            "Architecture": platform,
                            "Os": "linux",
                            "RepoDigests": [digest],
                        }
                    )
                if args[1:3] == ("image", "save"):
                    Path(args[-2]).touch()
                if "list" in args:
                    return "\n".join(r.REFS)
                return ""

            lab = Mock()
            lab.run.side_effect = invoke
            with (
                tempfile.TemporaryDirectory() as tmp,
                patch.object(r.subprocess, "run") as execute,
            ):
                result = r.install(
                    lab, Path(tmp), "test", ["kubectl"], {}, Path("chart"), "helm"
                )
                self.assertEqual(result, f"linux/{arch}")
                self.assertFalse((Path(tmp) / "image.tar").exists())
            saves = [
                x.args
                for x in lab.run.call_args_list
                if x.args[1:3] == ("image", "save")
            ]
            imports = [x.args[0] for x in execute.call_args_list]
            self.assertEqual(len(saves), len(r.REFS))
            self.assertEqual(len(imports), len(r.REFS))
            for cmd in saves + imports:
                self.assertIn("--platform=linux/" + arch, cmd)
                self.assertNotIn("--all-platforms", cmd)

    def test_refuse_wrong_image_origin_and_architecture(self):
        ref = next(iter(r.REFS))
        digest = "sha256:" + r.REFS[ref]
        for origin, arch in (
            ("unrelated/repo", "arm64"),
            (ref.rsplit(":", 1)[0], "amd64"),
        ):
            with self.assertRaises(r.Problem):
                r.expected_image(
                    ref,
                    {
                        "RepoDigests": [origin + "@" + digest],
                        "Os": "linux",
                        "Architecture": arch,
                    },
                    "linux/arm64",
                )

    def test_chart_must_be_pinned(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "modified.tgz"
            p.write_bytes(b"not the reviewed chart")
            with self.assertRaises(r.Problem):
                r.chart_copy(p, Path(temp))

    def test_invalid_pins_never_load_companions(self):
        with (
            patch.object(r.config, "load", return_value={}),
            patch.object(r.release, "pins", side_effect=r.Problem("pin")),
            patch.object(r, "kind") as lab,
            patch.object(r.planning, "build") as build,
        ):
            with self.assertRaises(r.Problem):
                r.rehearse(Path("test"), ENV, False)
            self.assertEqual(lab.mock_calls, [])
            build.assert_not_called()

    def test_planner_bounds_the_fixture(self):
        cfg = {"github": GIT, "environments": [ENV]}
        names = ["widgets", "catalog", "dispatch"]
        plan = {
            "planSHA256": SHA,
            "environments": {ENV: {"domains": dict.fromkeys(names)}},
        }
        files = {"development-root.json": app(), "management-root.json": app(MGMT)}
        with (
            patch.object(r.config, "load", return_value=cfg),
            patch.object(r.release, "pins", return_value={MGMT: SHA, REPO: SHA}),
            patch.object(r.planning, "build", return_value=(plan, files)),
        ):
            owner, apps, domains, digest = r.inputs(Path("trial.json"), ENV)
            self.assertEqual(owner, GIT)
            self.assertEqual(sorted(apps), [REPO, MGMT])
            self.assertEqual(domains, sorted(names))
            self.assertEqual(digest, SHA)
            for bad in ("production", "staging"):
                with self.assertRaises(r.Problem):
                    r.inputs(Path("trial.json"), bad)
            files["management-root.json"]["spec"]["syncPolicy"] = {"automated": {}}
            with self.assertRaises(r.Problem):
                r.inputs(Path("trial.json"), ENV)

    def test_private_mirror_refuses_wrong_numeric_identity_before_fetch(self):
        fake = {"id": 12345}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(r.github, "gh", return_value=fake),
            patch.object(r.subprocess, "check_output") as fetch,
        ):
            with self.assertRaises(r.github.Mismatch):
                r.copies(Path(tmp), {REPO: app()}, GIT, True)
            fetch.assert_not_called()

    def test_uncredentialed_mode_never_attempts_github(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(r.github, "gh") as gh,
            patch.object(r.subprocess, "check_output") as git,
        ):
            git.side_effect = lambda args, **kw: SHA if "rev-parse" in args else ""
            r.copies(Path(tmp), {REPO: app()}, GIT, False)
            gh.assert_not_called()
            fetch = next(call for call in git.call_args_list if "fetch" in call.args[0])
            self.assertIn(str(r.release.ROOT / REPO), fetch.args[0])
            self.assertNotIn("GH_TOKEN", fetch.kwargs["env"])

    def test_fleet_inventory_and_no_sync(self):
        observed = copy.deepcopy(app())
        observed["status"] = {
            "sync": {"revision": SHA, "status": "OutOfSync"},
            "resources": [{"kind": "Namespace", "name": "widgets"}],
        }
        with patch.object(r, "current", return_value=observed):
            read = r.wait_compare(None, [], app(), False, ["widgets"])
            self.assertEqual(read["commit"], SHA)
            with self.assertRaises(r.Problem):
                r.wait_compare(None, [], app(), False, ["other"])
            observed["status"]["operationState"] = {"phase": "Succeeded"}
            with self.assertRaises(r.Problem):
                r.wait_compare(None, [], app(), False, ["widgets"])

    def test_explicit_anonymous_refusal(self):
        observed = app()
        observed["status"] = {
            "conditions": [
                {"type": "ComparisonError", "message": "authentication required"}
            ]
        }
        with patch.object(r, "current", return_value=observed):
            self.assertEqual(
                r.wait_compare(None, [], app(), True, [])["read"], "denied"
            )
            observed["spec"]["source"]["targetRevision"] = "b" * 40
            with self.assertRaises(r.Problem):
                r.wait_compare(None, [], app(), True, [])


if __name__ == "__main__":
    unittest.main()

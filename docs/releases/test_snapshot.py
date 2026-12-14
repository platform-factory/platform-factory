"""Regression checks for the v0.2.0 snapshot. Run after fetching clean sources."""

from copy import deepcopy
from pathlib import Path
import os
import re
import tempfile
import unittest

import snapshot


@unittest.skipUnless(os.environ.get("PF_SNAPSHOT"), "Set PF_SNAPSHOT to a clean checkout directory")
class Preview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["PF_SNAPSHOT"]).resolve()
        cls.data = snapshot.manifest("v0.2.0")
        snapshot.snapshot(cls.data, cls.root, False)

    def test_reject_bad_version(self):
        for version in ("main", "../v0.2.0", "v0.2.0/../v0.2.0"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                snapshot.manifest(version)

    def test_existing_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "keep"
            marker.write_text("untouched")
            with self.assertRaises(FileExistsError):
                snapshot.snapshot(self.data, Path(temp), True)
            self.assertEqual(marker.read_text(), "untouched")

    def test_guides_match_the_manifest(self):
        docs = snapshot.RELEASES.parent
        intro = (docs / "TRY-IT.md").read_text().split("<details>", 1)[0]
        self.assertIn("git checkout --detach " + self.data["repositories"]["platform-domains"], intro)
        install = (docs / "installation.md").read_text()
        self.assertIn("git clone --branch " + self.data["version"] + " ", install)
        delivery = (docs / "design/workload-delivery.md").read_text()
        pattern = r"https://github.com/platform-factory/([\w.-]+)/(?:tree|blob)/([^/#)]+)"
        links = re.findall(pattern, intro + install)
        self.assertTrue(links)
        for name, ref in links:
            with self.subTest(repo=name, ref=ref):
                self.assertEqual(ref, self.data["repositories"][name])
        # Historical rollout links intentionally reference prior commits.
        links = re.findall(pattern, delivery)
        self.assertTrue(links)
        for name, ref in links:
            if name in self.data["repositories"]:
                with self.subTest(repo=name, ref=ref):
                    self.assertRegex(ref, r"^[0-9a-f]{40}$")
                    snapshot.git(self.root / name, "merge-base", "--is-ancestor", ref, "HEAD")

    def test_wrong_commit(self):
        data = deepcopy(self.data)
        data["repositories"]["edge-config"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "Wrong revision"):
            snapshot.snapshot(data, self.root, False)

    def test_wrong_digest_or_candidate_selected(self):
        for env in ("dev", "staging"):
            for digest in ("sha256:" + "f" * 64, self.data["unpromoted_build"]["digest"]):
                data = deepcopy(self.data)
                data["pilot_workload_selections"][env]["image_digest"] = digest
                with self.subTest(env=env, digest=digest), self.assertRaisesRegex(
                    ValueError, f"Unexpected {env} image"
                ):
                    snapshot.check_content(self.root, data)

    def test_candidate_distinct_from_release(self):
        data = deepcopy(self.data)
        data["unpromoted_build"]["digest"] = data["pilot_workload_selections"]["dev"]["image_digest"]
        with self.assertRaisesRegex(ValueError, "Unexpected dev image"):
            snapshot.check_content(self.root, data)

    def test_wrong_signer(self):
        data = deepcopy(self.data)
        data["repositories"]["platform-workflows"] = "a" * 40
        with self.assertRaisesRegex(ValueError, "Publisher pin mismatch"):
            snapshot.check_content(self.root, data)


if __name__ == "__main__":
    unittest.main()

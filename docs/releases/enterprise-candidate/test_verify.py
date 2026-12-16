import json
import unittest
from verify import HERE, verify, unique


class Candidate(unittest.TestCase):
    def test_duplicate_fields(self):
        with self.assertRaises(ValueError):
            json.loads('{"published":true,"published":false}', object_pairs_hook=unique)

    def test_refuse_authority_and_repository_substitution(self):
        data = json.loads((HERE / "manifest.json").read_text())
        for override in (
            {"productionEnabled": True},
            {"production": True},
            {"baseRevisions": data["baseRevisions"] | {"platform-factory": "0" * 40}},
            {"published": True},
            {"repositories": {}},
            {"repositories": data["repositories"] | {"platform-policies": "main"}},
            {"repositories": data["repositories"] | {".github": "0" * 40}},
        ):
            with self.assertRaises(ValueError):
                verify(data | override)


if __name__ == "__main__":
    unittest.main()

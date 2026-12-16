"""Verify the local adoption release and all its exact companion trees."""

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = HERE.parent / "enterprise-candidate/manifest.json"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def distinct(items):
    require(len(dict(items)) == len(items), "Duplicate key")
    return dict(items)


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", ROOT / repo, *args],
        text=True,
        timeout=30,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1"),
    ).strip()


def verify():
    data = (HERE / "manifest.json").read_bytes()
    require(
        hashlib.sha256(data).hexdigest()
        == (HERE / "SHA256SUMS").read_text().split()[0],
        "Manifest checksum mismatch",
    )
    manifest = json.loads(data, object_pairs_hook=distinct)
    require(
        set(manifest)
        == {"scope", "productionEnabled", "published", "parentSHA256", "repositories"}
        and manifest["scope"] == "local-only"
        and manifest["productionEnabled"] is False
        and manifest["published"] is False,
        "Incorrect authority",
    )
    require(
        hashlib.sha256(BASE.read_bytes()).hexdigest() == manifest["parentSHA256"],
        "Enterprise baseline changed",
    )
    base = json.loads(BASE.read_bytes(), object_pairs_hook=distinct)["repositories"]
    pins = manifest["repositories"]
    require(len(base) == 12 and set(base) == set(pins), "Incomplete companion list")
    require(
        not git("platform-factory", "status", "--porcelain", "--untracked-files=all"),
        "Guide changed",
    )
    for repo, revision in pins.items():
        require(
            re.fullmatch("[a-f0-9]{40}", revision)
            and git(repo, "rev-parse", "HEAD") == revision
            and not git(repo, "status", "--porcelain", "--untracked-files=all"),
            repo + " differs",
        )
        git(repo, "merge-base", "--is-ancestor", base[repo], revision)
    for name in ("container", "dotnet-webapi"):
        require(
            git("platform-domains", "rev-parse", "HEAD:templates/" + name)
            == git("template-" + name, "rev-parse", "HEAD^{tree}"),
            "Starter tree drift",
        )
    require(
        git("platform-domains", "show", "HEAD:registry/build-v1.json")
        == git("platform-workflows", "show", "HEAD:recipes/build-v1.json"),
        "Build matrix mismatch",
    )
    require(
        json.loads(git("platform-workflows", "show", "HEAD:registrations.json"))
        == {"version": 1, "registrations": []},
        "Hosted publisher enrollment changed",
    )
    for slug in ("dev", "staging", "prod"):
        request = json.loads(
            git("platform-management", "show", "HEAD:apps/files/" + slug + ".json")
        )
        require(request["bootstrap"] is False, "Unexpected live bootstrap")
        if slug == "prod":
            require(
                request["planOnly"] is True and request["enabled"] is False,
                "Production active",
            )
    return pins


if __name__ == "__main__":
    print(f"Verified {len(verify())} pinned companions and disabled hosted paths.")

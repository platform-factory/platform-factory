"""Integrity and local file boundaries for an unpublished, pinned release."""

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUIDE = HERE.parent
ROOT = GUIDE.parent
BASE = GUIDE / "docs/releases/adoption-candidate/manifest.json"
COMPANIONS = {
    ".github",
    "hello-world",
    "platform-bootstrap",
    "platform-config",
    "platform-domains",
    "platform-management",
    "platform-workflows",
    "template-container",
    "template-dotnet-webapi",
}
# The previous release listed these too. An installation no longer needs them.
ARCHIVED = {"edge-config", "platform-policies", "systems"}


class Problem(ValueError):
    """A user-facing failure with no raw provider output."""


def require(ok, reason):
    if not ok:
        raise Problem(reason)


def distinct(pairs):
    require(
        len(pairs) == len(dict(pairs)),
        "Duplicate JSON field. Supply one value per field.",
    )
    return dict(pairs)


def encoded(value):
    return (
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    try:
        require(
            path.stat().st_size <= 2**21, "Input exceeds the 2 MiB configuration limit."
        )
        return json.loads(
            path.read_bytes(),
            object_pairs_hook=distinct,
            parse_constant=lambda _: require(False, "Invalid number."),
        )
    except (OSError, json.JSONDecodeError, UnicodeError, RecursionError):
        raise Problem(
            f"Cannot read {path.name} as JSON. Check the path and syntax."
        ) from None


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    try:
        return (
            subprocess.check_output(
                ["git", "--no-replace-objects", "-C", ROOT / repo, *args],
                timeout=30,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            .decode()
            .strip()
        )
    except (OSError, subprocess.SubprocessError):
        raise Problem(
            f"{repo} is missing, incomplete or has the wrong ancestry. Restore the pinned checkout."
        ) from None


def outside(path):
    path = path.expanduser()
    require(not path.is_symlink(), "A symlink is not a valid installation path.")
    resolved = path.resolve()
    for name in ["platform-factory", *read(BASE)["repositories"]]:
        require(
            not resolved.is_relative_to((ROOT / name).resolve()),
            "Use an installation path outside the release repositories.",
        )
    return resolved


def inventory():
    """Validate both inventories before using any entry as a path or Git argument."""
    data = (HERE / "manifest.json").read_bytes()
    require(
        digest(data) + "  manifest.json" == (HERE / "SHA256SUMS").read_text().strip(),
        "Release checksum mismatch.",
    )
    manifest = read(HERE / "manifest.json")
    require(
        manifest["parentSHA256"] == digest(BASE.read_bytes())
        and manifest["productionEnabled"] is False
        and manifest["published"] is False,
        "Invalid release boundary.",
    )
    previous = read(BASE)["repositories"]
    repos = manifest["repositories"]
    for entries, names in ((previous, COMPANIONS | ARCHIVED), (repos, COMPANIONS)):
        require(
            isinstance(entries, dict) and set(entries) == names,
            "Unexpected companion inventory.",
        )
        for pin in entries.values():
            require(
                isinstance(pin, str) and re.fullmatch("[a-f0-9]{40}", pin),
                "Expected a full companion commit SHA.",
            )
    return previous, repos


def pins():
    return verify_checkouts(ROOT, git)


def verify_checkouts(root, git):
    previous, repos = inventory()
    for repo in ["platform-factory", *repos]:
        require(
            not git(repo, "status", "--porcelain", "--untracked-files=all"),
            f"Dirty {repo} checkout. Move changes outside the release.",
        )
        if repo in repos:
            pin = repos[repo]
            require(
                git(repo, "rev-parse", "HEAD") == pin,
                f"Restore {repo} to its manifest commit.",
            )
            git(repo, "merge-base", "--is-ancestor", previous[repo], pin)
    for template in ("container", "dotnet-webapi"):
        require(
            git("template-" + template, "rev-parse", "HEAD^{tree}")
            == git("platform-domains", "rev-parse", "HEAD:templates/" + template),
            "Template drift.",
        )
    require(
        git("platform-domains", "show", "HEAD:registry/build-v1.json")
        == git("platform-workflows", "show", "HEAD:recipes/build-v1.json"),
        "Build matrix mismatch.",
    )
    for slug in ("dev", "staging", "prod"):
        row = read(root / f"platform-management/apps/files/{slug}.json")
        require(
            row["bootstrap"] is False
            and (slug != "prod" or row["planOnly"] is True and row["enabled"] is False),
            "Unsafe environment defaults.",
        )
    require(
        read(root / "platform-workflows/registrations.json")
        == {"version": 1, "registrations": []},
        "Unexpected hosted enrollment.",
    )
    return repos

"""Read-only candidate checks against sibling local repositories. No fetch or execution."""

import hashlib
import json
from pathlib import Path
import re
import subprocess

import yaml

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[3]
COMPANIONS = {
    ".github",
    "edge-config",
    "systems",
    "platform-policies",
    "platform-workflows",
    "platform-domains",
    "platform-config",
    "platform-management",
    "platform-bootstrap",
    "hello-world",
    "template-container",
    "template-dotnet-webapi",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", WORKSPACE / repo, *args],
        stderr=subprocess.PIPE,
        text=True,
        timeout=20,
    ).strip()


def verify(candidate):
    check(
        set(candidate)
        == {
            "scope",
            "published",
            "productionEnabled",
            "baseline",
            "repositories",
            "baseRevisions",
        },
        "Unexpected manifest fields",
    )
    base = candidate["baseRevisions"]
    pins = candidate["repositories"]
    check(
        candidate["scope"] == "local-only"
        and candidate["published"] is False
        and candidate["productionEnabled"] is False
        and candidate["baseline"] == "v0.2.0",
        "Unexpected release authority or baseline",
    )
    check(
        set(pins) == COMPANIONS
        and set(base) == COMPANIONS - {"platform-policies"} | {"platform-factory"},
        "Companion list mismatch",
    )
    for ref in [*pins.values(), *base.values()]:
        check(re.fullmatch("[0-9a-f]{40}", ref), "Expected an immutable Git revision")
    guide = "platform-factory"
    baseline = ":docs/releases/v0.2.0/manifest.json"
    try:
        git(guide, "merge-base", "--is-ancestor", base[guide], "HEAD")
        check(
            git(guide, "rev-parse", base[guide] + baseline)
            == git(guide, "rev-parse", "HEAD" + baseline),
            "Historical guide changed",
        )
    except subprocess.CalledProcessError as error:
        raise ValueError("Guide baseline unavailable") from error
    check(not git(guide, "status", "--porcelain"), "Guide differs")
    preview = json.loads(git(guide, "show", base[guide] + baseline))
    check(preview["repositories"].items() <= base.items(), "Published baseline changed")
    for repo, ref in sorted(pins.items()):
        check(
            git(repo, "rev-parse", "HEAD") == ref
            and not git(repo, "status", "--porcelain"),
            repo + " differs",
        )
        if repo in base:
            git(repo, "merge-base", "--is-ancestor", base[repo], ref)
        print(repo, ref)
    for starter in ("container", "dotnet-webapi"):
        check(
            git("platform-domains", "rev-parse", "HEAD:templates/" + starter)
            == git("template-" + starter, "rev-parse", "HEAD^{tree}"),
            "Generated starter drift",
        )
    check(
        git("platform-domains", "show", "HEAD:registry/build-v1.json")
        == git("platform-workflows", "show", "HEAD:recipes/build-v1.json"),
        "Build matrix mismatch",
    )
    for name in ("values.yaml", "values-staging.yaml", "values-production.yaml"):
        target = ":fleet/dev/" + name
        check(
            git("platform-config", "show", "HEAD" + target)
            == git("platform-config", "show", base["platform-config"] + target),
            "Changed pilot selection",
        )
    check(
        yaml.safe_load(
            git("platform-config", "show", "HEAD:fleet/dev/values-production.yaml")
        )["releases"]
        == [],
        "Production enrollment",
    )
    caller = yaml.safe_load(
        git("hello-world", "show", "HEAD:.github/workflows/publish.yml")
    )
    check(
        caller["jobs"]["publish"]["uses"]
        == "platform-factory/platform-workflows/.github/workflows/publish-hello-world.yml@"
        + base["platform-workflows"],
        "Legacy builder cutover without review",
    )
    check(
        not json.loads(git("platform-workflows", "show", "HEAD:registrations.json"))[
            "registrations"
        ],
        "Live publishing registration",
    )
    check(
        yaml.safe_load(git("platform-domains", "show", "HEAD:catalog.yaml"))[
            "templates"
        ]["container"]["repository"]
        is None,
        "Generic hosted onboarding enabled",
    )
    for env in ("dev", "staging"):
        check(
            json.loads(
                git("platform-management", "show", "HEAD:apps/files/" + env + ".json")
            )["bootstrap"]
            is False,
            "Retired installer enabled",
        )
    print(
        "Verified exact companions, two starter trees, build contract, pilot selections and inactive paths."
    )


def unique(entries):
    fields = dict(entries)
    check(len(fields) == len(entries), "Duplicate manifest field")
    return fields


if __name__ == "__main__":
    data = (HERE / "manifest.json").read_bytes()
    check(
        hashlib.sha256(data).hexdigest()
        == (HERE / "SHA256SUMS").read_text().split()[0],
        "Manifest changed",
    )
    verify(json.loads(data, object_pairs_hook=unique))

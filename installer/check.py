"""Offline installer acceptance tests against two independently pinned examples."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from installer import release
from installer.release import require


def command(config, *argv, status=0):
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            release.HERE / "main.py",
            *argv,
            "--json",
            "--config",
            config,
        ],
        capture_output=True,
        check=False,
        text=True,
        timeout=90,
    )
    output = json.loads(result.stdout)
    require(
        result.returncode == status,
        f"{argv[0]} returned {result.returncode}. " + output.get("error", ""),
    )
    return output


def smoke(folder):
    config = folder / "profile.json"
    command(config, "init")
    command(config, "init", status=2)
    planned = command(config, "plan")
    unknown = command(config, "doctor", status=3)
    require(
        not unknown["ready"] and unknown["scope"] == "offline",
        "Unobserved credentials passed",
    )
    for op, action in (
        ("install", "installed"),
        ("install", "unchanged"),
        ("verify", "verified"),
    ):
        result = command(config, op)
        require(
            result["planSHA256"] == planned["planSHA256"] == unknown["planSHA256"]
            and result["operation"] == action
            and not result["hostedChanges"],
            "Non-idempotent or inconsistent installation",
        )
    temporary = command(config, "plan", "--component", "source-check")
    persistent = command(config, "plan", "--component", "source")
    require(
        temporary["approval"] and temporary["approval"] != persistent["approval"],
        "Temporary and persistent credentials shared an approval.",
    )
    command(
        config,
        "install",
        "--live",
        "--component",
        "source-check",
        "--approve",
        persistent["approval"],
        status=2,
    )
    damaged = folder / "installation" / "development-root.json"
    damaged.write_bytes(b"{}")
    for op in ("verify", "install"):
        failure = command(config, op, status=2)
        require(
            "differ" in failure["error"] and damaged.read_bytes() == b"{}",
            "Bundle edited after drift",
        )
    return {
        "repeatInstall": "unchanged",
        "crossSourceApproval": "refused",
        "tamper": "refused",
        "offlineDoctor": "blocked",
        "examplePlanSHA256": planned["planSHA256"],
    }


def main():
    os.environ.update(KUBECONFIG=os.devnull, GIT_TERMINAL_PROMPT="0")
    pins = release.pins()
    sys.path.insert(0, str(release.BASE.parent))
    import run

    require(
        Path(run.__file__).resolve() == release.BASE.parent / "run.py",
        "Wrong adoption runner",
    )
    with tempfile.TemporaryDirectory() as tmp:
        summary = smoke(Path(tmp))
    reports = {}
    for slug in ("booking-messaging", "alternate"):
        fixture = release.read(release.BASE.parent / "fixtures" / (slug + ".json"))
        report, index = run.run(fixture, pins)
        reports[slug] = {"observations": report, "localRegistrations": index}
    require(release.pins() == pins, "Release drift during acceptance tests")
    print(
        json.dumps(
            {
                "scope": "Offline. Synthetic registrations and cloud responses. No hosted enrollment or deployment.",
                "guide": release.git("platform-factory", "rev-parse", "HEAD"),
                "repositories": pins,
                "cli": summary,
                "trials": reports,
            },
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

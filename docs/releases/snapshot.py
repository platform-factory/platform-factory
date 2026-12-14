"""Fetch or verify the public companion sources for a Platform Factory preview."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import yaml

RELEASES = Path(__file__).resolve().parent
REPOS = {
    "platform-bootstrap", "platform-management", "platform-domains", "platform-config",
    "platform-workflows", "edge-config", "hello-world", "template-container", "systems",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(folder, *args):
    return subprocess.check_output(
        ["git", "-C", str(folder), *args], text=True, timeout=180
    ).strip()


def revision(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value), "Invalid commit")
    return value


def manifest(version):
    require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version), "Use a version such as v0.2.0")
    data = json.loads((RELEASES / version / "manifest.json").read_text())
    require(data["version"] == version and data["prerelease"] is True, "Wrong preview")
    require(set(data["repositories"]) == REPOS, "Unexpected companion repository list")
    for sha in data["repositories"].values():
        revision(sha)
    require(set(data["pilot_workload_selections"]) == {"dev", "staging"}, "Unexpected environments")
    return data


def check_content(directory, data):
    def at(name, path, ref="HEAD"):
        return git(directory / name, "show", f"{ref}:{path}")

    domains = directory / "platform-domains"
    require(git(domains, "rev-parse", "HEAD:templates/container") ==
            git(directory / "template-container", "rev-parse", "HEAD^{tree}"), "Starter drift")
    domain_rev = revision(data["orders_domain_revision"])
    domain = "domains/orders/domain.yaml"
    require(at("platform-domains", domain, domain_rev) == at("platform-domains", domain),
            "Orders registration changed")
    candidate = data["unpromoted_build"]
    require(candidate["source"] == data["repositories"]["hello-world"], "Build source mismatch")
    require(re.fullmatch(r"sha256:[0-9a-f]{64}", candidate["digest"]), "Invalid build digest")
    caller = yaml.safe_load(at("hello-world", ".github/workflows/publish.yml"))
    signer = "platform-factory/platform-workflows/.github/workflows/publish-hello-world.yml@"
    require(caller["jobs"]["publish"]["uses"] == signer + data["repositories"]["platform-workflows"],
            "Publisher pin mismatch")
    for env, filename in (("dev", "values.yaml"), ("staging", "values-staging.yaml")):
        request = json.loads(at("platform-management", f"apps/files/{env}.json"))
        require(request["bootstrap"] is False and request["domainRevision"] == domain_rev,
                f"Unexpected bootstrap or domain in {env}")
        config = yaml.safe_load(at("platform-config", "fleet/dev/" + filename))
        if env == "dev":
            controllers = revision(data["pilot_controller_revision"])
            require(config["controllerRevision"] == controllers, "Wrong controller revision")
            git(directory / "platform-config", "cat-file", "-e", controllers + "^{commit}")
        selection, = config["releases"]
        pin = data["pilot_workload_selections"][env]
        overlay = revision(pin["overlay_commit"])
        image, = yaml.safe_load(at("hello-world", f"k8s/{env}/kustomization.yaml", overlay))["images"]
        require(selection["domain"] == "orders" and selection["name"] == "hello-world"
                and selection["approved"] is True and selection["revision"] == overlay
                and re.fullmatch(r"sha256:[0-9a-f]{64}", pin["image_digest"])
                and pin["image_digest"] != candidate["digest"]
                and image["digest"] == pin["image_digest"]
                and selection["image"] == image["newName"] + "@" + image["digest"],
                f"Unexpected {env} image or overlay")
    for key, name in (("bootstrap_commit", "platform-bootstrap"),
                      ("management_request", "platform-management"),
                      ("management_retirement", "platform-management")):
        old = revision(data["earlier_environment_rehearsal"][key])
        git(directory / name, "merge-base", "--is-ancestor", old, "HEAD")


def snapshot(data, directory, checkout):
    if checkout:
        directory.mkdir()
    for name, sha in sorted(data["repositories"].items()):
        url = f"https://github.com/platform-factory/{name}.git"
        root = directory / name
        if checkout:
            git(directory, "clone", "--quiet", "--no-checkout", "--single-branch",
                "--branch", "main", url, name)
            git(root, "checkout", "--quiet", "--detach", sha)
        require(root.is_dir() and not root.is_symlink() and (root / ".git").is_dir(),
                f"Expected a separate clone for {name}")
        require(git(root, "config", "--get", "remote.origin.url") == url, f"Wrong origin for {name}")
        require(git(root, "rev-parse", "HEAD") == sha, f"Wrong revision for {name}")
        require(not git(root, "status", "--porcelain", "--untracked-files=all"),
                f"Local changes in {name}")
        print(name, sha)
    check_content(directory, data)
    print("Verified companion commits, starter, domain, workflow pin and both pilot selections.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("version")
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--checkout", type=Path, help="Create a new directory with detached clones")
    modes.add_argument("--verify", type=Path, help="Inspect an existing snapshot locally")
    args = cli.parse_args()
    try:
        snapshot(manifest(args.version), args.checkout or args.verify, args.checkout is not None)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, yaml.YAMLError) as err:
        sys.exit(f"Snapshot check failed. {err}")


if __name__ == "__main__":
    main()

"""Download the verified public companions beside a fresh guide checkout."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from installer import release
from installer.release import Problem, require


def git(home, folder, *args):
    # Start with an empty HOME (including .netrc) and no inherited Git overrides.
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CEILING_DIRECTORIES": str(home.parent),
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_ALLOW_PROTOCOL": "https",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_OPTIONAL_LOCKS": "0",
    }
    try:
        return subprocess.check_output(
            [
                "git",
                "--no-replace-objects",
                "--no-pager",
                "-c",
                "core.hooksPath=" + os.devnull,
                "-c",
                "core.fsmonitor=false",
                "-c",
                "credential.helper=",
                "-c",
                "http.followRedirects=false",
                "-c",
                "fetch.fsckObjects=true",
                *args,
            ],
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=180,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        raise Problem(
            f"{folder.name} failed Git {args[0]}. Check Git, public access and the reviewed pins."
        ) from None


def download(stage, name, pin):
    folder = stage / name
    folder.mkdir(mode=0o700)
    git(stage, folder, "init", "--quiet", "--template=")
    git(
        stage,
        folder,
        "fetch",
        "--quiet",
        "--no-tags",
        "--no-recurse-submodules",
        f"https://github.com/platform-factory/{name}.git",
        pin,
    )
    git(stage, folder, "checkout", "--quiet", "--detach", pin)


def fetch_public():
    root, guide = release.ROOT, release.GUIDE
    require(
        guide == root / "platform-factory"
        and not guide.is_symlink()
        and (guide / ".git").is_dir()
        and not (guide / ".git").is_symlink()
        and set(root.iterdir()) == {guide},
        "Start in a new directory containing only a platform-factory clone.",
    )
    _, repos = release.inventory()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)

        def staged(name, *args):
            folder = guide if name == "platform-factory" else stage / name
            return git(stage, folder, *args)

        keys = staged("platform-factory", "config", "--list", "--name-only")
        require(
            not any(
                k.startswith(("filter.", "core.worktree", "submodule."))
                for k in keys.splitlines()
            )
            and not staged(
                "platform-factory", "status", "--porcelain", "--untracked-files=all"
            ),
            "Use a clean, standalone guide clone without custom filters or submodules.",
        )
        for name, pin in sorted(repos.items()):
            download(stage, name, pin)

        require(
            release.verify_checkouts(stage, staged) == repos,
            "Release changed during download.",
        )
        require(
            set(root.iterdir()) == {guide, stage},
            "Destination changed during download.",
        )
        for name in repos:
            # Reserve each name exclusively. rename alone could replace an empty directory.
            dest = root / name
            dest.mkdir(mode=0o700)
            for entry in (stage / name).iterdir():
                entry.rename(dest / entry.name)
    return repos


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--fetch-public",
        action="store_true",
        required=True,
        help="Fetch all pinned commits anonymously from github.com/platform-factory.",
    )
    parser.parse_args()
    try:
        for name, pin in sorted(fetch_public().items()):
            print(name, pin)
    except Problem as exc:
        parser.error(str(exc))
    except (KeyError, TypeError, OSError, ValueError):
        parser.error(
            "Check the release files and start again in a fresh parent directory."
        )


if __name__ == "__main__":
    main()

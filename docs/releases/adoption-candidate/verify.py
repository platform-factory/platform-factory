"""Small helpers shared by the offline installation trial."""

import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", ROOT / repo, *args],
        text=True,
        timeout=30,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1"),
    ).strip()

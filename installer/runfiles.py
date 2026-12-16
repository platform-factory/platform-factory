"""Private, atomic operator receipts. No cloud responses or bearer credentials."""

import os
import re
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .release import Problem, digest, encoded, outside, read, require


def save(path: Path, obj):
    """Commit one complete snapshot and sync its containing directory."""
    if path.exists() or path.is_symlink():
        load(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            data = encoded(obj)
            require(len(data) <= 2**21, "Receipt exceeds the maximum safe read size.")
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        Path(tmp).unlink(missing_ok=True)


def load(path: Path):
    try:
        meta = path.lstat()
    except OSError:
        raise Problem("Missing private run receipt. Check --run-dir.") from None
    require(
        stat.S_ISREG(meta.st_mode)
        and meta.st_uid == os.getuid()
        and not meta.st_mode & 0o077
        and meta.st_nlink == 1,
        "Use only owner-private, single-link receipts.",
    )
    return read(path)


@contextmanager
def locked(directory, *, create=False):
    import fcntl

    path = outside(directory)
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(path.is_dir(), "Capture a baseline in --run-dir first.")
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        meta = os.fstat(fd)
        require(
            meta.st_uid == os.getuid() and not meta.st_mode & 0o077,
            "Run directory must be private to the current user (0700).",
        )
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem(
                "Another operator process holds this run directory."
            ) from None
        if create:
            require(
                not any(path.iterdir()), "Choose an empty --run-dir for the baseline."
            )
        yield path
    finally:
        os.close(fd)


def keyed(ctx, obj):
    require(re.fullmatch("[a-f0-9]{32}", ctx["run_id"]), "Invalid run identity.")
    return digest(encoded([ctx["run_id"], ctx["project"], ctx["baseline_sha"], obj]))

"""Linux archive cache for a pinned SourceMod SDK. Extraction stays project-specific."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile


def enabled():
    return (sys.platform == "linux" and not os.getenv("CI")
            and not os.getenv("GITHUB_ACTIONS") and os.getenv("SMX_CACHE_DIR") != "off")


def verified(path, expected):
    if path.is_symlink() or not path.is_file():
        return False
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest() == expected


def resolve(local, expected, fetch, *, private=False):
    """Reuse the locked bytes, including on offline installations with a local archive."""
    import fcntl

    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise ValueError("Invalid SourceMod SHA-256")
    default = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "sourcemod"
    root = Path(os.getenv("SMX_CACHE_DIR") or default).expanduser()
    if not root.is_absolute():
        raise ValueError("Use an absolute SMX_CACHE_DIR")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    blob = root / (expected + ".tar.gz")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not verified(blob, expected):
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                candidate = Path(tmp) / local.name
                if verified(local, expected):
                    shutil.copyfile(local, candidate)
                else:
                    fetch(candidate)
                if not verified(candidate, expected):
                    raise ValueError("SourceMod archive checksum mismatch")
                candidate.replace(blob)
        if not private:
            return blob
        if not verified(local, expected):
            local.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=local.parent) as tmp:
                copy = Path(tmp) / local.name
                shutil.copyfile(blob, copy)
                if not verified(copy, expected):
                    raise ValueError("SourceMod archive checksum mismatch")
                copy.replace(local)
        return local

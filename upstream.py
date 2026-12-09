"""Verify a user-supplied copy of the pinned official TimeXer files."""

import hashlib
from pathlib import Path


COMMIT = "76011909357972bd55a27adba2e1be994d81b327"
OFFICIAL_TREE = f"https://github.com/thuml/TimeXer/tree/{COMMIT}"
FILES = {
    "models/TimeXer.py": "b334d7869544d0a5de7a35501d0342d7bd0be4ebda06ccc045855a42819728c0",
    "layers/Embed.py": "17e7c3577324c41a0da427a199c955b782fde905aabb1f7cbc3c4e15ebd4ae35",
    "layers/SelfAttention_Family.py": "6f6592aed0753e342fc04c01db70528c2eb191eeb067cd5fd4c8d348fddcb794",
    "utils/masking.py": "5976ac3dc84915d0d294c1761573bc18434751f29ec421bcca5a9b280de46bae",
}


def verified_sources(source):
    source = Path(source)
    files = {}
    for relative, expected in FILES.items():
        path = source / relative
        if not path.is_file():
            raise FileNotFoundError(
                f"Missing official TimeXer file {relative}. Supply the exact files from {OFFICIAL_TREE}."
            )
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"TimeXer SHA-256 mismatch for {relative} at commit {COMMIT}.")
        files[relative] = content
    return files


def prepare_upstream(source, destination):
    """Stage verified bytes in an empty private runtime directory for import."""
    files = verified_sources(source)
    root = Path(destination)
    if any(root.iterdir()):
        raise ValueError("The temporary TimeXer import directory must be empty.")
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
    for package in ("models", "layers", "utils"):
        (root / package / "__init__.py").write_bytes(b"")
    return root

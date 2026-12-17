"""Safe file names and path checks under a user's music_dir."""
from __future__ import annotations

import re
from pathlib import Path

FORBIDDEN = re.compile(r'[/\\:*?"<>|\x00-\x1f]')
WHITESPACE = re.compile(r"\s+")
MAX_NAME = 120
# Names Windows reserves for devices. Windows (and Samba clients on it) cannot open a
# file or folder whose name, before the first dot, is one of these, in any case.
WINDOWS_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in "123456789¹²³"}
    | {f"LPT{i}" for i in "123456789¹²³"}
)


class UnsafePath(ValueError):
    """A client-supplied path points outside the user's music_dir."""


def _trim(name: str) -> str:
    # Windows drops trailing dots and spaces, so a name ending in one cannot be opened there.
    return name.strip(" .\t\r\n\v\f")


def sanitize_name(name: str, fallback: str = "Unknown") -> str:
    """Make one safe path component, also safe on NTFS/Windows. Runs of whitespace become "_"."""
    cleaned = _trim(FORBIDDEN.sub("", name))
    cleaned = _trim(cleaned[:MAX_NAME])  # truncation can leave a trailing dot or space
    cleaned = WHITESPACE.sub("_", cleaned)
    if not cleaned:
        return fallback
    if cleaned.split(".", 1)[0].upper() in WINDOWS_RESERVED:
        cleaned = "_" + _trim(cleaned[: MAX_NAME - 1])
    return cleaned


def safe_resolve(root: Path, rel: str) -> Path:
    """Resolve rel under root, following symlinks. Reject root itself and anything outside."""
    root_resolved = root.resolve()
    target = (root_resolved / rel).resolve()
    if target == root_resolved or not target.is_relative_to(root_resolved):
        raise UnsafePath(rel)
    return target


def remove_empty_parents(root: Path, start: Path) -> None:
    """Remove start and its parents while they are empty, stopping at root (root stays)."""
    root_resolved = root.resolve()
    folder = start
    while folder != root_resolved and folder.is_relative_to(root_resolved):
        try:
            folder.rmdir()  # only succeeds when empty
        except OSError:
            break
        folder = folder.parent


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while True:
        candidate = path.with_name(f"{path.stem}_({n}){path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def track_filename(title: str, ext: str, track_no: int | None = None) -> str:
    base = sanitize_name(title)
    if track_no:
        base = f"{track_no:02d}_{base}"
    return f"{base}.{ext}"

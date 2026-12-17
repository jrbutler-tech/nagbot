"""Find a file by name across your cloud folders, so you never type a path.

    find_files("HW1_Practice") -> up to 5 Match objects, newest first

How it searches each cloud folder (iCloud Drive, Google Drive, OneDrive):
  1. Spotlight (`mdfind -onlyin <that cloud's own folder>`). Fast.
  2. If Spotlight is unavailable or finds nothing, walk the folder instead.
     This is slower, so it has a depth limit and a time budget.

What you type is treated as separate words: a file matches when its name
contains every word, in any order, ignoring case. Underscores and hyphens
count as spaces, so "hw1 practice" finds "HW1_Practice.pdf" and "2.2 standard"
finds "Standard 2.2 - Notes.pdf".

Paths are returned exactly as found. Real file and folder names can start or
end with a space ("UChicago Resources /", " Cover Letter.pdf"), so never
strip or split them.
"""

import os
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_RESULTS = 5
MIN_QUERY_LENGTH = 2
WALK_SECONDS = 3.0      # time budget for the folder-walk fallback
WALK_DEPTH = 6
SPOTLIGHT_TIMEOUT = 5


@dataclass
class Match:
    path: str
    name: str
    folder: str       # the parent folder's name, for display
    cloud: str        # which cloud it lives in
    modified: float   # seconds since the epoch

    def to_dict(self) -> dict:
        return asdict(self)


def cloud_roots() -> list[tuple[str, Path]]:
    """(label, folder) for every cloud folder that exists on this Mac."""
    home = Path.home()
    storage = home / "Library" / "CloudStorage"
    roots = [("iCloud Drive",
              home / "Library" / "Mobile Documents" / "com~apple~CloudDocs")]
    # The Google Drive folder name contains your email, so match by pattern.
    roots += [("Google Drive", p)
              for p in sorted(storage.glob("GoogleDrive-*/My Drive"))]
    roots += [("OneDrive", p) for p in sorted(storage.glob("OneDrive*"))]
    return [(label, path) for label, path in roots if path.is_dir()]


def _normalize(text: str) -> str:
    """Lowercase, with underscores and hyphens turned into spaces."""
    return " ".join(text.lower().replace("_", " ").replace("-", " ").split())


def _has_all_words(name: str, words: list[str]) -> bool:
    haystack = _normalize(name)
    return all(word in haystack for word in words)


def _spotlight(root: Path, word: str) -> list[str] | None:
    """Paths Spotlight finds inside `root`, or None if it couldn't run.

    Spotlight is asked for a single word (the longest one typed). The caller
    then keeps only the files that contain every word.
    """
    try:
        out = subprocess.run(
            ["mdfind", "-onlyin", str(root), "-name", word],
            capture_output=True, text=True, timeout=SPOTLIGHT_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return [line for line in out.stdout.splitlines() if line]


def _walk(root: Path, words: list[str], deadline: float) -> list[str]:
    """Fallback: look through the folder tree ourselves."""
    base_depth = str(root).rstrip(os.sep).count(os.sep)
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        if time.monotonic() > deadline:
            break
        depth = dirpath.count(os.sep) - base_depth
        # prune hidden folders, and stop going deeper past the limit
        dirnames[:] = ([] if depth >= WALK_DEPTH
                       else [d for d in dirnames if not d.startswith(".")])
        found += [os.path.join(dirpath, f) for f in filenames
                  if _has_all_words(f, words)]
    return found


def _is_visible(path: str, root: Path) -> bool:
    """False for files inside hidden folders, or outside the root."""
    try:
        parts = Path(path).relative_to(root).parts
    except ValueError:
        return False
    return not any(part.startswith(".") for part in parts)


def find_files(query: str, roots: list[tuple[str, Path]] | None = None,
               limit: int = MAX_RESULTS) -> list[Match]:
    """Files whose name contains `query`, newest first, across all clouds."""
    query = query.strip()
    if len(query) < MIN_QUERY_LENGTH:
        return []
    roots = cloud_roots() if roots is None else roots
    words = _normalize(query).split()
    if not words:
        return []
    longest = max(words, key=len)
    deadline = time.monotonic() + WALK_SECONDS

    matches, seen = [], set()
    for label, root in roots:
        paths = _spotlight(root, longest)
        if not paths:                 # None (couldn't run) or no results
            paths = _walk(root, words, deadline)
        for path in paths:
            name = os.path.basename(path)
            # Spotlight matches loosely, so require the name to really
            # contain every word that was typed.
            if (not _has_all_words(name, words) or name.startswith(".")
                    or path in seen or not _is_visible(path, root)):
                continue
            try:
                if not os.path.isfile(path):
                    continue
                modified = os.stat(path).st_mtime
            except OSError:
                continue
            seen.add(path)
            matches.append(Match(
                path=path, name=name,
                folder=os.path.basename(os.path.dirname(path)),
                cloud=label, modified=modified))

    matches.sort(key=lambda m: m.modified, reverse=True)
    return matches[:limit]

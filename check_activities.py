"""Milestone 1: did my target file change in the last N minutes?"""

import sys
import time
from pathlib import Path

# --- Edit these two lines ---
# Where do you want the bot to check
FILE_PATH = Path("~/Google Drive/My Drive/GoodNotes").expanduser()
# How frequency do you want the bot to nag you?
THRESHOLD_MINUTES = 20
# ----------------------------


def minutes_since_change(path: Path) -> float:
    """Minutes between now and the file's last-modified time."""
    return (time.time() - path.stat().st_mtime) / 60


def main() -> None:
    if not FILE_PATH.exists():
        print(f"File not found: {FILE_PATH}")
        sys.exit(1)

    minutes = minutes_since_change(FILE_PATH)

    if minutes <= THRESHOLD_MINUTES:
        print(f"YES - changed {minutes:.1f} min ago. Stay quiet.")
    else:
        print(
            f"NO - quiet for {minutes:.1f} min. Would ask what you're working on.")


if __name__ == "__main__":
    main()

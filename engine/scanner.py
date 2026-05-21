# ./DeepLearn/engine/scanner.py
# Directory walker for DeepLearn
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
import os
from pathlib import Path
from typing import Callable

# Binary Files that are skipped
BINARY_EXTENSIONS = {
    ".so", ".dll", ".dylib",
    ".bin", ".o", ".a",
    ".class", ".jar",
    ".exe", ".dat",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp",
    ".mp3", ".wav", ".ogg", ".flac",
    ".mp4", ".mkv", ".avi", ".mov",
}



# ======================================
# DEEP LEARN SCANNER CLASS
# ======================================
class DeepLearnScanner:
    """
    DeepLearnScanner
    - Recursively walks a directory tree
    - Calls on_file(path) for each file
    - Respects stop_flag() for graceful cancellation
    """
    # ----------------
    # Initialize
    # ----------------
    def __init__(self, log: Callable[[str], None]):
        self.log = log

    # ----------------
    # Walk Directory
    # ----------------
    def walk(
        self,
        root: Path,
        on_file: Callable[[Path], None],
        stop_flag: Callable[[], bool],
    ):
        """
        Walk a directory tree and call on_file for each file.
        stop_flag() is checked frequently for cancellation.
        """
        root = Path(root).expanduser().resolve()
        self.log(f"🔍 Scanner: walking {root}")

        for dirpath, _, filenames in os.walk(root):
            if stop_flag():
                self.log("🔍️🛑 Scanner: stop requested, aborting.")
                break

            dirpath = Path(dirpath)

            for fname in filenames:
                if stop_flag():
                    self.log("🔍️🛑 Scanner: stop requested during file loop.")
                    break

                full = dirpath / fname
                on_file(full)


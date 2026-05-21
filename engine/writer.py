# ./DeepLearn/engine/writer.py
# SQLite writer for DeepLearn
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
import sqlite3, threading
from pathlib import Path
from typing import Optional, Callable



# ==================================
# DEEP LEARN DATABASE CLASS
# ==================================
class DeepLearnDB:
    """
    DeepLearnDB
    - Thin SQLite wrapper
    - Thread-safe writes
    - WAL mode for concurrency
    - Schema stable + future-proof
    """

    # ----------------
    # Initialize
    # ----------------
    def __init__(self, db_path: Path, log: Optional[Callable[[str], None]] = None):
        self.db_path = Path(db_path).expanduser().resolve()
        self.log = log or (lambda msg: print(msg))

        self._conn: Optional[sqlite3.Connection] = None
        self._lock = threading.Lock()

        self._ensure_open()
        self._ensure_schema()

    # ----------------
    # Ensure Open
    # ----------------
    def _ensure_open(self):
        if self._conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)

            self._conn = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,   # allow worker thread writes
                isolation_level=None,       # autocommit mode
            )

            # Performance + durability
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA temp_store=MEMORY;")

            self.log(f"📚🔓️ DB: opened {self.db_path}")

    # ----------------
    # Close
    # ----------------
    def close(self):
        if self._conn is not None:
            try:
                self._conn.commit()
            except Exception:
                pass

            self._conn.close()
            self._conn = None
            self.log("📚🔐️ DB: connection closed.")

    # ----------------
    # Ensure Schema
    # ----------------
    def _ensure_schema(self):
        """
        Base schema for DeepLearn.
        Future semantic tables can be added here.
        """
        with self._lock:
            cur = self._conn.cursor()

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT NOT NULL,
                    summary TEXT,
                    code_snippets TEXT,
                    tags TEXT,
                    glyphic_memory TEXT,
                    file_label TEXT,
                    size INTEGER,
                    modified TEXT,
                    scanned_at TEXT NOT NULL
                );
                """
            )

            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_files_path ON files(path);"
            )

            self._conn.commit()
            self.log("📚✅️ DB: schema ensured.")

    # ----------------
    # Insert File Entry
    # ----------------
    def insert_file_entry(
        self,
        path: str,
        summary: str,
        code_snippets: str,
        tags: str,
        glyphic_memory: str,
        file_label: str,
        size: int,
        modified: str,
        scanned_at: str,
    ):
        """
        Insert a single file entry.
        Thread-safe. Atomic.
        """
        norm_path = str(Path(path).expanduser().resolve())

        with self._lock:
            cur = self._conn.cursor()

            cur.execute(
                """
                INSERT INTO files (
                    path, summary, code_snippets, tags,
                    glyphic_memory, file_label, size, modified, scanned_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    norm_path,
                    summary,
                    code_snippets,
                    tags,
                    glyphic_memory,
                    file_label,
                    size,
                    modified,
                    scanned_at,
                ),
            )

            self._conn.commit()
            self.log(f"📚📃️ DB: inserted file entry for {norm_path}")

# ./DeepLearn/engine/deeplearn.py
# DeepLearn Engine (GUI-only, DB + scanning + analysis)
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
from pathlib import Path
from typing import Optional, Callable

# folder imports
from .llm_engine import LLMEngine
from .writer import DeepLearnDB
from .scanner import DeepLearnScanner
from .analyzer import DeepLearnAnalyzer



# ======================================
# DEEP LEARN CLASS
# ======================================
class DeepLearn:
    """
    DeepLearn Engine
    - GUI-only mode
    - Requires user-selected DB
    - Uses LLMEngine (provided by GUI)
    - Uses DeepLearnAnalyzer for semantic + file analysis
    - Uses DeepLearnScanner for directory traversal
    """

    # ----------------
    # Initialize
    # ----------------
    def __init__(
        self,
        llm_engine: LLMEngine,
        log: Optional[Callable[[str], None]] = None,
    ):
        self.log = log or (lambda msg: print(msg))

        # LLM engine provided by GUI
        self.llm = llm_engine

        # DB + Analyzer created after DB selection
        self.db: Optional[DeepLearnDB] = None
        self.analyzer: Optional[DeepLearnAnalyzer] = None

        # Scanner always available
        self.scanner = DeepLearnScanner(log=self.log)

        # State
        self._stop_requested = False
        self._paused = False
        self._scan_queue: list[Path] = []
        self._scan_index: int = 0
        self._scan_root: Optional[Path] = None


# ======================================
# Model Handling Section
# ======================================
    # ----------------------
    # Get Available Models
    # ----------------------
    def get_available_models(self):
        return self.llm.get_available_models()

    # -----------------------
    # Get Model Limits
    # -----------------------
    def get_model_limits(self):
        key = self._active_model_key or self.llm.default_key
        ctx = self.llm.get_context_window(key)

        # reserve 25% for prompt + JSON + overhead
        usable = int(ctx * 0.75)

        return {
            "context": ctx,
            "usable": usable,
            "chunk": int(usable * 0.25),
            "file": int(usable * 0.90),
            "directory": int(usable * 0.90),
        }

    # ----------------------
    # Set Model
    # ----------------------
    def set_model(self, key: str):
        self._active_model_key = key
        self.log(f"🧠 DeepLearn: model set to {key}")

        if self.analyzer:
            self.analyzer.set_active_model(key)

            limits = self.get_model_limits()
            self.analyzer.set_prompt_limits(
                chunk=limits["chunk"],
                file=limits["file"]
            )


# ======================================
# Database Handling Section
# ======================================
    # ----------------------
    # Set Database
    # ----------------------
    def set_database(self, db_path: str | Path):
        """
        Set the active database file.
        Required before scanning.
        """
        if self.db:
            self.db.close()
            self.db = None

        self.db = DeepLearnDB(Path(db_path), log=self.log)

        # Analyzer now has DB + LLM
        self.analyzer = DeepLearnAnalyzer(
            llm_engine=self.llm,
            db=self.db,
            log=self.log,
        )

        # Apply limits immediately if model already chosen
        if self._active_model_key:
            limits = self.get_model_limits()
            self.analyzer.set_prompt_limits(
                chunk=limits["chunk"],
                file=limits["file"]
            )
            self.analyzer.set_active_model(self._active_model_key)

        self.log(f"📚 DeepLearn: active database set to {db_path}")


# ==========================================
# Requirements Section
# ==========================================
    # ----------------------
    # LLM Proxy
    # ----------------------
    def _llm_proxy(self, prompt: str, llm: str = "default", persona=None):
        """
        FileAnalyzer expects .query(prompt, llm, persona)
        DeepLearnExtractor expects .generate(prompt)
        This proxy unifies both.
        """
        model_key = self._active_model_key or None
        raw = self.llm.generate(prompt, model_key=model_key)
        return raw

    # ----------------------
    # Require Ready
    # ----------------------
    def require_ready(self):
        if not self.db:
            raise RuntimeError("DeepLearn: No database selected.")
        if not self._active_model_key and not self.llm.default_key:
            raise RuntimeError("DeepLearn: No model selected.")


# ========================================
# Runtime Section
# ========================================
    # ----------------------
    # Pause
    # ----------------------
    def pause(self):

        if not self._scan_queue:
            self.log("ℹ️ DeepLearn: nothing to pause.")
            return

        self._paused = True
        self.log("⏸️ DeepLearn: pause requested.")

    # ----------------------
    # Resume
    # ----------------------
    def resume(self):
        if not self._scan_queue:
            self.log("ℹ️ DeepLearn: no active scan to resume.")
            return
        if self._stop_requested:
            self.log("ℹ️ DeepLearn: cannot resume, scan was stopped.")
            return
        self._paused = False
        self.log("▶️ DeepLearn: resume requested.")

    # ----------------------
    # Stop
    # ----------------------
    def stop(self):
        self._stop_requested = True
        self.log("🛑 DeepLearn: stop requested.")

    # ----------------------
    # Should Stop
    # ----------------------
    def _should_stop(self) -> bool:
        return self._stop_requested

    # ----------------------
    # Scan
    # ----------------------
    def scan(self, root: str | Path):
        self.require_ready()

        if not self.analyzer:
            raise RuntimeError("DeepLearn: analyzer not initialized.")

        self._stop_requested = False
        self._paused = False

        root = Path(root).expanduser().resolve()
        self._scan_root = root
        self.log(f"🔍 DeepLearn: scanning {root}")

        # Build queue only once
        if not self._scan_queue:
            files: list[Path] = []
            self.scanner.walk(root, on_file=lambda p: files.append(p), stop_flag=self._should_stop)
            self._scan_queue = files
            self._scan_index = 0

        for i in range(self._scan_index, len(self._scan_queue)):

            # STOP takes priority
            if self._stop_requested:
                self._scan_index = i
                self.log("⏹️ DeepLearn: scan stopped.")
                return

            # PAUSE yields cleanly
            if self._paused:
                self._scan_index = i
                self.log("⏸️ DeepLearn: scan paused.")
                return

            path = self._scan_queue[i]

            try:
                self.analyzer.analyze_path(path)
            except Exception as e:
                self.log(f"⚠️ DeepLearn: error processing {path}: {e}")

        self._scan_index = len(self._scan_queue)
        self.log("✅ DeepLearn: scan complete.")

        # Reset for next run
        self._scan_queue = []
        self._scan_index = 0
        self._paused = False
        self._stop_requested = False


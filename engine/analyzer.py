# ./DeepLearn/engine/analyzer.py
# Wraps FileAnalyzer + DeepLearnExtractor for DeepLearn
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
from pathlib import Path
from typing import Optional, Callable
from datetime import datetime
import json as _json

# local imports
from .writer import DeepLearnDB
from .file_analyzer import FileAnalyzer
from .scanner import BINARY_EXTENSIONS
from .extractor import DeepLearnExtractor



# ======================================
# DEEP LEARN ANALYZER CLASS
# ======================================
class DeepLearnAnalyzer:
    # ----------------
    # Initialize
    # ----------------
    def __init__(self, llm_engine, db: DeepLearnDB, log: Optional[Callable[[str], None]] = None):
        self.llm = llm_engine
        self.db = db
        self.log = log or (lambda msg: print(msg))

        # Existing analyzer (images, audio, video, text)
        self.file_analyzer = FileAnalyzer(llm=self.llm_proxy, log=self.log)

        # New semantic extractor (Python only)
        self.extractor = DeepLearnExtractor(llm=self.llm, log=self.log)

    # ------------------
    # Set Active Model
    # ------------------
    def set_active_model(self, key: str):
        self.extractor.model_key_smart = key
        self.log(f"👁️‍🗨️️ Analyzer: active model set for extractor → {key}")

    # ----------------
    # Analyze Path
    # ----------------
    def analyze_path(self, path: Path):
        ext = path.suffix.lower()

        # Skip binaries
        if ext in BINARY_EXTENSIONS:
            self.log(f"⏭️ Binary skipped by extension: {path}")
            return

        self.log(f"🔍 Analyzing file: {path}")
        scanned_at = datetime.utcnow().isoformat() + "Z"

        # PYTHON FILES → DeepLearnExtractor
        if ext == ".py":
            self.log(f"📃️ Python file detected → DeepLearnExtractor: {path}")

            try:
                full_code = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                full_code = ""

            # Run semantic extractor
            try:
                semantic_json = self.extractor.summarize_code_file(full_code, str(path))
            except Exception as e:
                self.log(f"⚠️ Extractor failed for {path}: {e}")
                semantic_json = {}

            # Fallback to FileAnalyzer for glyphic + summary
            info = self.file_analyzer.analyze_regular_file(str(path), full_code)

            # Merge semantic JSON into code_snippets column
            semantic_str = _json.dumps(semantic_json, separators=(",", ":"))

            # Collect metadata
            summary = info.get("summary", "")
            glyphic = info.get("glyphic_memory", "")
            file_label = info.get("file_label", "python")
            code_blocks = info.get("code_blocks") or []

            # Add extractor JSON as first code block
            code_blocks.insert(0, {"semantic_summary": semantic_json})

            # Tag inference
            tags = []
            low = summary.lower()
            if "controller" in low:
                tags.append("controller")
            if "config" in low or "settings" in low:
                tags.append("config")
            if "schema" in low:
                tags.append("schema")
            if "plan" in low or "planning" in low:
                tags.append("planning")
            if "architecture" in low:
                tags.append("architecture")
            if "utility" in low or "helper" in low:
                tags.append("utility")

            tags_str = ",".join(sorted(set(tags)))
            snippets_str = _json.dumps(code_blocks, separators=(",", ":"))

            # File stats
            try:
                stat = path.stat()
                size = stat.st_size
                modified = datetime.utcfromtimestamp(stat.st_mtime).isoformat() + "Z"
            except Exception:
                size = 0
                modified = ""

            # Store in DB
            self.db.insert_file_entry(
                path=str(path),
                summary=summary,
                code_snippets=snippets_str,
                tags=tags_str,
                glyphic_memory=glyphic,
                file_label=file_label,
                size=size,
                modified=modified,
                scanned_at=scanned_at,
            )

            self.log(f"✅ Analyzer: stored Python semantic entry for {path}")
            return

        # NON-PYTHON FILES → FileAnalyzer only
        content = ""
        if ext in self.file_analyzer.IMAGE_EXTENSIONS:
            info = self.file_analyzer.analyze_image_file(str(path))
        elif ext in self.file_analyzer.AUDIO_EXTENSIONS:
            info = self.file_analyzer.analyze_audio_file(str(path))
        elif ext in self.file_analyzer.VIDEO_EXTENSIONS:
            info = self.file_analyzer.analyze_video_file(str(path))
        else:
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                content = ""
            info = self.file_analyzer.analyze_regular_file(str(path), content)

        # METADATA EXTRACTION
        try:
            stat = path.stat()
            size = stat.st_size
            modified = datetime.utcfromtimestamp(stat.st_mtime).isoformat() + "Z"
        except Exception:
            size = 0
            modified = ""

        summary = info.get("summary", "")
        glyphic = info.get("glyphic_memory", "")
        file_label = info.get("file_label", "unknown")
        code_blocks = info.get("code_blocks") or []

        # Tag inference
        tags = []
        low = summary.lower()
        if "controller" in low:
            tags.append("controller")
        if "config" in low or "settings" in low:
            tags.append("config")
        if "schema" in low:
            tags.append("schema")
        if "plan" in low or "planning" in low:
            tags.append("planning")
        if "architecture" in low:
            tags.append("architecture")
        if "utility" in low or "helper" in low:
            tags.append("utility")

        tags_str = ",".join(sorted(set(tags)))
        snippets_str = _json.dumps(code_blocks, separators=(",", ":")) if code_blocks else ""

        # STORE ENTRY
        self.db.insert_file_entry(
            path=str(path),
            summary=summary,
            code_snippets=snippets_str,
            tags=tags_str,
            glyphic_memory=glyphic,
            file_label=file_label,
            size=size,
            modified=modified,
            scanned_at=scanned_at,
        )

        self.log(f"✅ Analyzer: stored entry for {path}")

    # --------------------
    # Set Prompt Limits
    # --------------------
    def set_prompt_limits(self, chunk: int, file: int):
        """
        Apply model-aware limits to DeepLearnExtractor's prompt builder.
        """
        if hasattr(self.extractor, "prompt") and self.extractor.prompt:
            self.extractor.prompt.MAX_CHUNK = chunk
            self.extractor.prompt.MAX_FILE = file
            self.log(f"👁️‍🗨️️ Analyzer: prompt limits set (chunk={chunk}, file={file})")

    # ----------------
    # LLM Proxy
    # ----------------
    def llm_proxy(self, prompt, llm="default", persona=None):
        """
        Compatibility wrapper for FileAnalyzer.
        Always routes through the REAL LLMEngine.
        """
        return self.llm.generate(prompt, model_key=None)



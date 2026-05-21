# ./DeepLearn/engine/file_analyzer.py
# File Analyzer for DeepLearn (non-Python files)
# Created By: David Kistner (Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
import re, os, json, hashlib
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional



# ======================================
# FILE ANALYZER CLASS
# ======================================
class FileAnalyzer:
    """
    FileAnalyzer
    - Handles non-Python files
    - Python files are handled by DeepLearnExtractor (in analyzer.py)
    - Supports:
        • images (OCR optional)
        • audio (STT optional)
        • video (video→audio optional)
        • generic text / configs / unknown files
    """

    LARGE_TEXT_THRESHOLD = 50_000  # bytes

    IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff"]
    AUDIO_EXTENSIONS = [".mp3", ".wav", ".flac", ".ogg", ".m4a"]
    VIDEO_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".mpg", ".mpeg"]

    # ----------------
    # Initialize
    # ----------------
    def __init__(
        self,
        llm: Callable[[str], str],
        log: Optional[Callable[[str], None]] = None,
        ocr_func=None,
        stt_func=None,
        video_to_audio_func=None,
    ):
        self.llm = llm
        self.log = log or (lambda msg: print(msg))

        self.ocr_func = ocr_func
        self.stt_func = stt_func
        self.video_to_audio_func = video_to_audio_func



# ======================================
# MetaData Helper Section
# ======================================
    # ----------------
    # Hash Content
    # ----------------
    def hash_content(self, content: str) -> str:
        if not isinstance(content, str):
            content = str(content)
        return hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()

    # ----------------
    # Collect MetaData
    # ----------------
    def collect_meta(self, path: str, content: str) -> dict:
        try:
            size = os.path.getsize(path)
        except Exception:
            size = len(content.encode("utf-8", errors="ignore")) if content else 0

        try:
            mtime = os.path.getmtime(path)
        except Exception:
            mtime = None

        return {
            "hash": self.hash_content(content),
            "size": size,
            "modified": mtime,
        }

    # ----------------
    # Is Large Text
    # ----------------
    def is_large_text(self, path: str, content: str) -> bool:
        try:
            size = os.path.getsize(path)
        except Exception:
            size = len(content.encode("utf-8", errors="ignore")) if content else 0
        return size > self.LARGE_TEXT_THRESHOLD

    # --------------------------
    # GENERIC LLM JSON CALL
    # --------------------------
    def _llm_json(self, prompt: str) -> dict:
        """
        Calls LLMEngine.generate() via llm proxy.
        Tries hard to extract a JSON object from mixed output.
        Returns {} on failure.
        """
        try:
            raw = self.llm(prompt)
            # Optional: log raw once for debugging
            # self.log(f"[FileAnalyzer RAW]\n{raw!r}")

            # Normalize
            text = raw.replace("\r\n", "\n")
            text = text.replace("```json", "").replace("```", "")
            text = text.replace("\\\"", "\"")

            # Trim to outermost braces if present
            if "{" in text and "}" in text:
                start = text.find("{")
                end = text.rfind("}") + 1
                text = text[start:end]

            # Remove trailing commas before } or ]
            text = re.sub(r",\s*([}\]])", r"\1", text)

            # Try direct parse first
            try:
                return json.loads(text)
            except Exception:
                pass

            # Fallback: find first brace block that looks like JSON
            blocks = re.findall(r"\{(?:[^{}]|(?:\{[^{}]*\}))*\}", text, flags=re.DOTALL)
            for block in blocks:
                cleaned = block.strip()
                if len(cleaned) < 20:
                    continue
                if ":" not in cleaned or "\"" not in cleaned:
                    continue
                try:
                    return json.loads(cleaned)
                except Exception:
                    continue

            # If nothing worked, return empty
            return {}
        except Exception as e:
            # Last‑ditch failure
            self.log(f"⚠️ FileAnalyzer: _llm_json failed: {e}")
            return {}

    # --------------------------------------
    # Analyze Regular File
    # --------------------------------------
    def analyze_regular_file(self, file_path: str, content: str) -> dict:
        scanned_at = datetime.utcnow().isoformat() + "Z"

        prompt = (
            "You are analyzing a generic text/config/unknown file.\n"
            f"File path: {file_path}\n"
            f"Scanned at: {scanned_at}\n\n"
            "Content (truncated):\n"
            f"{content[:16000]}\n\n"
            "Tasks:\n"
            "- Identify file_label (e.g. 'config', 'text', 'json', 'unknown').\n"
            "- Provide a short summary.\n"
            "- Extract any code blocks (if present) with:\n"
            "    language, purpose, content.\n"
            "- Produce a glyphic_memory string (emojis only).\n"
            "Return JSON ONLY with keys: file_label, summary, glyphic_memory, code_blocks."
        )

        data = self._llm_json(prompt)

        file_label = data.get("file_label", "unknown")
        summary = data.get("summary", f"Scanned file at {file_path}.")
        glyphic = data.get("glyphic_memory", "📄")
        code_blocks = data.get("code_blocks") or []

        return {
            "file_label": file_label,
            "summary": summary,
            "glyphic_memory": glyphic,
            "code_blocks": code_blocks,
            "segments": [],
            "scanned_at": scanned_at,
            "path": file_path,
        }

    # ------------------------
    # Analyze Image File
    # ------------------------
    def analyze_image_file(self, file_path: str) -> dict:
        scanned_at = datetime.utcnow().isoformat() + "Z"

        ocr_text = ""
        if self.ocr_func:
            try:
                ocr_text = self.ocr_func(file_path) or ""
            except Exception as e:
                self.log(f"⚠️ OCR failed for {file_path}: {e}")
        else:
            self.log(f"ℹ️ No OCR configured for {file_path}")

        prompt = (
            "You are analyzing an image.\n"
            f"Image file: {file_path}\n\n"
            f"OCR text (may be empty):\n{ocr_text[:8000]}\n\n"
            "Tasks:\n"
            "- Provide a human summary.\n"
            "- Choose file_label (e.g. 'image', 'screenshot', 'diagram').\n"
            "- Produce glyphic_memory (emojis only).\n"
            "Return JSON ONLY with keys: file_label, summary, glyphic_memory."
        )

        data = self._llm_json(prompt)

        return {
            "file_label": data.get("file_label", "image"),
            "summary": data.get("summary", f"Image at {file_path}."),
            "glyphic_memory": data.get("glyphic_memory", "🖼️"),
            "code_blocks": [],
            "segments": [],
            "scanned_at": scanned_at,
            "path": file_path,
        }

    # --------------------------------------
    # Analyze Audio File
    # --------------------------------------
    def analyze_audio_file(self, file_path: str) -> dict:
        scanned_at = datetime.utcnow().isoformat() + "Z"

        transcript = ""
        if self.stt_func:
            try:
                transcript = self.stt_func(file_path) or ""
            except Exception as e:
                self.log(f"⚠️ STT failed for {file_path}: {e}")
        else:
            self.log(f"ℹ️ No STT configured for {file_path}")

        prompt = (
            "You are analyzing an audio file.\n"
            f"Audio file: {file_path}\n\n"
            f"Transcript (may be empty):\n{transcript[:12000]}\n\n"
            "Tasks:\n"
            "- Provide a summary.\n"
            "- Choose file_label.\n"
            "- Produce glyphic_memory (emojis only).\n"
            "Return JSON ONLY with keys: file_label, summary, glyphic_memory."
        )

        data = self._llm_json(prompt)

        return {
            "file_label": data.get("file_label", "audio"),
            "summary": data.get("summary", f"Audio at {file_path}."),
            "glyphic_memory": data.get("glyphic_memory", "🎧"),
            "code_blocks": [],
            "segments": [],
            "scanned_at": scanned_at,
            "path": file_path,
        }

    # --------------------------------------
    # Analyze Video File
    # --------------------------------------
    def analyze_video_file(self, file_path: str) -> dict:
        scanned_at = datetime.utcnow().isoformat() + "Z"

        transcript = ""
        audio_path = None

        if self.video_to_audio_func:
            try:
                audio_path = self.video_to_audio_func(file_path)
            except Exception as e:
                self.log(f"⚠️ Video→audio failed for {file_path}: {e}")

        if audio_path and self.stt_func:
            try:
                transcript = self.stt_func(audio_path) or ""
            except Exception as e:
                self.log(f"⚠️ STT on video audio failed for {file_path}: {e}")

        prompt = (
            "You are analyzing a video file.\n"
            f"Video file: {file_path}\n\n"
            f"Transcript (may be empty):\n{transcript[:12000]}\n\n"
            "Tasks:\n"
            "- Provide a summary.\n"
            "- Choose file_label.\n"
            "- Produce glyphic_memory (emojis only).\n"
            "Return JSON ONLY with keys: file_label, summary, glyphic_memory."
        )

        data = self._llm_json(prompt)

        return {
            "file_label": data.get("file_label", "video"),
            "summary": data.get("summary", f"Video at {file_path}."),
            "glyphic_memory": data.get("glyphic_memory", "🎥"),
            "code_blocks": [],
            "segments": [],
            "scanned_at": scanned_at,
            "path": file_path,
        }


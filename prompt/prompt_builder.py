# tools/DeepLearn/prompt/prompt_builder.py
# DeepLearn Prompt Builder (Model-Agnostic, Strict JSON)
# Created By: David Kistner (Unconditional Love) at GlyphicMind Solutions LLC.



#system imports
import json
from typing import Optional, Callable



# =====================================
# DEEP LEARN PROMPT CLASS
# =====================================
class DeepLearnPrompt:
    """
    DeepLearn Prompt Builder
    - STRICT JSON ONLY
    - Fully model-agnostic (Qwen, Llama, Mistral, DeepSeek, Gemma, etc.)
    - No model-specific tokens, roles, or chat templates
    """
    # -------------
    # Initialize
    # -------------
    def __init__(self, log: Optional[Callable[[str], None]] = None):
        self.log = log or (lambda msg: print(msg))
        self.MAX_CHUNK = 6000
        self.MAX_FILE = 26000

    # -------------
    # Sanitize
    # -------------
    def _sanitize(self, text: str) -> str:
        return text.replace("\r\n", "\n")

    # -------------
    # Set Limits
    # -------------
    def set_limits(self, chunk: int, file: int):
        self.MAX_CHUNK = chunk
        self.MAX_FILE = file

    # -------------
    # JSON Header
    # -------------
    def _json_header(self):
        return (
            "You are DeepLearn, a semantic analysis engine.\n"
            "You MUST output STRICT JSON ONLY.\n"
            "Rules:\n"
            "- No prose outside JSON.\n"
            "- No markdown.\n"
            "- No comments.\n"
            "- No role labels.\n"
            "- No chat formatting.\n"
            "- Escape quotes inside JSON strings.\n"
            "- No trailing commas.\n"
            "- If unsure, leave fields empty.\n"
            "- If file is empty, output {}.\n"
            "- If you cannot comply, output {}.\n\n"
        )

    # -----------------------------
    # Build Chunk Summary Prompt
    # -----------------------------
    def build_chunk_summary_prompt(self, code_chunk: str, path: str) -> str:
        code_chunk = self._sanitize(code_chunk)
        schema = {
            "path": path,
            "summary": "",
            "classes": [],
            "functions": [],
            "imports": []
        }
        prompt = (
            self._json_header() +
            "Task:\n"
            "- Summarize this Python code CHUNK.\n"
            "- Use the following JSON schema:\n"
            f"{json.dumps(schema, indent=2)}\n\n"
            "CODE_START\n"
            f"{code_chunk}\n"
            "CODE_END\n"
        )
        self.log(f"📝 DeepLearnPrompt: Chunk prompt generated for {path}")
        return prompt

    # ----------------------------
    # Build File Summary Prompt
    # ----------------------------
    def build_file_summary_prompt(self, full_code: str, path: str) -> str:
        full_code = self._sanitize(full_code)
        schema = {
            "file": path,
            "summary": "",
            "architecture_role": "",
            "chunksummary": [],
            "imports": [],
            "classes": [],
            "functions": [],
            "indexrating": [],
            "importrating": []
        }
        prompt = (
            self._json_header() +
            "Task:\n"
            "- Summarize this entire Python FILE.\n"
            "- Use the following JSON schema:\n"
            f"{json.dumps(schema, indent=2)}\n\n"
            "FULL_CODE_START\n"
            f"{full_code}\n"
            "FULL_CODE_END\n"
        )
        self.log(f"📝 DeepLearnPrompt: File prompt generated for {path}")
        return prompt

    # --------------------------------
    # Build Directory Summary Prompt
    # ---------------------------------
    def build_directory_summary_prompt(self, summaries: list, root: str) -> str:
        schema = {
            "root": root,
            "files": [],
            "modules": [],
            "relationships": [],
            "architecture": [],
            "missing": []
        }
        prompt = (
            self._json_header() +
            "Task:\n"
            "- Merge these file summaries into a directory-level semantic map.\n"
            "- Use the following JSON schema:\n"
            f"{json.dumps(schema, indent=2)}\n\n"
            "FILE_SUMMARIES_JSON:\n"
            f"{json.dumps(summaries, indent=2)}\n"
        )
        self.log(f"📝 DeepLearnPrompt: Directory prompt generated for {root}")
        return prompt


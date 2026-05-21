# tools/DeepLearn/engine/extractor.py
# DeepLearn Extractor
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
import json, re
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable

# folder imports
from .llm_engine import LLMEngine
from prompt.prompt_builder import DeepLearnPrompt
from prompt.prompt_wrapper import DeepLearnPromptWrapper



# ======================================
# DEEP LEARN EXTRACTOR CLASS
# ======================================
class DeepLearnExtractor:
    """
    DeepLearnExtractor
    - Wraps LLMEngine + DeepLearnPrompt
    - Produces STRICT JSON summaries for:
        - Python code chunks
        - Whole Python files
        - Directory-level semantic maps
    - Can be used alongside FileAnalyzer or as an upgrade path.
    """

    # ----------------
    # Initialize
    # ----------------
    def __init__(
        self,
        llm: LLMEngine,
        log: Optional[Callable[[str], None]] = None,
        model_key_fast: Optional[str] = None,
        model_key_smart: Optional[str] = None,
        strict_json: bool = True,
    ):
        self.llm = llm
        self.log = log or (lambda msg: print(msg))
        self.prompt = DeepLearnPrompt(log=self.log)

        # Optional model hints (fast vs smart)
        self.model_key_fast = model_key_fast
        self.model_key_smart = model_key_smart

        # Strict JSON
        self.strict_json = strict_json

        #model wrapper
        self.wrapper = DeepLearnPromptWrapper(llm.default_key)


# ======================================
# Model Section
# ======================================
    # -------------------------
    # Select Model for Chunk
    # -------------------------
    def _select_model_for_chunk(self) -> Optional[str]:
        if self.model_key_fast:
            return self.model_key_fast
        return self.llm.default_key

    # -------------------------
    # Select Model for File
    # -------------------------
    def _select_model_for_file(self) -> Optional[str]:
        if self.model_key_smart:
            return self.model_key_smart
        if self.model_key_fast:
            return self.model_key_fast
        return self.llm.default_key


# ======================================
# Extraction Section
# ======================================
    # ---------------------------
    # Extract All JSON Objects
    # ---------------------------
    def _extract_all_json_objects(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract ONLY valid JSON objects from the LLM output.
        - Strips fences
        - Auto-repairs trivial issues
        - Ignores tiny / non-JSON-like blocks
        """

        # Normalize
        text = text.replace("\r\n", "\n")
        text = text.replace("```json", "").replace("```", "")
        text = text.replace("\\\"", "\"")

        # Auto-repair: trim to outermost braces if present
        if "{" in text and "}" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            text = text[start:end]

        # Remove trailing commas before } or ]
        text = re.sub(r",\s*([}\]])", r"\1", text)

        # Find brace blocks
        json_blocks = re.findall(r"\{(?:[^{}]|(?:\{[^{}]*\}))*\}", text, flags=re.DOTALL)

        results: List[Dict[str, Any]] = []

        for block in json_blocks:
            cleaned = block.strip()

            # Strict filter: skip tiny / non-JSON-like
            if len(cleaned) < 20:
                continue
            if ":" not in cleaned:
                continue
            if "\"" not in cleaned:
                continue

            try:
                obj = json.loads(cleaned)
                if isinstance(obj, dict):
                    results.append(obj)
                    self.log("🧠️📃✅️ DeepLearnExtractor: JSON object parsed successfully.")
            except Exception:
                continue

            continue

        return results

    # ---------------------
    # Call LLM JSON
    # ---------------------
    def _call_llm_json(self, prompt: str, model_key: Optional[str]) -> Any:
        """
        Call LLMEngine.generate and parse STRICT JSON output.
        """

        self.log(f"[PROMPT_LENGTH] {len(prompt)} characters")

        # System block: JSON rules
        system_block = (
            "You are DeepLearn. You MUST output STRICT JSON ONLY.\n"
            "No markdown. No prose. No comments. No role labels.\n"
            "If unsure, output {}.\n"
        )

        # User block: the actual prompt
        user_block = prompt

        # Wrap using model-specific template
        wrapped = self.wrapper.wrap(system_block, user_block)

        # Generate
        raw = self.llm.generate(wrapped, model_key=model_key)

        self.log("🧠️💬️ LLM Engine Raw Output:")
        self.log(f"[RAW_OUTPUT]\n{raw}")
        self.log(f"[RAW_REPR] {repr(raw)}")

        # Extract JSON
        objects = self._extract_all_json_objects(raw)

        if not objects:
            raise ValueError("No JSON objects found in LLM output.")

        # Prefer objects with 'file' or 'summary'
        if len(objects) > 1:
            for obj in objects:
                if isinstance(obj, dict) and ("file" in obj or "summary" in obj):
                    return obj
            return objects[0]

        return objects[0]


# ======================================
# Summery Section
# ======================================
    # -------------------------
    # Summarize Code Chunk 
    # -------------------------
    def summarize_code_chunk(self, code_chunk: str, path: str) -> Dict[str, Any]:
        """
        Summarize a Python code CHUNK into structured JSON.
        """

        prompt = self.prompt.build_chunk_summary_prompt(code_chunk, path)
        model_key = self._select_model_for_chunk()

        data = self._call_llm_json(prompt, model_key=model_key)

        if isinstance(data, list):
            data = data[0]

        if not isinstance(data, dict):
            raise ValueError("Chunk summary JSON is not an object.")

        self.log(f"✅ DeepLearnExtractor: chunk summary generated for {path}")
        return data

    # ----------------------
    # Summarize Code File
    # ----------------------
    def summarize_code_file(self, full_code: str, path: str) -> Dict[str, Any]:
        """
        Summarize an entire Python FILE into structured JSON.
        """

        prompt = self.prompt.build_file_summary_prompt(full_code, path)
        model_key = self._select_model_for_file()

        data = self._call_llm_json(prompt, model_key=model_key)

        if isinstance(data, list):
            data = data[0]

        if not isinstance(data, dict):
            raise ValueError("File summary JSON is not an object.")

        self.log(f"✅ DeepLearnExtractor: file summary generated for {path}")
        return data

    # -----------------------
    # Summarize Directory
    # -----------------------
    def summarize_directory(self, file_summaries: List[Dict[str, Any]], root: str) -> Dict[str, Any]:
        """
        Merge file summaries into a directory-level semantic map.
        """

        prompt = self.prompt.build_directory_summary_prompt(file_summaries, root)
        model_key = self._select_model_for_file()

        data = self._call_llm_json(prompt, model_key=model_key)

        if isinstance(data, list):
            data = data[0]

        if not isinstance(data, dict):
            raise ValueError("Directory summary JSON is not an object.")

        self.log(f"✅ DeepLearnExtractor: directory summary generated for {root}")
        return data


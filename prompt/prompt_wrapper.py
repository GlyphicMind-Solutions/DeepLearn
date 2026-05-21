# ./DeepLearn/prompt/prompt_wrapper.py
# Model-Agnostic Prompt Wrapper for DeepLearn
# Created By: David Kistner (Unconditional Love) at GlyphicMind Solutions LLC.



#system imports
from typing import Optional



# ===========================================
# DEEP LEARN PROMPT WRAPPER CLASS
# ===========================================
class DeepLearnPromptWrapper:
    """
    Model-agnostic wrapper for DeepLearn prompts.
    Supports:
        - Qwen
        - Llama / Hermes
        - Gemma
        - Mistral
        - GPT-OSS
        - Fallback markdown
    """
    # -------------------------
    # Initialize
    # -------------------------
    def __init__(self, model_key: str):
        self.model_key = (model_key or "").lower()

    # -------------------------
    # Detect Model Family
    # -------------------------
    def _detect_family(self) -> str:
        key = self.model_key

        if "gemma" in key or "dream" in key:
            return "gemma"

        if "mistral" in key:
            return "mistral"

        if "gpt" in key or "20b" in key:
            return "gpt"

        if "llama" in key or "hermes" in key:
            return "llama"

        if "qwen" in key or "qwencoder" in key:
            return "qwen"

        return "fallback"

    # -------------------------
    # Wrap Prompt
    # -------------------------
    def wrap(self, system_block: str, user_block: str) -> str:
        family = self._detect_family()

        # GEMMA
        if family == "gemma":
            return (
                f"<start_of_turn>system\n"
                f"{system_block}\n"
                f"<end_of_turn>\n\n"
                f"<start_of_turn>user\n"
                f"{user_block}\n"
                f"<end_of_turn>\n\n"
                f"<start_of_turn>assistant\n"
            )

        # MISTRAL
        if family == "mistral":
            return (
                f"<|im_start|>system\n"
                f"[INST]\n"
                f"{system_block}\n"
                f"[/INST]\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>user\n"
                f"{user_block}\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>assistant\n"
            )

        # QWEN
        if family == "qwen":
            return (
                f"<|im_start|>system\n"
                f"{system_block}\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>user\n"
                f"{user_block}\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>assistant\n"
            )

        # GPT-OSS (analysis + final)
        if family == "gpt":
            return (
                f"<|start|>system<|message|>\n"
                f"{system_block}\n"
                f"<|end|>\n\n"
                f"<|start|>user<|message|>\n"
                f"{user_block}\n"
                f"<|end|>\n\n"
                f"<|start|>(analysis)assistantanalysis<|message|>\n"
                f"Thinking...\n"
                f"<|end|>\n\n"
                f"<|start|>assistantfinal<|message|>\n"
            )

        # LLAMA / HERMES
        if family == "llama":
            return (
                f"<|im_start|>system\n"
                f"{system_block}\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>user\n"
                f"{user_block}\n"
                f"<|im_end|>\n\n"
                f"<|im_start|>assistant\n"
            )

        # FALLBACK (markdown)
        return (
            f"# SYSTEM\n"
            f"{system_block}\n\n"
            f"# USER\n"
            f"{user_block}\n\n"
            f"# ASSISTANT\n"
        )


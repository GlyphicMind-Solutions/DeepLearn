# DeepLearn
### AI‑Powered Semantic Code & File Indexer  

---

## 📘 Overview

DeepLearn is a **local, offline, model‑agnostic semantic analysis engine** designed to scan entire directories, summarize code, extract structure, and store everything in a SQLite database.

It uses:

- **llama.cpp** for local GGUF inference  
- **DeepLearnPrompt** for strict JSON summarization  
- **DeepLearnPromptWrapper** for model‑aware prompt formatting  
- **DeepLearnExtractor** for Python semantic analysis  
- **FileAnalyzer** for non‑Python files  
- **DeepLearnDB** for persistent storage  
- **DeepLearnScanner** for directory traversal  
- **PyQt5 GUI** for interactive scanning  

DeepLearn is fully offline, private, and runs entirely on your machine.

---

## 🚀 Features

- **Model‑agnostic prompt wrapper system**  
  Supports Qwen, Llama, Mistral, Gemma, GPT‑OSS, and fallback markdown.

- **Strict JSON semantic summaries**  
  Ensures predictable, machine‑readable output.

- **Python code structure extraction**  
  Classes, functions, imports, architecture roles, and chunk summaries.

- **Generic file analysis**  
  Text, configs, images, audio, video, and unknown files.

- **SQLite storage with WAL mode**  
  Fast, concurrent, thread‑safe writes.

- **Pause / resume / stop scanning**  
  Long scans can be controlled interactively.

- **GUI with full logging**  
  Real‑time status, progress, and error reporting.

- **Manifest‑based model registry**  
  Automatically discovers GGUF models.

---

## 🧠 Architecture Diagram
```
┌──────────────────────────┐
│      DeepLearn GUI       │
│  (deeplearn_window.py)   │
└──────────────┬───────────┘
               │
               ▼
┌──────────────────┐
│   DeepLearn      │
│ (engine core)    │
└───────┬──────────┘
        │
        ▼
┌────────────────────┐
│   DeepLearnDB      │
│ (SQLite storage)   │
└──────────┬─────────┘
           │
           ▼
┌────────────────────┐
│ DeepLearnAnalyzer  │
│  File + Python     │
│  semantic analysis │
└──────────┬─────────┘
           │
           ▼
┌────────────────────┐
│ DeepLearnExtractor │
│  (Python semantic) │
└──────────┬─────────┘
           │
           ▼
┌────────────────────┐
│ DeepLearnPrompt    │
│ DeepLearnWrapper   │
└──────────┬─────────┘
           │
           ▼
┌────────────────────┐
│    LLMEngine       │
│ (llama.cpp loader) │
└────────────────────┘
```


---

## 📁 Directory Structure
```
DeepLearn/
│
├── engine/
│   ├── llm_engine.py          # GGUF loader (llama.cpp)
│   ├── deeplearn.py           # Core engine (DB + scanning + analysis)
│   ├── analyzer.py            # File + Python semantic analyzer
│   ├── extractor.py           # Python semantic extractor
│   ├── file_analyzer.py       # Non-Python file analyzer
│   ├── scanner.py             # Directory walker
│   ├── writer.py              # SQLite writer
│   └── init.py
│
├── gui/
│   ├── deeplearn_window.py    # Full PyQt5 GUI
│   └── init.py
│
├── prompt/
│   ├── prompt_builder.py      # Strict JSON prompt builder
│   ├── prompt_wrapper.py      # Model-aware wrapper (Qwen/Llama/Mistral/Gemma/GPT)
│   └── init.py
│
├── models/
│   ├── manifest.yaml          # Points to system-level models.yaml
│   └── init.py
│
├── config/
│   └── settings.json
│
├── requirements.txt
└── README.md
```

---

## 🧩 Model-Agnostic Prompt Wrapper System

DeepLearn uses a **two‑layer prompt system**:

### 1. **DeepLearnPrompt**
Builds the *semantic task*:
- JSON schema  
- Code block  
- Directory summaries  
- Chunk summaries  

### 2. **DeepLearnPromptWrapper**
Wraps the prompt using the correct chat template for the model:

- **Gemma** → `<start_of_turn>` format  
- **Mistral** → `<|im_start|>` format  
- **Qwen** → `<|im_start|>` format  
- **Llama/Hermes** → `<|im_start|>` format  
- **GPT‑OSS** → analysis + final channels  
- **Fallback** → Markdown SYSTEM/USER/ASSISTANT  

This ensures **maximum compatibility** across all GGUF models.

---

## 🛠 Installation
```
git clone https://github.com/GlyphicMind-Solutions/DeepLearn.git
cd DeepLearn
pip install -r requirements.txt

```

---

## 🧪 Requirements
```
llama-cpp-python>=0.2.56
PyYAML>=6.0.1
requests>=2.31.0
numpy>=1.26.0
PyQt5>=5.15.10
```

Optional extras:
```
OCR / STT / Video
pytesseract
pillow
ffmpeg-python
openai-whisper
```


---

## ▶️ Running DeepLearn

```
python -m DeepLearn.gui.deeplearn_window

```
or from the directory DeepLearn:
```
python3 deeplearn_window.py
```

---

## 🧠 Model Setup

Edit:
```
DeepLearn/models/manifest.yaml
```

Example:
```
models: /path/to/system/models.yaml
```

Your system-level `models.yaml` defines:

- model keys  
- paths  
- context windows  
- templates  

---

## 📂 Usage

1. Launch DeepLearn  
2. Select a GGUF model  
3. Select or create a SQLite database  
4. Select a directory to scan  
5. Start scanning  
6. Pause / resume / stop anytime  
7. Explore results in your DB viewer  

---

## 🔒 Safety & Privacy

DeepLearn is:

- fully offline  
- local‑only  
- no telemetry  
- no cloud calls  
- no external dependencies beyond llama.cpp  

Your code and data **never leave your machine**.

---

## ❤️ Author

**David Kistner (Unconditional Love)**  
GlyphicMind Solutions LLC

---

## 📄 License

Proprietary — All rights reserved.


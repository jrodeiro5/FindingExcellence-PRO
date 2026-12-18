---
title: Setup and Configuration
topics: [guides]
sources:
  - {id: readme, type: file, path: README.md}
  - {id: claudem, type: file, path: CLAUDE.md}
  - {id: pyproject, type: file, path: pyproject.toml}
  - {id: env-example, type: file, path: .env.example}
  - {id: start-bat, type: file, path: start.bat}
  - {id: stop-bat, type: file, path: stop.bat}
  - {id: ollama-client, type: file, path: backend/ai/ollama_client.py}
  - {id: ai-services, type: file, path: backend/ai/ai_services.py}
---

# Setup and Configuration

This guide covers installing dependencies, configuring the application, and
running both the backend and desktop frontend.

## Prerequisites

- **Windows 10+** (use Windows CMD, not PowerShell — `.bat` scripts do not
  work in PowerShell/Git Bash).
- **Python 3.12+** (required by `pyproject.toml` ([@pyproject])).
- **Ollama** (for AI features): install from https://ollama.com. The models this
  app uses and how they are managed are covered in [AI Integration](../architecture/ai-integration).

## One-Time Setup

Clone the repository ([@readme]) and create the environment yourself:

```cmd
git clone https://github.com/jrodeiro5/FindingExcellence-PRO.git
cd FindingExcellence-PRO
uv venv .venv
.venv\Scripts\activate.bat
uv pip install -e .
```

The `uv-setup.bat` script referenced in the README and CLAUDE.md is **not
present in the repository** — it is git-ignored (`.gitignore`) and intentionally
local-only. `start.bat` checks for `.venv` and tells you to install dependencies
if it is missing. Optional features install separately:

```cmd
uv pip install -e .[privacy]      # PII detection/masking (Presidio)
uv pip install -e .[ner]          # Entity extraction (GliNER)
uv pip install -e .[chunking]     # Semantic chunking (Chonkie)
uv pip install -e .[performance]  # Fast CSV (Polars)
uv pip install -e .[documents]    # Word/PowerPoint support
uv pip install -e .[all]          # Everything
```

## Ollama Models

For AI features, pull the required models:

```cmd
ollama pull phi4-mini         # Primary model (~2.5 GB, fast CPU)
ollama pull deepseek-ocr      # Vision/OCR (~3 GB, 97% accuracy)
```

The backend selects models from a hardcoded list in `OllamaClient.MODELS`
rather than from `OLLAMA_MODEL`: phi4-mini is the primary general model,
qwen3:4b-instruct is the fallback, and deepseek-ocr handles vision. Only
phi4-mini is warmed on startup (the `general` model in `OllamaClient.MODELS`), so it must be pulled for warmup to succeed; deepseek-ocr is invoked on demand for OCR and must also be pulled, but it is not pre-warmed.

`OLLAMA_FAST_MODEL` (documented in `.env.example` as `deepseek-r1:1.5b`) is
not read by the code. Natural-language parsing instead calls
`OllamaClient.MODELS["general_fast"]`, which is hardcoded to `phi4-mini`
([@ollama-client], [@ai-services]). `OLLAMA_MODEL` and `OLLAMA_VISION_MODEL`
in `.env.example` are likewise ignored: all model selection comes from the
hardcoded `MODELS` dict, so to change which model handles a request, edit
`MODELS`, not `.env`.

Total model storage: ~5.5 GB. Ollama runs as a Windows background service
automatically after installation. See CLAUDE.md ([@claudem]) for model
selection rationale. All processing stays on the user's machine, per the
[Local-First Privacy](../decisions/local-first) decision: no data leaves the
computer.

## Configuration

Copy `.env.example` ([@env-example]) to `.env` and customize:

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_TEMPERATURE=0.2
OLLAMA_MAX_TOKENS=256
OLLAMA_CONTEXT_SIZE=512
OLLAMA_KEEP_ALIVE=-1

DEFAULT_SEARCH_FOLDERS=C:\Users\YourName\Desktop,C:\Users\YourName\Downloads
```

Only these variables are actually read by the code (everything else in
`.env.example` — `OLLAMA_MODEL`, `OLLAMA_VISION_MODEL`, `OLLAMA_FAST_MODEL`,
`OLLAMA_TIMEOUT`, `OLLAMA_GPU_LAYERS`, `OLLAMA_NUM_THREADS`, `MAX_WORKERS`,
`BACKEND_PORT`, `LOG_LEVEL`, `LOG_FILE` — is ignored):

- `OLLAMA_HOST` — Ollama instance URL (default `http://localhost:11434`).
- `OLLAMA_TEMPERATURE` — sampling temperature (code default `0.2`).
- `OLLAMA_MAX_TOKENS` — max completion tokens (code default `256`).
- `OLLAMA_CONTEXT_SIZE` — context window size (code default `512`).
- `OLLAMA_KEEP_ALIVE` — `-1` keeps model loaded forever, `0` unloads
  immediately, `"5m"` keeps for 5 minutes (code default `"5m"`).
- `DEFAULT_SEARCH_FOLDERS` — comma-separated list of default search
  directories, read by the frontend search panel.
- `USERNAME` — read by the frontend search panel to build the fallback
  Desktop/Downloads paths when `DEFAULT_SEARCH_FOLDERS` is unset. This is a
  system environment variable, not a `.env` setting.

The backend binds to `127.0.0.1:8000` hardcoded in `backend/main.py`; the
frontend hardcodes `http://localhost:8000`. Log file path and level are
hardcoded in `backend/utils/logging_setup.py` (`finding_excellence.log`,
`INFO`).

Never commit `.env` — it contains local paths and is machine-specific.

## Running the Application

### Start Both Services

Run `start.bat` ([@start-bat]) to launch the backend and desktop frontend:

```cmd
start.bat
```

This starts the backend on port 8000 and then launches the desktop UI.

### Run Separately

```cmd
# Terminal 1 — Backend
.venv\Scripts\activate.bat
python backend\main.py

# Terminal 2 — Desktop frontend
.venv\Scripts\python.exe frontend_desktop\main.py
```

The frontend checks backend health on startup. If the backend is offline,
the frontend still works for local file search (no API needed).

### Stop

Run `stop.bat` ([@stop-bat]) to terminate all running services:

```cmd
stop.bat
```

## Verification

- Backend API docs: http://localhost:8000/docs (see [API Endpoints](../reference/api-endpoints) for the exact contracts)
- Health check: http://localhost:8000/health
- Backend log: `finding_excellence.log`
- Desktop log: `finding_excellence_desktop.log`

## Troubleshooting

**Backend won't start:**

```cmd
python --version              # Must be 3.12+
netstat -ano | findstr 8000   # Check port 8000 is free
type finding_excellence.log   # Check logs
```

**Frontend shows "Backend Offline":**

- Ensure backend started first.
- Check http://localhost:8000/health.
- The frontend hardcodes port 8000, so there is no `BACKEND_PORT` to verify.

**Ollama connection issues:**

```cmd
ollama list                    # Check models installed
ollama serve                   # Start Ollama if not running as service
```

**UI freezes or doesn't appear:**

- Check `finding_excellence_desktop.log` for errors.
- Ensure CustomTkinter is installed: `pip list | findstr customtkinter`.
- Run frontend alone: `.venv\Scripts\python.exe frontend_desktop\main.py`.

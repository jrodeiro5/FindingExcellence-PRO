---
title: Frontend Desktop
topics: [architecture, frontend]
sources:
  - {id: frontend-main, type: file, path: frontend_desktop/main.py}
  - {id: main-window, type: file, path: frontend_desktop/ui/main_window.py}
  - {id: api-client, type: file, path: frontend_desktop/api_client.py}
  - {id: branding, type: file, path: frontend_desktop/branding.py}
  - {id: search-panel, type: file, path: frontend_desktop/ui/search_panel.py}
  - {id: analysis-panel, type: file, path: frontend_desktop/ui/analysis_panel.py}
  - {id: export-manager, type: file, path: backend/utils/export.py}
  - {id: results-panel, type: file, path: frontend_desktop/ui/results_panel.py}
  - {id: treeview-results, type: file, path: frontend_desktop/ui/treeview_results.py}
  - {id: interactive-results, type: file, path: frontend_desktop/ui/interactive_results.py}
  - {id: organizer-panel, type: file, path: frontend_desktop/ui/organizer_panel.py}
  - {id: file-organizer, type: file, path: backend/core/file_organizer.py}
  - {id: analysis-results-panel, type: file, path: frontend_desktop/ui/analysis_results_panel.py}
---

# Frontend Desktop

The desktop frontend is a CustomTkinter application that provides the user
interface for FindingExcellence PRO. It runs as a separate process from the
backend and communicates over HTTP for AI features.

## Architecture

The frontend has one execution path for file search:

1. **Local file search** — runs entirely within the desktop process via
   `frontend_desktop/core/file_search.py`. No backend required. This path
   uses `os.scandir()` with regex keyword matching and SQLite caching,
   importing the same `OptimizedFileSearch` from the backend. The backend's
   search endpoints (filename, content, natural-language) are **not** called
   by the desktop; natural-language search is backend-only.

The file organizer also runs entirely locally (see the File Organizer section below).

The frontend uses the backend only for AI features: document analysis
(`analyze_file`, `analyze_batch`) and a startup health check. The backend
itself is described in [Backend Server](backend), the AI features it calls
are documented in [AI Integration](ai-integration), and [Search Subsystem](search)
documents the search internals the desktop calls.

The frontend checks backend health on startup via `BackendClient.health_check()`
and degrades gracefully if the backend is offline — file search still works
without it.

## UI Structure

The main window ([@main-window]) is `ExcelFinderApp`, a `ctk.CTk` subclass
with a tabbed interface:

- **File Search tab** — `SearchPanel` ([@search-panel]) handles keyword entry,
  folder selection, date range and file-size filters, exclude keywords, file
  type filters, and search/cancel buttons.
- **AI Analysis tab** — `AnalysisPanel` ([@analysis-panel]) handles file upload,
  analysis type selection, and progress indication. Results display through
  `AnalysisResultsPanel` ([@analysis-results-panel]).
- **File Organizer tab** — `OrganizerPanel` ([@organizer-panel]) for file
  organization tasks.
- **Results** — `TreeviewResultsPanel` ([@treeview-results]) displays search
  results (and is reused for organizer results). `ResultsPanel`
  ([@results-panel]) is imported by `main_window.py` but never instantiated,
  and `InteractiveResultsPanel` ([@interactive-results]) is never imported —
  both are dead code kept in the tree.

The window is 900x700 pixels with an Ayesa branding header. The color scheme
and fonts come from `branding.COLORS` and `branding.FONTS` ([@branding]).

## File Organizer

The File Organizer tab ([@organizer-panel]) organizes a folder of files into
thematic groups using content-based clustering. It runs entirely in the desktop
process — `main_window.py` calls `backend/core/file_organizer.py`
([@file-organizer]) directly, with no backend HTTP call.

The flow:

1. `discover_files()` — scans the folder's first level (non-recursive) for
   supported extensions: `.pdf`, `.xlsx`, `.xls`, `.xlsm`, `.docx`, `.txt`,
   `.csv`, `.md`. Media, archives, and PowerPoint files are skipped.
2. `extract_all_texts()` — extracts text via `FileTextExtractor` (PDF, Excel,
   Word, and plain text). Files with at most 50 characters of extracted
   text are recorded as errors.
3. `cluster_files()` — TF-IDF vectorization (max 500 features, language-specific
   stopwords, `min_df` 1 or 2 depending on corpus size), TruncatedSVD
   dimensionality reduction (max 50 components), then KMeans clustering
   (`random_state=42`). The cluster count is clamped to 2–20 and reduced to
   the number of usable files when fewer files than clusters exist.
4. `get_results()` — returns one dict per file with `filename`, `original_path`,
   `cluster_id`, `cluster_name`, and `top_terms`. Files that failed extraction
   get `cluster_id` -1 and the name `_sin_clasificar`. Cluster names come from
   the top 3 average-TF-IDF terms per cluster, with stopwords, numeric-only,
   and short terms filtered out.

The organizer supports Spanish and English stopwords (`language` parameter,
default `spanish`). Results display through the same `TreeviewResultsPanel`
as search results (`result_type="organizer"`). The clustering step is
CPU-bound and runs in `self.organizer_thread`; like the analysis thread it
has no cancellation support.

## Export Results

Search results can be exported to CSV or Excel from the results UI. The
treeview results panel ([@treeview-results]) exposes an export button and a
format menu; CSV export is built in, while Excel export requires the `openpyxl`
optional dependency and falls back to CSV when it is not installed. Export
writes the filtered results when a quick filter is active, otherwise all
results, to a timestamped file. The UI writes the file itself (`csv` /
`openpyxl`); the backend `ExportManager` ([@export-manager]) exists but is
dead code — nothing calls it.

## Threading Model

All UI work runs on the main thread. Long-running operations (file search,
AI analysis, file organization) run in background `threading.Thread` instances.
UI updates from background threads use `self.after(0, callback)` to schedule
updates on the main thread. Direct widget access from background threads
causes crashes.

Three thread types exist:

- `self.search_thread` — local filename search.
- `self.analysis_thread` — AI document analysis.
- `self.organizer_thread` — file organization operations.

Only the search thread uses `self.cancel_event` (shared with the local `FileSearch` instance) to support cancellation; the analysis and organizer threads run without cancellation.

## API Client

`BackendClient` ([@api-client]) wraps `requests.Session`. Only three methods
are actually called by the UI:

- `health_check()` — verifies backend is reachable (used on startup and
  before analysis).
- `analyze_file()` — uploads and analyzes a single file (180s timeout).
- `analyze_batch()` — uploads and analyzes 2-100 files (360s timeout).

The remaining methods are dead code — defined but never called by the UI, and
some call endpoints the backend does not implement:

- `search_files_async()` / `get_search_progress()` — call
  `/api/search/filename/async` and `/api/search/progress/{id}`, which do not
  exist in the backend.
- `get_search_history()`, `rerun_search()`, `delete_search_history()`,
  `add_to_search_history()` — unused by the UI.
- `upload_and_analyze()` — legacy wrapper that redirects to `analyze_file()`;
  unused by the UI.

Error responses from the backend include `detail` fields; the client's
`_parse_error_response()` maps `error_code` fields to user-friendly messages,
but the backend does not currently return `error_code` — it returns `detail`
via `HTTPException`.

## Entry Point

`frontend_desktop/main.py` ([@frontend-main]) is the desktop entry point.
It loads `.env` via `python-dotenv`, creates the `ExcelFinderApp`, and calls
`mainloop()`. Import errors exit with a message directing the user to install
dependencies (`pip install -r requirements.txt`).

## Configuration

The frontend hardcodes `http://localhost:8000` in `main_window.py` and
`BackendClient`'s default. It loads `.env` via `python-dotenv` and reads
`DEFAULT_SEARCH_FOLDERS` (and `USERNAME` for the fallback Desktop/Downloads
paths) in the search panel. `OLLAMA_HOST` and `BACKEND_PORT` are ignored by
the desktop (the backend binds to port 8000 hardcoded in `backend/main.py`).

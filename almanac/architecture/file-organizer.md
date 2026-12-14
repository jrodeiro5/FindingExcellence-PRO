---
title: File Organizer
topics: [architecture, frontend]
sources:
  - {id: file-organizer, type: file, path: backend/core/file_organizer.py}
  - {id: organizer-panel, type: file, path: frontend_desktop/ui/organizer_panel.py}
  - {id: main-window, type: file, path: frontend_desktop/ui/main_window.py}
  - {id: treeview-results, type: file, path: frontend_desktop/ui/treeview_results.py}
---

# File Organizer

The File Organizer is a frontend-local subsystem that groups a folder of files
into thematic clusters using content-based TF-IDF + KMeans clustering. It is
the one frontend feature that is not a search or an AI call: it reads files
directly, vectorizes their text, and clusters them in the desktop process,
with no backend HTTP request. The backend `backend/core/file_organizer.py`
module is imported and called by `main_window.py` ([@main-window]), not served
over HTTP.

## Ownership and boundary

- **Owner**: the desktop frontend. `OrganizerPanel` ([@organizer-panel]) is
  the UI surface; `FileOrganizer` ([@file-organizer]) is the engine.
- **Input**: a folder path, a cluster count (2–20, slider default 10), and a
  language (`spanish` default, `english` supported).
- **Output**: one dict per file with `filename`, `original_path`,
  `cluster_id`, `cluster_name`, and `top_terms`. Results display through the
  same `TreeviewResultsPanel` ([@treeview-results]) used for search results,
  with `result_type="organizer"`.
- **Dependencies**: scikit-learn (`TfidfVectorizer`, `TruncatedSVD`,
  `KMeans`), pandas/numpy, and the file-type handlers (`PDFProcessor`,
  `ExcelHandler`, `WordHandler`, plain-text readers).

## Flow

1. `discover_files()` — scans the folder's first level (non-recursive) for
   supported extensions: `.pdf`, `.xlsx`, `.xls`, `.xlsm`, `.docx`, `.txt`,
   `.csv`, `.md`. Media, archives, and PowerPoint files are skipped.
2. `extract_all_texts()` — extracts text via `FileTextExtractor` (PDF, Excel,
   Word, and plain text). Files with at most 50 characters of extracted text
   are recorded as errors.
3. `cluster_files()` — TF-IDF vectorization (max 500 features, language-specific
   stopwords, `min_df` 1 or 2 depending on corpus size, `max_df` 0.8),
   TruncatedSVD dimensionality reduction (max 50 components), then KMeans
   clustering (`random_state=42`, `n_init=10`). The cluster count is clamped
   to 2–20 by the slider and reduced to the number of usable files when fewer
   files than clusters exist.
4. `get_results()` — returns one dict per file. Files that failed extraction
   get `cluster_id` -1 and the name `_sin_clasificar`. Cluster names come from
   the top 3 average-TF-IDF terms per cluster, with stopwords, numeric-only,
   and short terms (<= 2 chars) filtered out.

The cluster-name generation computes average TF-IDF in the original vectorized
space, not the SVD-reduced space — the SVD is used only for clustering
stability. A comment in the code records that an earlier version mapped SVD
component indices to TF-IDF vocabulary, producing random cluster names.

## Failure modes

- `discover_files()` raises `ValueError` if the folder does not exist.
- Files with no extractable text (or <= 50 chars) are recorded in `errors`
  and returned with `cluster_id` -1 rather than being dropped.
- `cluster_files()` returns `False` (and the organizer aborts) if clustering
  raises — e.g. too few documents or an empty TF-IDF matrix.
- The main window aborts with an error status when zero files are discovered
  or zero files yield extractable text, and shows the clustering failure
  message otherwise.

## Threading

The clustering step is CPU-bound and runs in `self.organizer_thread`
([@main-window]), with no cancellation support — like the analysis thread, it
runs to completion. UI updates from the thread use `self.after(0, callback)`.

## Related

The organizer is a frontend feature; the desktop shell is described in
[Frontend Desktop](frontend), and the results panel it reuses is documented
there too. The backend search subsystem it shares file handlers with is
covered in [Search Subsystem](search).

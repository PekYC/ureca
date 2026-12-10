# URECA Project — Agent Guide & Persistent Status

## Project Brief
Undergraduate research project (URECA) developing an automated **near-duplicate plagiarism detector for Chen's notation Entity-Relationship Diagrams (ERDs)** exported from Draw.io (`.xml` sources paired with rendered `.png` images).

Detection approaches in this repository:
1. **Graph / Structural XML Pipeline (`graphs/`)**: Parses `.xml` ERDs into undirected NetworkX `MultiGraph`s, vectorizes graph structure, and computes cosine similarity.
2. **Perceptual Hashing (`phash/`)**: Hashes `.png` renders into a FAISS index.
3. **Vision Transformer Embeddings (`vit/`)**: Extracts `timm`/PyTorch visual embeddings from `.png` renders into a FAISS index.
4. **SIFT (`sift/`)**: Experimental keypoint-based image matching.

---

## Agent Rules & Persistence Policy
- **Python environment**: Always run Python via `.\.env\Scripts\python.exe` in PowerShell; never install packages globally. Start each terminal session by checking/activating the venv (`.\.env\Scripts\Activate.ps1` or verifying `.\.env\Scripts\python.exe`).
- **No Git / version control**: Do **not** execute any Git commands (`git add`, `git commit`, `git checkout`, `git status`, etc.). Do not manage version control or staging—leave tracking entirely to the user.
- **Human-only status file**: Do **not** read or edit `current_status.txt`.
- **Agent status log**: Maintain progress exclusively in the **Agent Status & Experiment Log** section below. Auto-update it after major milestones and **keep the log as concise as possible** (rule files have a 24 KB limit).

---

## Dataset & Naming Conventions
- **Submission filename format**: `<user_id>-<attempt_id>-48.<ext>` (e.g., `15-7-48.xml`, `15-7-48.png`)
  - `<user_id>`: Numeric student ID.
  - `<attempt_id>`: Numeric attempt number (**always compare as an integer**).
  - `48`: Constant trailing ID (irrelevant).
- **File pairs**: Draw.io files are stored with the `.xml` extension (identical XML format) alongside rendered `.png` files.
- **Ground-truth file (`plagiarisms.txt`)**: Comma-separated filename pairs, one per line (e.g., `71-4-48.png, 78-7-48.png`).

### Data Directories
| Path | Contents | Notes |
| :--- | :--- | :--- |
| `data/Lab 3 Final/` | 273 `.xml` + 273 `.png` + `plagiarisms.txt` (2 pairs) | **Primary dataset**: latest attempt per user. |
| `data/experiments/` | 11 scratch `.xml` files + `Figure_1.png` | Small sample diagrams for parser/graph testing. |

---

## Repository Structure
- **`graphs/`**: XML-to-graph parsing & Exas vectorization (`utils.py`), pairwise/shortlist similarity scripts (`direct_comparer.py`, `find_similar.py`, `find_similar_shortlist.py`, `find_similar_shortlist_group.py`), visualization helpers (`visualise_xml.py`, `visualise_all_xml.py`, `visualise_and_compare_xml.py`, `visualise_xml_wo_merge.py`, `visualise_all_xml_wo_merge.py`), and debug/scratch scripts (`temp2.py`, `troubleshooter.py`, `try.py`).
- **`phash/`**: Perceptual-hash FAISS indexing (`initiate.py`), threshold evaluation (`generate_report.py`), duplicate check (`check_dup.py`), `utils.py`, `temp.py`, `faiss_index_256`, `index_metadata.json`.
- **`vit/`**: ViT embedding FAISS indexing (`initiate.py`), threshold evaluation (`generate_report.py`), duplicate check (`check_dup.py`), `model.py`, `utils.py`, `temp.py`, `faiss_index`, `index_metadata.json`.
- **`sift/`**: Experimental SIFT matching (`test.py`, `test.png`).
- **`benchmark_graphs/`**: Saved evaluation plots (`phash.png`, `vit.png`).
- **`.env/`**: Local Python virtual environment (`.\.env\Scripts\python.exe`).

---

## Agent Status & Experiment Log
> Auto-updated after major milestones. Keep entries crisp and concise.

**Last Updated:** 2026-12-10

### Current State
- Primary dataset at `data/Lab 3 Final/` (273 `.xml` + 273 `.png`, 3 pairs in `plagiarisms.txt`). Note: `365-2-48.xml` and `371-7-48.xml` were trimmed to keep only `Page-3` (`pages="1"`) since `365-2` is a plagiarism of `371-7`; multi-page splitting is deferred to future work.
- **XML-to-graph parser (`graphs/utils.py`) completed**:
  - Classifies `Entity`, `Weak Entity`, `Relationship`, `Weak Relationship` (`double=1`), `Attribute`, `Subclass`, `Text`.
  - Edges returned as dicts `{"src", "tgt", "cardinality", "label"}` (`"=1"` curved/halfCircle/arc, `"01"` pointed arrow, `"m"` plain line); `edgeLabel` child cells excluded from `nodes` and attached to parent edges. All `graphs/` callers updated.
  - Walks `parent` chain for absolute `(x, y)` coordinates and excludes `style="group"` containers.
  - Resolves floating makeshift constraint markers (`shape=stencil(`, `shape=requiredInterface`, `shape=image`, tiny `<=40x40` unlabeled shapes) by dropping them from `nodes` and upgrading/merging nearest/attached edges to `"=1"` (0 `Unknown` nodes across all 273 XMLs).
  - Known edge case: `253-4-48.xml` uses comb/bus-style trunk lines for attributes (dangling branch edges touch the trunk edge rather than the entity).
- `phash/` and `vit/` scripts still reference old paths (`data/full_data_final`).

### Milestones
- **2026-12-03**: Prepared `data/Lab 3 Final/` (273 `.xml`/`.png` pairs), configured `AGENTS.md`, and consolidated `graphs/xml_to_graph.py` + `graphs/vectoriser.py` into `graphs/utils.py`.
- **2026-12-04 – 2026-12-08**: Completed `parse_drawio_xml` improvements (weak relationships, `=1`/`01`/`m` cardinalities, edge dict format with `label`, parent-chain absolute positioning + group removal, floating constraint marker resolution); added type-colouring and side-by-side `.png` visualisation scripts (`visualise_xml_wo_merge.py`, `visualise_all_xml_wo_merge.py`, `temp2.py`); trimmed `365-2-48.xml` and `371-7-48.xml` to `Page-3`.
- **2026-12-10**: Switched all `graphs/` scripts from `nx.DiGraph` to undirected `nx.MultiGraph` (preserving parallel edges for recursive relationships) and updated `convert_to_vector` in `graphs/utils.py` to use undirected degree and sorted endpoint type pairs.

### Experiments (Succeeded / Failed)
- **2026-12-08**: Full-dataset parse audit on `data/Lab 3 Final/` — 273/273 XMLs parsed cleanly with 0 remaining `Unknown` nodes.

### Next Steps
- **Implement graph-to-1D-tokenization algorithm** (agreed design, awaiting user's Euclidean subtree normalization details):
  - Output **two equal-length 1D arrays**:
    1. **Structural array**: pure, modifier-free blocks (`Entity`, `Attr`, …, `Rel`, …, `Entity_End`) so Longest Common Substring (LCS) is never broken by omitted/changed modifiers; treat `Subclass` (`ISA`) the same as `Rel`.
    2. **Modifier array**: aligned 1-to-1 by index with the structural array, storing each token's modifiers (`Weak`, cardinality, etc.).
  - **Canonical entity ordering**: start with the entity having the longest token block, then greedily pick the next most similar remaining entity via **Euclidean subtree normalization** (spec to be provided by user).
  - **Final similarity comparison**: to be decided after tokenization and ordering are implemented.

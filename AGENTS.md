# URECA Project — Agent Guide & Persistent Status

## Project Brief
Undergraduate research project (URECA) developing an automated **near-duplicate plagiarism detector for Chen's notation Entity-Relationship Diagrams (ERDs)** exported from Draw.io (`.xml` sources paired with rendered `.png` images).

Detection approaches in this repository:
1. **Graph / Structural XML Pipeline (`graphs/`)**: Parses `.xml` ERDs into NetworkX `DiGraph`s, vectorizes graph structure, and computes cosine similarity.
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
- **`graphs/`**: XML-to-graph parsing & Exas vectorization (`utils.py`), pairwise/shortlist similarity scripts (`direct_comparer.py`, `find_similar.py`, `find_similar_shortlist.py`, `find_similar_shortlist_group.py`), and visualization helpers (`visualise_xml.py`, `visualise_all_xml.py`, `visualise_and_compare_xml.py`).
- **`phash/`**: Perceptual-hash FAISS indexing (`initiate.py`), threshold evaluation (`generate_report.py`), duplicate check (`check_dup.py`), `utils.py`, `temp.py`, `faiss_index_256`, `index_metadata.json`.
- **`vit/`**: ViT embedding FAISS indexing (`initiate.py`), threshold evaluation (`generate_report.py`), duplicate check (`check_dup.py`), `model.py`, `utils.py`, `temp.py`, `faiss_index`, `index_metadata.json`.
- **`sift/`**: Experimental SIFT matching (`test.py`, `test.png`).
- **`benchmark_graphs/`**: Saved evaluation plots (`phash.png`, `vit.png`).
- **`.env/`**: Local Python virtual environment (`.\.env\Scripts\python.exe`).

---

## Agent Status & Experiment Log
> Auto-updated after major milestones. Keep entries crisp and concise.

**Last Updated:** 2026-12-03

### Current State
- Primary dataset ready at `data/Lab 3 Final/` (273 `.xml` + 273 `.png`, 2 pairs in `plagiarisms.txt`).
- `graphs/` pipeline consolidated into `graphs/utils.py` and pointed at `data/Lab 3 Final/` / `data/experiments/`.
- `phash/` and `vit/` scripts still reference old paths (`data/full_data_final`) and have not yet been pointed at `data/Lab 3 Final/`.

### Milestones
- **2026-12-03**: Prepared `data/Lab 3 Final/` (273 `.xml`/`.png` pairs), configured `AGENTS.md`, and consolidated `graphs/xml_to_graph.py` + `graphs/vectoriser.py` into `graphs/utils.py`.

### Experiments (Succeeded / Failed)
- *(None logged yet.)*

### Next Steps
- Await user direction (e.g., repointing scripts to `data/Lab 3 Final/`, expanding `plagiarisms.txt`, or running benchmarks).

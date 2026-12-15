# URECA Project — Agent Guide & Persistent Status

## Project Brief
Undergraduate research project (URECA) developing an automated **near-duplicate plagiarism detector for Chen's notation Entity-Relationship Diagrams (ERDs)** exported from Draw.io (`.xml` sources paired with rendered `.png` images).

Detection approaches in this repository:
1. **Graph / Structural XML Pipeline (`graphs/`)**: Parses `.xml` ERDs into undirected NetworkX `MultiGraph`s, vectorizes graph structure, and computes cosine similarity.
2. **Perceptual Hashing (`phash/`)**: Hashes `.png` renders into a FAISS index.
3. **Vision Transformer Embeddings (`vit/`)**: Extracts `timm` or HuggingFace `transformers` visual embeddings on CUDA from `.png` renders into a per-model FAISS index.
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
| `data/Lab 3 Final/` | 272 `.xml` + 272 `.png` + `plagiarisms.txt` (3 pairs) | **Base dataset**: latest attempt per user. |
| `data/Lab 3 Augmented/` | 297 `.xml` + 297 `.png` + `plagiarisms.txt` (28 pairs) + `augmentation_manifest.json` | **Augmented benchmark**: `Lab 3 Final` + 25 synthetic plagiarisms (10 Tier 1 `*-01`, 5 Tier 2 `*-02`, 10 Tier 3 `*-03`). |
| `data/experiments/` | 11 scratch `.xml` files + `Figure_1.png` | Small sample diagrams for parser/graph testing. |

---

## Repository Structure
- **`graphs/`**: Package (`__init__.py` + `.env/Lib/site-packages/ureca.pth`) containing XML parsing, Exas vectorisation, tokenisation, ESN, and GST (`utils.py`), Exas scripts (`exas_vector/`), Token+ESN+GST scripts (`tokens/` including `generate_report.py`), visualization helpers (`visualise_*.py`), and debug/audit scripts (`auditor.py`, `temp.py`, `temp2.py`, `troubleshooter.py`).
- **`phash/`**: Perceptual-hash FAISS indexing (`initiate.py`), cached threshold evaluation with inverted `120 → 0` x-axis (`generate_report.py`), duplicate check (`check_dup.py`), `utils.py`, `faiss_index_256`, `index_metadata.json`.
- **`vit/`**: Unified multi-backbone package (`__init__.py`, `models.py` registry, `utils.py` supporting `timm` + HuggingFace `transformers` on CUDA, `initiate.py`, `generate_report.py` evaluating raw & runtime mean-centered in one pass, `check_dup.py`, `indices/<model>/` storing one raw `faiss_index` + `index_metadata.json` per backbone).
- **`sift/`**: Experimental SIFT matching (`test.py`, `test.png`).
- **`generate_augmented.py`**: Reproducible Tier 1/2/3 synthetic plagiarism XML generator (rendered via Draw.io Desktop CLI).
- **`benchmark_graphs/`**: Saved evaluation plots (`phash.png`, `vit.png`, `tokens.png`, plus `Lab 3 Augmented/`).
- **`.env/`**: Local Python virtual environment with CUDA PyTorch + `transformers` (`.\.env\Scripts\python.exe`).

---

## Agent Status & Experiment Log
> Auto-updated after major milestones. Keep entries crisp and concise.

**Last Updated:** 2026-12-15

### Current State
- **Datasets**: `data/Lab 3 Final/` (272 submissions, 3 real GT pairs; `365-2` & `371-7` trimmed to `Page-3`) and `data/Lab 3 Augmented/` (297 submissions, 28 GT pairs: 3 real + 10 Tier 1 cosmetic `*-01` + 5 Tier 2 layout-shift `*-02` manually refined by user + 10 Tier 3 minor structural `*-03`).
- **XML-to-graph parser (`graphs/utils.py`) completed**:
  - Classifies `Entity`, `Weak Entity`, `Relationship`, `Weak Relationship` (`double=1`), `Attribute`, `Subclass`, `Text`; `findIntended()` snap threshold set to `20.0` px to handle `halfCircle` `sourcePerimeterSpacing`.
  - Edges returned as dicts `{"src", "tgt", "cardinality", "label"}` (`"=1"`, `"01"`, `"m"`); `edgeLabel` cells attached to parent edges; walks `parent` chain for absolute `(x, y)` and excludes `style="group"`; resolves floating makeshift constraint markers (0 `Unknown` nodes).
  - Known edge case: `253-4-48.xml` uses comb/bus-style trunk lines for attributes.
- **ViT pipeline (`vit/`)**: Unified CUDA-accelerated package (`RTX 4060`, `bfloat16` autocast) with `MODEL_REGISTRY` supporting `timm` (`radio`, `dinov2`) and HuggingFace `transformers` (`dit`). Each model stores one raw L2-normalized `faiss_index` in `vit/indices/<model>/`; mean-centering is computed on the fly at runtime in `generate_report.py` and `check_dup.py`.
- **`phash/` & `vit/` & `graphs/tokens/`**: All updated to evaluate on `data/Lab 3 Augmented/` and output plots to `benchmark_graphs/Lab 3 Augmented/`.

### Milestones
- **2026-12-03**: Prepared `data/Lab 3 Final/`, configured `AGENTS.md`, and consolidated `graphs/utils.py`.
- **2026-12-04 – 2026-12-08**: Completed `parse_drawio_xml` improvements (weak relationships, cardinalities, edge dicts, absolute positioning, constraint markers); added side-by-side visualisation scripts; trimmed `365-2` and `371-7` to `Page-3`.
- **2026-12-10**: Switched `graphs/` to undirected `nx.MultiGraph`, updated Exas `convert_to_vector`, and implemented `tokenise()` + `euclidean_subtree_normalization()`.
- **2026-12-11**: Finalized `greedy_string_tiling()`, packaged `graphs/` (`exas_vector/`, `tokens/` + `ureca.pth`), and added `find_similarT*.py` + `graphs/tokens/generate_report.py`.
- **2026-12-14**: Installed CUDA PyTorch in `.env`, cached embeddings/hashes in `vit/` & `phash/` `generate_report.py` (with inverted `120 → 0` x-axis for `phash`), built `generate_augmented.py` + `data/Lab 3 Augmented/` (25 synthetic pairs rendered via Draw.io Desktop CLI), and bumped `findIntended` threshold to `20.0` px (fixing `104-4-02.xml`).
- **2026-12-15**: Refactored `vit/` into unified multi-backbone architecture (`models.py`, `utils.py`, `initiate.py`, `generate_report.py`, `check_dup.py`, `indices/<model>/`) with both `timm` and HuggingFace `transformers` backends, evaluating raw and runtime mean-centered embeddings in one pass.

### Experiments (Succeeded / Failed)
- **2026-12-08**: Full parse audit on `data/Lab 3 Final/` — 0 `Unknown` nodes across all XMLs.
- **2026-12-11**: `Lab 3 Final` Token + ESN + GST (`MTM=3`, structure-only) — GT scores `1.0000`, `1.0000`, `0.9107`; high FP (`373` at `1.00`) due to canonical Lab 3 schema.
- **2026-12-14 – 2026-12-15 (`data/Lab 3 Augmented/`, 28 GT pairs, plots in `benchmark_graphs/Lab 3 Augmented/`)**:
  - **pHash (`dhash 16×16`)**: Best F1 ≈ **`0.86`** (`P=1.00, R=0.75` at Hamming `40`–`50`) — strong on Tier 1/3 layout-preserving copies, misses Tier 2 layout shifts.
  - **ViT `dinov2` (`vit_base_patch14_dinov2.lvd142m`)**: Raw Best F1 = **`0.7391`** (`P=0.9444, R=0.6071, TP=17, FP=1` at `0.985`); Centered Best F1 = `0.5957` (`0.850`).
  - **ViT `radio` (`vit_base_patch16_radio_v3.c_radio`)**: Centered Best F1 = **`0.4865`** (`P=1.00, R=0.3214, TP=9, FP=0` at `0.775`); Raw Best F1 = `0.3529` (`0.980`).
  - **ViT `dit` (`microsoft/dit-base`, HF `transformers`, mean-pooled)**: Raw Best F1 = **`0.2268`** (`0.990`, `TP=11, FP=58`); Centered Best F1 = `0.1765` (`0.925`).
  - **Tokens (`Token + ESN + GST`, structure-only)**: High Recall (`0.93` at `0.90`, `1.00` on Tier 1 & Tier 2), low standalone F1 (`~0.06` at `1.00`) due to canonical-schema FPs.

### Next Steps
- **Continue ViT backbone experiments** via `vit/models.py` (e.g., `dinov2_large`, `clip`, `siglip`, `convnext`) and explore **hybrid/ensemble scoring** combining visual (`phash`/`dinov2`) with structural (`tokens`) signals.
- *Deferred fine-tuning*: Tokenisation tweaks (dropping/down-weighting attributes, incorporating `detail_arr` weak/cardinality weights); optionally clean up legacy `vit/radio/` and `vit/dinov2/` folders.

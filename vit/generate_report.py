r"""
Evaluate a registered ViT model's FAISS index across thresholds for BOTH
uncentered (raw) and mean-centered embeddings in one fast pass (reading vectors
directly from the saved FAISS index with zero GPU re-extraction).

Usage:
    .\.env\Scripts\python.exe vit\generate_report.py --model dinov2
    .\.env\Scripts\python.exe vit\generate_report.py --model radio --mode both --no-show
"""

import argparse
import json
import os

import faiss
import matplotlib.pyplot as plt
import numpy as np

from vit.models import MODEL_REGISTRY
from vit.utils import get_index_dir


def load_gt(filepath: str) -> set[tuple[str, str]]:
    gt = set()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(",")]
            gt.add(tuple(sorted(parts)))
    return gt


def evaluate_embeddings(
    X: np.ndarray,
    image_filenames: list[str],
    gt: set[tuple[str, str]],
    thresholds: list[float],
    label: str,
) -> dict:
    sim = X @ X.T
    results = {}
    best_f1 = (-1.0, None)

    print(f"\n=== {label} ===")
    print(f"{'Threshold':<10} | {'Precision':<10} | {'Recall':<10} | {'F1':<10} | {'TP':<4} | {'FP':<6} | {'FN':<4}")
    print("-" * 72)

    for thresh in thresholds:
        rows, cols = np.where(np.triu(sim >= thresh, k=1))
        predicted_pairs = {
            tuple(sorted((image_filenames[r], image_filenames[c])))
            for r, c in zip(rows, cols)
        }

        tp = len(predicted_pairs.intersection(gt))
        fp = len(predicted_pairs - gt)
        fn = len(gt - predicted_pairs)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        results[thresh] = {
            "Precision": precision,
            "Recall": recall,
            "F1": f1,
            "TP": tp,
            "FP": fp,
            "FN": fn,
        }
        if f1 > best_f1[0]:
            best_f1 = (f1, thresh)

        print(f"{thresh:<10.3f} | {precision:<10.4f} | {recall:<10.4f} | {f1:<10.4f} | {tp:<4} | {fp:<6} | {fn:<4}")

    bt = best_f1[1]
    b = results[bt]
    print(f"Best F1: {b['F1']:.4f} at thresh={bt:.3f} (P={b['Precision']:.4f}, R={b['Recall']:.4f}, TP={b['TP']}, FP={b['FP']})")
    return results


def plot_results(results: dict, title: str, out_path: str, show: bool = True) -> None:
    keys = sorted(results.keys())
    precision = [results[k]["Precision"] for k in keys]
    recall = [results[k]["Recall"] for k in keys]
    f1 = [results[k]["F1"] for k in keys]

    plt.figure(figsize=(10, 6))
    plt.plot(keys, precision, label="Precision", marker="o", color="#1f77b4", linewidth=2)
    plt.plot(keys, recall, label="Recall", marker="s", color="#ff7f0e", linewidth=2)
    plt.plot(keys, f1, label="F1 Score", marker="^", color="#2ca02c", linewidth=2)

    plt.title(title)
    plt.xlabel("Cosine Similarity Threshold")
    plt.ylabel("Score (0.0 to 1.0)")
    plt.xticks(keys, rotation=45, ha="right")
    plt.ylim(-0.05, 1.05)
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.7)
    plt.tight_layout()

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.savefig(out_path)
    print(f"Saved plot to '{out_path}'.")
    if show:
        plt.show()
    else:
        plt.close()


def main():
    parser = argparse.ArgumentParser(description="Evaluate raw and mean-centered ViT embeddings.")
    parser.add_argument("--model", required=True, choices=list(MODEL_REGISTRY.keys()), help="Model key from vit/models.py")
    parser.add_argument("--data", default="data/Lab 3 Augmented", help="Dataset directory (used for plagiarisms.txt & output subfolder)")
    parser.add_argument("--mode", default="both", choices=["both", "raw", "centered"], help="Which evaluation(s) to run")
    parser.add_argument("--no-show", action="store_true", help="Save PNGs without opening interactive matplotlib windows")
    args = parser.parse_args()

    cfg = MODEL_REGISTRY[args.model]
    index_dir = get_index_dir(args.model)
    index_path = os.path.join(index_dir, "faiss_index")
    metadata_path = os.path.join(index_dir, "index_metadata.json")
    gt_file = os.path.join(args.data, "plagiarisms.txt")
    dataset_name = os.path.basename(os.path.normpath(args.data))
    graph_dir = os.path.join("benchmark_graphs", dataset_name)

    index = faiss.read_index(index_path)
    with open(metadata_path, "r", encoding="utf-8") as f:
        image_filenames = json.load(f)
    gt = load_gt(gt_file)

    X = index.reconstruct_n(0, index.ntotal).astype("float32")
    show = not args.no_show

    if args.mode in ("both", "raw"):
        raw_res = evaluate_embeddings(X, image_filenames, gt, cfg["raw_thresholds"], f"{args.model} (Raw)")
        plot_results(
            raw_res,
            f"Precision, Recall, and F1 Score ({args.model} - Raw)",
            os.path.join(graph_dir, f"vit_{args.model}.png"),
            show=show,
        )

    if args.mode in ("both", "centered"):
        Xc = (X - X.mean(axis=0, keepdims=True)).astype("float32")
        faiss.normalize_L2(Xc)
        cent_res = evaluate_embeddings(Xc, image_filenames, gt, cfg["centered_thresholds"], f"{args.model} (Mean-Centered)")
        plot_results(
            cent_res,
            f"Precision, Recall, and F1 Score ({args.model} - Mean-Centered)",
            os.path.join(graph_dir, f"vit_{args.model}_centered.png"),
            show=show,
        )


if __name__ == "__main__":
    main()

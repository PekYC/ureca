"""
    Evaluate the Tokenisation + ESN + Greedy String Tiling pipeline across
    similarity thresholds and plot Precision, Recall, and F1 Score.
"""

import contextlib
import io
import os
import re
from itertools import combinations

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from graphs.utils import (
    parse_drawio_xml,
    tokenise,
    euclidean_subtree_normalization as esn,
    greedy_string_tiling as gst,
)

DATA_PATH = "data/Lab 3 Final"
GT_FILE = "data/Lab 3 Final/plagiarisms.txt"
OUTPUT_GRAPH = "benchmark_graphs/tokens.png"
MTM = 3
THRESHOLDS = np.round(np.arange(0.90, 1.01, 0.02), 2).tolist()


def load_gt(filepath: str) -> set[tuple[str, str]]:
    """Load ground-truth plagiarism pairs, normalizing extensions to .xml."""
    gt = set()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [
                os.path.splitext(p.strip())[0] + ".xml"
                for p in line.split(",")
            ]
            gt.add(tuple(sorted(parts)))
    return gt


def get_token_sequence(xml_path: str) -> list[str]:
    with contextlib.redirect_stdout(io.StringIO()):
        nodes, edges = parse_drawio_xml(xml_path)

    G = nx.MultiGraph()
    for node_id, data in nodes.items():
        G.add_node(node_id, **data)

    G.add_edges_from(
        (e["src"], e["tgt"], {"cardinality": e["cardinality"], "label": e["label"]})
        for e in edges
    )

    structure_blocks, detail_blocks = tokenise(G)
    sorted_structure, _ = esn(structure_blocks, detail_blocks)
    return [tok for block in sorted_structure for tok in block]


def precompute_pairwise_scores(data_path: str, mtm: int = MTM) -> dict[tuple[str, str], float]:
    """Precompute GST similarity for every unique pair of latest submissions."""
    pattern = re.compile(r"^(\d+)-(\d+)-.*\.xml$")
    latest_attempts = {}
    for file in os.listdir(data_path):
        match = pattern.match(file)
        if not match:
            continue
        user_id = match.group(1)
        attempt = int(match.group(2))
        if user_id not in latest_attempts or attempt > latest_attempts[user_id][0]:
            latest_attempts[user_id] = (attempt, file)

    target_files = sorted(filename for _, filename in latest_attempts.values())
    print(f"Tokenising {len(target_files)} unique final submissions...")

    token_sequences = {
        file: get_token_sequence(os.path.join(data_path, file))
        for file in target_files
    }

    pair_scores = {}
    for file1, file2 in combinations(target_files, 2):
        seq1, seq2 = token_sequences[file1], token_sequences[file2]
        if not seq1 and not seq2:
            score = 0.0
        else:
            _, total_matched = gst(seq1, seq2, MTM=mtm)
            score = (2 * total_matched) / (len(seq1) + len(seq2))
        pair_scores[tuple(sorted((file1, file2)))] = score

    return pair_scores


def evaluate_threshold(
    data_path: str,
    gt_file: str,
    thresholds: list[float],
    mtm: int = MTM,
) -> dict:
    gt = load_gt(gt_file)
    pair_scores = precompute_pairwise_scores(data_path, mtm=mtm)
    results = {}

    print("\nGround-truth pair GST scores:")
    for pair in sorted(gt):
        print(f"  {pair[0]} <-> {pair[1]}: {pair_scores.get(pair, 0.0):.4f}")
    print()

    print(f"{'Threshold':<10} | {'Precision':<10} | {'Recall':<10} | {'TP':<4} | {'FP':<4} | {'FN':<4}")
    print("-" * 65)

    for thresh in thresholds:
        predicted_pairs = {
            pair for pair, score in pair_scores.items() if score >= thresh
        }

        tp = len(predicted_pairs.intersection(gt))
        fp = len(predicted_pairs - gt)
        fn = len(gt - predicted_pairs)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

        results[thresh] = {
            "Precision": precision,
            "Recall": recall,
            "TP": tp,
            "FP": fp,
            "FN": fn,
        }

        print(f"{thresh:<10.2f} | {precision:<10.4f} | {recall:<10.4f} | {tp:<4} | {fp:<4} | {fn:<4}")

    return results


if __name__ == "__main__":
    results = evaluate_threshold(DATA_PATH, GT_FILE, THRESHOLDS, mtm=MTM)

    keys = sorted(results.keys())
    precision = []
    recall = []
    f1 = []

    for k in keys:
        p = results[k]["Precision"]
        r = results[k]["Recall"]

        precision.append(p)
        recall.append(r)
        f1.append(0.0 if (p + r) == 0 else 2 * (p * r) / (p + r))

    # Create the plot (matching phash/vit benchmark graph style)
    plt.figure(figsize=(10, 6))

    plt.plot(keys, precision, label="Precision", marker="o", color="#1f77b4", linewidth=2)
    plt.plot(keys, recall, label="Recall", marker="s", color="#ff7f0e", linewidth=2)
    plt.plot(keys, f1, label="F1 Score", marker="^", color="#2ca02c", linewidth=2)

    plt.title("Precision, Recall, and F1 Score by Threshold (Token + ESN + GST)")
    plt.xlabel("Similarity Threshold")
    plt.ylabel("Score (0.0 to 1.0)")
    plt.xticks(keys)
    plt.ylim(-0.05, 1.05)
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.7)

    os.makedirs(os.path.dirname(OUTPUT_GRAPH), exist_ok=True)
    plt.savefig(OUTPUT_GRAPH)
    plt.show()

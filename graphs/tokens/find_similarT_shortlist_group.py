"""
    Same as find_similarT_shortlist.py, but compares all possible pairs of
    target files using tokenisation + ESN + Greedy String Tiling. (O(n^2))
"""

import os
import re
from itertools import combinations
import networkx as nx
from graphs.utils import (
    parse_drawio_xml,
    tokenise,
    euclidean_subtree_normalization as esn,
    greedy_string_tiling as gst,
)

base_path = "data/Lab 3 Final"
threshold = 0.95
MTM = 3
passed = []


def get_token_sequence(xml_path):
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


def compute_gst_similarity(seq1, seq2, mtm=MTM):
    if not seq1 and not seq2:
        return 0.0
    _, total_matched = gst(seq1, seq2, MTM=mtm)
    return (2 * total_matched) / (len(seq1) + len(seq2))


# 1. Filter for only the latest attempt of each user's submissions
pattern = re.compile(r"^(\d+)-(\d+)-.*\.xml$")
latest_attempts = {}
for file in os.listdir(base_path):
    match = pattern.match(file)
    if not match:
        continue

    user_id = match.group(1)
    attempt = int(match.group(2))

    if user_id not in latest_attempts or attempt > latest_attempts[user_id][0]:
        latest_attempts[user_id] = (attempt, file)

target_files = [filename for attempt, filename in latest_attempts.values()]
print(f"Processing {len(target_files)} unique final submissions...")

# 2. Precompute and store all flattened ESN-sorted token sequences
token_sequences = {}
for file in target_files:
    token_sequences[file] = get_token_sequence(os.path.join(base_path, file))

# 3. Perform exhaustive pairwise comparison
# combinations() ensures we don't compare a file to itself, and prevents duplicate pairs (e.g., A-B and B-A)
for file1, file2 in combinations(target_files, 2):
    similarity_score = compute_gst_similarity(token_sequences[file1], token_sequences[file2])

    if similarity_score > threshold:
        passed.append((file1, file2, similarity_score))

# 4. Sort results by highest similarity score and print
passed = sorted(passed, key=lambda x: x[2], reverse=True)
for diagram in passed:
    print(f"{diagram[0]} & {diagram[1]}: {diagram[2]:.2%}")

"""
    For a given file in "target_file", return the GST token similarity scores
    of all other xml comparisons above a certain threshold. (O(n))
"""

import os
import re
import networkx as nx
from graphs.utils import (
    parse_drawio_xml,
    tokenise,
    euclidean_subtree_normalization as esn,
    greedy_string_tiling as gst,
)

base_path = "data/Lab 3 Final"
target_file = "71-4-48.xml"
threshold = 0.95
MTM = 3
passed = []


def get_token_sequence(xml_path):
    nodes, edges = parse_drawio_xml(xml_path)

    G = nx.MultiGraph()
    for node_id, data in nodes.items():
        G.add_node(node_id, **data)

    for edge in edges:
        u, v = edge["src"], edge["tgt"]
        if u not in nodes:
            print(f"Ghost Node Found! ID {u} is in an edge but missing from nodes.")
        if v not in nodes:
            print(f"Ghost Node Found! ID {v} is in an edge but missing from nodes.")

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


target_tokens = get_token_sequence(os.path.join(base_path, target_file))
print(f"Target tokens ({len(target_tokens)}): {target_tokens}")

# Taking only the last attempt of each user's submissions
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

for file in target_files:
    if file == target_file:
        continue

    compare_tokens = get_token_sequence(os.path.join(base_path, file))
    similarity_score = compute_gst_similarity(target_tokens, compare_tokens)

    if similarity_score > threshold:
        passed.append((file, similarity_score))

passed = sorted(passed, key=lambda x: x[1], reverse=True)
for diagram in passed:
    print(f"{diagram[0]}: {diagram[1]:.2%}")

import networkx as nx
from graphs.utils import (
    parse_drawio_xml,
    tokenise,
    euclidean_subtree_normalization as esn,
    greedy_string_tiling as gst,
)

file_1 = "data/Lab 3 Final/71-4-48.xml"
file_2 = "data/Lab 3 Final/78-7-48.xml"
MTM = 3


def process_file(filepath):
    nodes, edges = parse_drawio_xml(filepath)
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
    assert len(structure_blocks) == len(detail_blocks)

    sorted_structure, sorted_detail = esn(structure_blocks, detail_blocks)
    flat_structure = [tok for block in sorted_structure for tok in block]
    flat_detail = [det for block in sorted_detail for det in block]
    return sorted_structure, flat_structure, flat_detail


blocks_1, struct_1, detail_1 = process_file(file_1)
blocks_2, struct_2, detail_2 = process_file(file_2)

print(f"\n=== {file_1} ({len(blocks_1)} blocks, {len(struct_1)} tokens) ===")
for i, blk in enumerate(blocks_1):
    print(f"  [{i}] {blk}")

print(f"\n=== {file_2} ({len(blocks_2)} blocks, {len(struct_2)} tokens) ===")
for i, blk in enumerate(blocks_2):
    print(f"  [{i}] {blk}")

tiles, total_matched = gst(struct_1, struct_2, MTM=MTM)
gst_sim = (2 * total_matched) / (len(struct_1) + len(struct_2)) if (struct_1 or struct_2) else 0.0

print(f"\n=== GST Comparison (MTM={MTM}) ===")
print(f"Matched tokens: {total_matched} / ({len(struct_1)} + {len(struct_2)}) -> Similarity: {gst_sim:.2%}")
print(f"Matched tiles ({len(tiles)}):")
for idx, (start_a, start_b, length) in enumerate(tiles):
    seg_s = struct_1[start_a : start_a + length]
    seg_da = detail_1[start_a : start_a + length]
    seg_db = detail_2[start_b : start_b + length]
    detail_matches = sum(1 for a, b in zip(seg_da, seg_db) if a == b)
    print(f"  Tile {idx}: A[{start_a}:{start_a + length}] == B[{start_b}:{start_b + length}] (len={length}, detail_exact={detail_matches}/{length})")
    print(f"    Struct:   {seg_s}")
    print(f"    Detail A: {seg_da}")
    print(f"    Detail B: {seg_db}")
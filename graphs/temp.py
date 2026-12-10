import networkx as nx
import numpy as np
from utils import parse_drawio_xml, tokenise, euclidean_subtree_normalization as esn

file = "data/Lab 3 Final/106-4-48.xml"

nodes, edges = parse_drawio_xml(file)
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
# print(structure_blocks)
# print(detail_blocks)

sorted_structure, sorted_detail = esn(structure_blocks, detail_blocks)

print(structure_blocks)
print(sorted_structure)
"""
    Convert an xml file to networkX graph, show connections in terminal and 
    show display in plt.
"""


import networkx as nx
import matplotlib.pyplot as plt
from graphs.utils import parse_drawio_xml, merge_attributes_into_dictionary

nodes, edges = parse_drawio_xml("data/Lab 3 Augmented/104-4-02.xml")
print(f"Extracted {len(nodes)} nodes and {len(edges)} connections.")

print("Merging attributes...")
nodes, edges = merge_attributes_into_dictionary(nodes, edges)

# count = 0
# for id, details in nodes.items():
#     if details["type"] == "Entity":
#         print(f"{id}: {details["label"]}")
#         count += 1
# print(count)

for edge in edges:
    source = edge["src"]
    target = edge["tgt"]

    print(f"[{nodes[source]['label']} -> {nodes[target]['label']}]")

# G = nx.Graph()
# G.add_nodes_from(nodes)
# G.add_edges_from(edges)

# nx.draw_spring(G, with_labels=True)
# plt.show()

# 1. Ensure your edges list contains the EXACT string IDs used in the nodes dict
G = nx.MultiGraph()
for node_id, data in nodes.items():
    # print(f"{data["label"]}, {data["centroid"]}")
    G.add_node(node_id, **data)

for edge in edges:
    u, v = edge["src"], edge["tgt"]
    if u not in nodes:
        print(f"Ghost Node Found! ID {u} is in an edge but missing from nodes.")
    if v not in nodes:
        print(f"Ghost Node Found! ID {v} is in an edge but missing from nodes.")

# Add edges with cardinality and label attributes
G.add_edges_from(
    (e["src"], e["tgt"], {"cardinality": e["cardinality"], "label": e["label"]})
    for e in edges
)

# 2. Extract the exact (x, y) coordinates you calculated in Phase 1
# for node_id, data in G.nodes(data=True):
    # print(data)

pos = {node_id: (data["centroid"][0], data["centroid"][1]) for node_id, data in G.nodes(data=True)}

type_colors = {
    "Entity": "lightblue",
    "Relationship": "lightgreen",
    "Attribute": "lightyellow",
}
node_colors = [
    type_colors.get(data.get("type"), "lightgray")
    for _, data in G.nodes(data=True)
]

# 3. Draw the graph using those fixed positions
plt.figure(figsize=(12, 8))
nx.draw(
    G, 
    pos=pos,                 # Forces nodes into their original Draw.io positions
    with_labels=True, 
    labels={node_id: data.get("label", node_id) for node_id, data in G.nodes(data=True)},
    node_color=node_colors, 
    node_size=800, 
    font_size=8,
    arrows=False,           
    edge_color="black"       # Ensure edges are visible
)

# Optional: Draw the edge attributes (cardinalities and labels)
edge_labels = {}
for u, v, d in G.edges(data=True):
    lbl = f"{d.get('cardinality', '')} ({d['label']})" if d.get("label") else d.get("cardinality", "")
    key = (u, v) if (v, u) not in edge_labels else (v, u)
    edge_labels[key] = f"{edge_labels[key]} | {lbl}" if key in edge_labels else lbl
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7)

# Remember to invert the Y-axis so it matches Draw.io's screen coordinates
plt.gca().invert_yaxis()
plt.show()
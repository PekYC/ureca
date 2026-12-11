"""
    Same as visualise_xml.py, but for all files in a folder.
"""


import os
import networkx as nx
import matplotlib.pyplot as plt
from graphs.utils import parse_drawio_xml, merge_attributes_into_dictionary


INPUT_PATH = "data/Lab 3 Final"

for file in os.listdir(INPUT_PATH):
    if not file.endswith(".xml"):
        print(file)
        continue
    nodes, edges = parse_drawio_xml(os.path.join(INPUT_PATH, file))
    print(f"Extracted {len(nodes)} nodes and {len(edges)} connections.")

    print("Merging attributes...")
    nodes, edges = merge_attributes_into_dictionary(nodes, edges)

    print(nodes)
    print(edges)

    for edge in edges:
        source = edge["src"]
        target = edge["tgt"]

        print(f"[{nodes[source]['label']} -> {nodes[target]['label']}]")

    # 1. Ensure your edges list contains the EXACT string IDs used in the nodes dict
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
    plt.title(file, fontsize=12, fontweight="bold")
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
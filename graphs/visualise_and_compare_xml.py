"""
    Convert 2 xml files to networkX graphs, show connections in terminal and 
    show display in plt, and also compute similarity score.
"""


import networkx as nx
import matplotlib.pyplot as plt
from graphs.utils import (
    parse_drawio_xml,
    merge_attributes_into_dictionary,
    convert_to_vector,
    compute_similarity,
)

file_1_path = "data/Lab 3 Final/71-4-48.xml"
file_2_path = "data/Lab 3 Final/78-7-48.xml"


def process_and_plot(filepath):
    """Parse a Draw.io/XML file into a MultiGraph, compute its feature vector, and plot it."""
    nodes, edges = parse_drawio_xml(filepath)
    print(f"[{filepath}] Extracted {len(nodes)} nodes and {len(edges)} connections.")

    nodes, edges = merge_attributes_into_dictionary(nodes, edges)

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
    vector = convert_to_vector(G)
    print(vector)

    pos = {nid: (data["centroid"][0], data["centroid"][1]) for nid, data in G.nodes(data=True)}
    type_colors = {
        "Entity": "lightblue",
        "Relationship": "lightgreen",
        "Attribute": "lightyellow",
    }
    node_colors = [
        type_colors.get(data.get("type"), "lightgray")
        for _, data in G.nodes(data=True)
    ]

    plt.figure(figsize=(12, 8))
    nx.draw(
        G,
        pos=pos,
        with_labels=True,
        labels={nid: data.get("label", nid) for nid, data in G.nodes(data=True)},
        node_color=node_colors,
        node_size=800,
        font_size=8,
        arrows=False,
        edge_color="black",
    )
    edge_labels = {}
    for u, v, d in G.edges(data=True):
        lbl = f"{d.get('cardinality', '')} ({d['label']})" if d.get("label") else d.get("cardinality", "")
        key = (u, v) if (v, u) not in edge_labels else (v, u)
        edge_labels[key] = f"{edge_labels[key]} | {lbl}" if key in edge_labels else lbl
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7)

    plt.title(filepath)
    plt.gca().invert_yaxis()
    plt.show()

    return vector


if __name__ == "__main__":
    vector1 = process_and_plot(file_1_path)
    vector2 = process_and_plot(file_2_path)

    print(f"Similarity score: {compute_similarity(vector1, vector2):.2%}")
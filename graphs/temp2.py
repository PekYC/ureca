"""
    Compare merged attributes with non-merged attributes
"""

import networkx as nx
import matplotlib.pyplot as plt
from graphs.utils import (
    parse_drawio_xml,
    merge_attributes_into_dictionary,
    convert_to_vector,
    compute_similarity,
)

file_path = "data/Lab 3 Final/78-7-48.xml"

original_nodes, original_edges = parse_drawio_xml(file_path)
merged_nodes, merged_edges = merge_attributes_into_dictionary(original_nodes, original_edges)
ghost_ids = []


def build_graph(nodes, edges):
    """Build a NetworkX MultiGraph from parsed nodes and edges."""
    G = nx.MultiGraph()
    for node_id, data in nodes.items():
        G.add_node(node_id, **data)

    for edge in edges:
        u, v = edge["src"], edge["tgt"]
        if u not in nodes:
            print(f"Ghost Node Found! ID {u} is in an edge but missing from nodes.")
            ghost_ids.append(u)
        if v not in nodes:
            print(f"Ghost Node Found! ID {v} is in an edge but missing from nodes.")
            ghost_ids.append(v)

    G.add_edges_from(
        (e["src"], e["tgt"], {"cardinality": e["cardinality"], "label": e["label"]})
        for e in edges
    )
    return G


def plot_graph(G, title="ERD Graph"):
    """Visualise a NetworkX ERD graph using Draw.io centroid coordinates."""
    if all("centroid" in data for _, data in G.nodes(data=True)):
        pos = {nid: (data["centroid"][0], data["centroid"][1]) for nid, data in G.nodes(data=True)}
    else:
        pos = nx.spring_layout(G)

    type_colors = {
        "Entity": "lightblue",
        "Weak Entity": "cornflowerblue",
        "Relationship": "lightgreen",
        "Weak Relationship": "mediumseagreen",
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

    plt.title(title)
    plt.gca().invert_yaxis()
    plt.show()


original_graph = build_graph(original_nodes, original_edges)
merged_graph = build_graph(merged_nodes, merged_edges)

original_vector = convert_to_vector(original_graph)
merged_vector = convert_to_vector(merged_graph)

print(compute_similarity(original_vector, merged_vector))

if __name__ == "__main__":
    plot_graph(original_graph, f"{file_path} — Original (with Attributes)")
    plot_graph(merged_graph, f"{file_path} — Merged (Attributes Merged)")

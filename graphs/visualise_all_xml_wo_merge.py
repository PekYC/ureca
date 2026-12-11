"""
    Visualise all .xml files in a folder as NetworkX graphs WITHOUT merging
    attributes into entities, displayed side-by-side with their corresponding .png.
"""

import os
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from graphs.utils import parse_drawio_xml


INPUT_PATH = "data/Lab 3 Final"

TYPE_COLORS = {
        "Entity": "lightblue",
        "Weak Entity": "cornflowerblue",
        "Relationship": "lightgreen",
        "Weak Relationship": "mediumseagreen",
        "Attribute": "lightyellow",
}


def plot_graph_with_png(G, xml_filename, png_path):
    """Display the parsed NetworkX graph side-by-side with its corresponding PNG."""
    if all("centroid" in data for _, data in G.nodes(data=True)):
        pos = {nid: (data["centroid"][0], data["centroid"][1]) for nid, data in G.nodes(data=True)}
    else:
        pos = nx.spring_layout(G)

    node_colors = [
        TYPE_COLORS.get(data.get("type"), "lightgray")
        for _, data in G.nodes(data=True)
    ]

    fig, (ax_graph, ax_img) = plt.subplots(1, 2, figsize=(20, 9))

    # Left: Parsed NetworkX graph
    ax_graph.set_title(f"{xml_filename} (Parsed Graph — No Merge)", fontsize=12, fontweight="bold")
    nx.draw(
        G,
        pos=pos,
        ax=ax_graph,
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
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7, ax=ax_graph)
    ax_graph.invert_yaxis()

    # Right: Corresponding PNG render
    if os.path.exists(png_path):
        img = mpimg.imread(png_path)
        ax_img.imshow(img)
        ax_img.set_title(os.path.basename(png_path), fontsize=12, fontweight="bold")
    else:
        ax_img.text(
            0.5,
            0.5,
            f"No matching PNG found:\n{os.path.basename(png_path)}",
            ha="center",
            va="center",
            fontsize=12,
        )
        ax_img.set_title("PNG Missing", fontsize=12, fontweight="bold")
    ax_img.axis("off")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    xml_files = sorted(f for f in os.listdir(INPUT_PATH) if f.endswith(".xml"))

    for file in xml_files:
        xml_path = os.path.join(INPUT_PATH, file)
        png_path = os.path.splitext(xml_path)[0] + ".png"

        nodes, edges = parse_drawio_xml(xml_path)
        print(f"[{file}] Extracted {len(nodes)} nodes and {len(edges)} connections (unmerged).")

        for edge in edges:
            source, target = edge["src"], edge["tgt"]
            lbl = f" [{edge['label']}]" if edge["label"] else ""
            print(f"  [{nodes[source]['label']} -> {nodes[target]['label']}] ({edge['cardinality']}){lbl}")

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
        plot_graph_with_png(G, file, png_path)

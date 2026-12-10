"""
tokenise: takes in networkx Graph object, returns 2 lists of 
tokens, one is for structure, the other is for detail.
(Not normalised yet).

"""

import math
import networkx as nx
from utils import parse_drawio_xml

def tokenise(graph):
    structure_arr = []
    detail_arr = []

    # Getting type
    for node_id, data in graph.nodes(data=True):
        print(node_id, data["type"])
        incident_edges = list(graph.edges(node_id, data=True))

        print(incident_edges)
        exit()

    # # Getting cardinality
    # for u, v, data in graph.edges(data=True):
    #     print(f"{u} -> {v} | {data}")



if __name__ == "__main__":
    file = "data/Lab 3 Final/335-3-48.xml"

    nodes, edges = parse_drawio_xml(file)
    G1 = nx.MultiGraph()
    for node_id, data in nodes.items():
        G1.add_node(node_id, **data)

    for edge in edges:
        u, v = edge["src"], edge["tgt"]
        if u not in nodes:
            print(f"Ghost Node Found! ID {u} is in an edge but missing from nodes.")
        if v not in nodes:
            print(f"Ghost Node Found! ID {v} is in an edge but missing from nodes.")

    G1.add_edges_from(
        (e["src"], e["tgt"], {"cardinality": e["cardinality"], "label": e["label"]})
        for e in edges
    )

    tokenise(G1)

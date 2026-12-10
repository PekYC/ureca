"""
tokenise: takes in networkx Graph object, returns 2 lists of 
tokens, one is for structure, the other is for detail.
(Not normalised yet).

"""

import math
import networkx as nx
from utils import parse_drawio_xml

def tokenise(graph):
    mapper = {
        "Entity": "ent",
        "Weak Entity": "ent",
        "Relationship": "rel",
        "Weak Relationship": "rel",
        "Attribute": "attr",
        "Subclass": "isa",
    }
    type_priority = {
        "rel": 0,
        "ent": 0,
        "isa": 1,
        "attr": 2,
    }
    cardinality_priority = {
        "=1": 0,
        "01": 1,
        "m": 2,
    }

    structure_arr = []
    detail_arr = []

    # Getting type
    for node_id, data in graph.nodes(data=True):
        node_type = data["type"]

        if "Entity" not in node_type and "Relationship" not in node_type:
            continue

        neighbors = []
        for u, v, edge_data in graph.edges(node_id, data=True):
            neighbor_type = graph.nodes[v]["type"]
            if neighbor_type not in mapper:
                continue
            neighbors.append((neighbor_type, edge_data["cardinality"]))

        # Sort neighbors: rel/ent -> isa -> attr, then deterministically by weak & cardinality
        neighbors.sort(
            key=lambda pair: (
                type_priority[mapper[pair[0]]],
                "Weak" in pair[0],
                cardinality_priority.get(pair[1], 3),
            )
        )

        other_nodes_data = [pair[0] for pair in neighbors]
        edges_data = [pair[1] for pair in neighbors]

        if "Entity" in node_type:
            structure_arr.append("ent")
            detail_arr.append({"weak": "Weak" in node_type})
        elif "Relationship" in node_type:  # Relationship with attributes, "upgraded" to entity level
            if "Attribute" in other_nodes_data:
                structure_arr.append("rel_ent")
                detail_arr.append({"weak": "Weak" in node_type})
            else:
                continue  # Relationship without attributes, skipped

        for neighbor_type, cardinality in neighbors:
            if "Relationship" in neighbor_type or "Entity" in neighbor_type:
                detail_arr.append({
                    "weak": "Weak" in neighbor_type,
                    "cardinality": cardinality,
                })
            else:
                detail_arr.append({})

        structure_arr += [mapper[t] for t in other_nodes_data]
        if "Entity" in node_type:
            structure_arr.append("ent_end")
            detail_arr.append({})
        elif "Relationship" in node_type:  # Relationship with attributes, "upgraded" to entity level
            structure_arr.append("rel_ent_end")
            detail_arr.append({})

    return structure_arr, detail_arr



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

    structure_arr, detail_arr = tokenise(G1)
    assert len(structure_arr) == len(detail_arr)
    print(f"Total tokens: {len(structure_arr)}")
    print("Structure:", structure_arr)
    print("Detail:", detail_arr)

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
        "Relationship": "rel",
        "Weak Relationship": "rel",
        "Attribute": "attr",
        "Subclass": "isa"
    }

    structure_arr = []
    detail_arr = []

    # Getting type
    for node_id, data in graph.nodes(data=True):
        node_type = data["type"]
        print(node_id, node_type)

        if node_type == "Attribute":
            continue

        other_nodes_data = []
        edges_data = []

        for u, v, edge_data in graph.edges(node_id, data=True):
            other_nodes_data.append(graph.nodes[v]["type"])
            edges_data.append(edge_data["cardinality"])

        # Sort other_nodes_data and edges accordingly
        
        if "Entity" in node_type:
            structure_arr.append("ent")
            detail_arr.append({"weak": "Weak" in node_type})
        elif "Relationship" in node_type: # Relationship with attributes, "upgraded" to entity level
            if "attr" in other_nodes_data:
                structure_arr.append("rel_ent")
                detail_arr.append({"weak": "Weak" in node_type})
            else:
                continue # Relationship without attributes, skipped


        print(other_nodes_data)
        print(edges_data)

        for i, item in enumerate(edges_data):
            if "Relationship" in other_nodes_data[i]:
                detail_arr.append({
                    "weak": "Weak" in other_nodes_data[i],
                    "cardinality": item
                })
            elif "Entities" in other_nodes_data[i]: # For "upgraded" relationships
                detail_arr.append({
                    "weak": "Weak" in other_nodes_data[i],
                    "cardinality": item
                })            
            else:
                detail_arr.append({})

        structure_arr += [mapper[j] for j in other_nodes_data]
        if "Entity" in node_type:
            structure_arr.append("ent_end")
            detail_arr.append({})
        elif "Relationship" in node_type: # Relationship with attributes, "upgraded" to entity level
            structure_arr.append("rel_ent_end")
            detail_arr.append({})

        print(structure_arr)
        print(detail_arr)
        exit()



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

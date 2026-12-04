import os
import xml.etree.ElementTree as ET
import networkx as nx
import matplotlib.pyplot as plt
from utils import (
    parse_drawio_xml,
    merge_attributes_into_dictionary,
    convert_to_vector,
    compute_similarity
)

file_path = "data/Lab 3 Final/78-7-48.xml"

original_nodes, original_edges = parse_drawio_xml(file_path)
merged_nodes, merged_edges = merge_attributes_into_dictionary(original_nodes, original_edges)
ghost_ids = []

def make_vector(nodes, edges):
    G = nx.DiGraph()
    for node_id, data in nodes.items():
        G.add_node(node_id, **data)

    for u, v, _ in edges:
        if u not in nodes:
            print(f"Ghost Node Found! ID {u} is in an edge but missing from nodes.")
            ghost_ids.append(u)
        if v not in nodes:
            print(f"Ghost Node Found! ID {v} is in an edge but missing from nodes.")
            ghost_ids.append(v)

    G.add_edges_from(edges)
    vector = convert_to_vector(G)
    return vector

original_vector = make_vector(original_nodes, original_edges)
print(ghost_ids)
# merged_vector = make_vector(merged_nodes, merged_edges)


tree = ET.parse(file_path)
root = tree.getroot()

for elem in root.iter():
    if elem.get("id") in ghost_ids:
        print(elem.tag, elem.attrib)



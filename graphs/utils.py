"""
parse_drawio_xml: util function that converts 1 xml file into a dict of nodes, 
and list of edges.

merge_attributes_into_dictionary: util function that takes a dict of nodes and
list of edges and makes it more compact.

convert_to_vector: util function that converts a graph to an Exas vector

compute_similarity: dot product

tokenise: takes in networkx Graph object, returns 2 lists of 
tokens, one is for structure, the other is for detail.
(Not normalised yet).

"""

import math
import re
import copy
import numpy as np
import xml.etree.ElementTree as ET
from collections import Counter


def parse_drawio_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    nodes = {}
    edges = []
    referential_constraints = {}
    floating_markers = {}

    def clean_text(raw_val):
        """
            Recursively removes HTML tags like <div>, <font>
        """
        if not raw_val:
            return ""

        text = re.sub(r'<[^>]+>', '', raw_val)
        return text.replace('&gt;', '>').replace('&lt;', '<').strip()

    def get_shape_type(style):
        if "rhombus" in style:
            if "double=1" in style:
                return "Weak Relationship"
            return "Relationship"
        elif "ellipse" in style:
            return "Attribute"
        elif "shape=mxgraph.basic.arc" in style:
            return "Referential Constraint"
        elif "triangle" in style:
            return "Subclass"
        elif "text" in style:
            return "Text"
        elif "shape=ext" in style:
            return "Weak Entity"
        elif "whiteSpace=wrap" in style or "rounded=0" in style:
            return "Entity"
        return "Unknown"

    def get_edge_cardinality(style):
        start_match = re.search(r'startArrow=([^;]+)', style)
        end_match = re.search(r'endArrow=([^;]+)', style)

        start_arrow = start_match.group(1) if start_match else "none"
        # In Draw.io, omitting endArrow defaults to a classic pointed arrow
        end_arrow = end_match.group(1) if end_match else "classic"

        arrows = {start_arrow.lower(), end_arrow.lower()}

        # Curved arrow (referential integrity / exact 1)
        if "halfcircle" in arrows:
            return "=1"

        # Straight / pointed arrow (0..1)
        non_pointed = {"none", "erdpad", "halfcircle"}
        if any(a not in non_pointed for a in arrows):
            return "01"

        return "m"

    def is_floating_constraint_marker(style, label, w, h, node_type):
        """Detect small, unlabeled makeshift arc/constraint shapes (stencils, sockets, images, etc.)."""
        if label:
            return False
        if w <= 0 or h <= 0 or w > 40 or h > 40:
            return False
        return (
            "shape=stencil(" in style
            or "shape=requiredInterface" in style
            or "shape=image" in style
            or node_type in ("Unknown", "Attribute")
        )

    def point_to_segment_dist(px, py, x1, y1, x2, y2):
        """Shortest Euclidean distance from point (px, py) to segment (x1, y1)-(x2, y2)."""
        dx, dy = x2 - x1, y2 - y1
        if dx == 0.0 and dy == 0.0:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    def findIntended(nodes, point_x, point_y, threshold=15.0):
        closest_node = None
        min_dist = float("inf")

        for node_id, node_data in nodes.items():
            nodex, nodey, nodew, nodeh = node_data['bbox']
            node_left, node_right = nodex, nodex + nodew
            node_top, node_bottom = nodey, nodey + nodeh

            # Calculate distance from the exact arc tip to the entity's bounding box
            dx = max(0, node_left - point_x, point_x - node_right)
            dy = max(0, node_top - point_y, point_y - node_bottom)

            dist = math.hypot(dx, dy)

            if dist < min_dist:
                min_dist = dist
                closest_node = node_id


        # Using 15px threshold to account for Draw.io's visual gaps between arrows and shapes
        if min_dist <= threshold:
            return closest_node

        return None


    def findIntendedNode(nodes, arc_obj):
        ax, ay, aw, ah = arc_obj["bbox"]
        cx = ax + (aw / 2.0)
        cy = ay + (ah / 2.0)

        start_angle = arc_obj["start_angle"]
        end_angle = arc_obj["end_angle"]
        orientation = arc_obj["orientation"]
        direction = arc_obj["direction"]

        length = (end_angle - start_angle) % 1.0
        mid_angle = (start_angle + (length/2.0)) % 1.0

        # Applying offset
        if direction == "south":
            offset = 0.25
        elif direction == "west":
            offset = 0.5
        elif direction == "north":
            offset = 0.75
        else:
            offset = 0

        mid_angle_offsetted = (mid_angle + offset) % 1.0

        # Converting to degrees
        mid_angle_deg = ((mid_angle_offsetted - 0.25) % 1.0) * 360

        final_angle_deg = (mid_angle_deg + orientation) % 360
        theta_rad = math.radians(final_angle_deg)

        tip_x = cx + (aw / 2.0) * math.cos(theta_rad)
        tip_y = cy + (ah / 2.0) * math.sin(theta_rad)

        return findIntended(nodes, tip_x, tip_y)

    cells_by_id = {
        cell.get("id"): cell
        for cell in root.findall(".//mxCell")
        if cell.get("id") is not None
    }

    def get_absolute_position(cell, local_x=None, local_y=None):
        """Walk up the parent chain to sum x and y offsets until the canvas root."""
        if local_x is None or local_y is None:
            geom = cell.find("mxGeometry")
            x = float(geom.get("x", 0.0)) if geom is not None else 0.0
            y = float(geom.get("y", 0.0)) if geom is not None else 0.0
        else:
            x, y = float(local_x), float(local_y)

        visited = {cell.get("id")}
        parent_id = cell.get("parent")
        while parent_id and parent_id not in ("0", "1") and parent_id not in visited:
            visited.add(parent_id)
            parent_cell = cells_by_id.get(parent_id)
            if parent_cell is None:
                break
            parent_geom = parent_cell.find("mxGeometry")
            if parent_geom is not None:
                x += float(parent_geom.get("x", 0.0))
                y += float(parent_geom.get("y", 0.0))
            parent_id = parent_cell.get("parent")

        return x, y

    edge_ids = {cell.get("id") for cell in root.findall(".//mxCell[@edge='1']")}
    edge_labels = {}

    for cell in root.findall(".//mxCell[@vertex='1']"):
        cell_id = cell.get("id")

        if cell_id in ("0", "1"):
            continue # Skipping root layers

        style = cell.get("style", "")
        style_tokens = [tok.strip() for tok in style.split(";")]
        if "group" in style_tokens:
            continue # Exclude group containers from the final nodes dictionary

        parent_id = cell.get("parent")
        if "edgeLabel" in style or parent_id in edge_ids:
            lbl = clean_text(cell.get("value", ""))
            if lbl and parent_id:
                edge_labels.setdefault(parent_id, []).append(lbl)
            continue # Do not treat edge labels as graph nodes

        # Getting nodes
        geom = cell.find("mxGeometry")
        if geom is not None:
            x, y = get_absolute_position(cell)
            w = float(geom.get('width', 0.0))
            h = float(geom.get('height', 0.0))

            # For reconnecting edges later
            label = clean_text(cell.get("value", ""))
            node_type = get_shape_type(style)
            if node_type == "Referential Constraint":
                style_string = cell.get("style")
                orientation = re.search(r'rotation=(-?\d+\.?\d*)', style_string)
                start_match = re.search(r'startAngle=(-?\d+\.?\d*)', style_string)
                end_match = re.search(r'endAngle=(-?\d+\.?\d*)', style_string)
                direction_match = re.search(r'direction=([a-zA-Z]+)', style_string)

                referential_constraints[cell_id] = {
                    "bbox": (x, y, w, h),
                    "orientation": float(orientation.group(1)) if orientation else 0.0,
                    "start_angle": float(start_match.group(1)) if start_match else 0.0,
                    "end_angle": float(end_match.group(1)) if end_match else 0.0,
                    "direction": direction_match.group(1).lower() if direction_match else 'east'
                }
            elif is_floating_constraint_marker(style, label, w, h, node_type):
                floating_markers[cell_id] = {
                    "centroid": (x + w / 2.0, y + h / 2.0),
                    "bbox": (x, y, w, h),
                    "cardinality": "=1",
                }
            else:
                nodes[cell_id] = {
                    "label": label,
                    "type": node_type,
                    "centroid": (x+w/2.0, y+h/2.0),
                    "bbox": (x, y, w, h) 
                    # bbox is only for identifying arcs, probably 
                    # not used for analysis 
                }

    print(f"All {len(nodes)} nodes and {len(referential_constraints)} ref cons added!")
    marker_attached_edges = {}
    for cell in root.findall(".//mxCell[@edge='1']"):
        src = cell.get("source")
        tgt = cell.get("target")
        cardinality = get_edge_cardinality(cell.get("style", ""))

        label_parts = []
        direct_label = clean_text(cell.get("value", ""))
        if direct_label:
            label_parts.append(direct_label)
        label_parts.extend(edge_labels.get(cell.get("id"), []))
        label = " ".join(label_parts)

        if src is None:
            src_point_tag = cell.find("./mxGeometry/mxPoint[@as='sourcePoint']")

            if src_point_tag is not None:
                src_x, src_y = get_absolute_position(
                    cell,
                    src_point_tag.get("x", 0.0),
                    src_point_tag.get("y", 0.0),
                )

                src = findIntended(nodes, src_x, src_y)
                # print(f"Fixed a src! New source is {nodes[src]["label"]}. It has {nodes[src]["centroid"]}")

        if tgt is None:
            tgt_point_tag = cell.find("./mxGeometry/mxPoint[@as='targetPoint']")

            if tgt_point_tag is not None:
                tgt_x, tgt_y = get_absolute_position(
                    cell,
                    tgt_point_tag.get("x", 0.0),
                    tgt_point_tag.get("y", 0.0),
                )

                tgt = findIntended(nodes, tgt_x, tgt_y)
                # print(f"Fixed a tgt! New target is {nodes[tgt]["label"]}. It has {nodes[tgt]["centroid"]}")

        if src in referential_constraints:
            # print(f"Problem with ref con {src}. Looking for nearest node...")
            node_id = findIntendedNode(nodes, referential_constraints[src])
            # print(f"Found intended node for {src}, it is {nodes[node_id]['label']}")
            src = node_id
            cardinality = "=1"
        elif tgt in referential_constraints:
            # print(f"Problem with ref con {tgt}. Looking for nearest node...")
            node_id = findIntendedNode(nodes, referential_constraints[tgt])
            # print(f"Found intended node for {tgt}, it is {nodes[node_id]['label']}")
            tgt = node_id
            cardinality = "=1"

        if src in floating_markers and tgt in nodes:
            marker_attached_edges.setdefault(src, []).append((tgt, label))
            continue
        elif tgt in floating_markers and src in nodes:
            marker_attached_edges.setdefault(tgt, []).append((src, label))
            continue

        if src and tgt:
            if src in nodes and tgt in nodes:
                edges.append({
                    "src": src,
                    "tgt": tgt,
                    "cardinality": cardinality,
                    "label": label,
                })
            else:
                print(f"Edge with missing src or tgt found. Details: src={src}, tgt={tgt}")

    # Resolve floating constraint markers (stencils, sockets, images, tiny unlabeled shapes)
    for marker_id, mdata in floating_markers.items():
        attached = marker_attached_edges.get(marker_id, [])
        if len(attached) >= 2:
            # Marker sits as a waypoint between two nodes: merge into a single constrained edge
            node_a, lbl_a = attached[0]
            node_b, lbl_b = attached[1]
            combined_label = " ".join(p for p in (lbl_a, lbl_b) if p)
            edges.append({
                "src": node_a,
                "tgt": node_b,
                "cardinality": mdata["cardinality"],
                "label": combined_label,
            })
        elif len(attached) == 1:
            # Marker sits at one end of an edge: snap marker to nearest other node
            node_a, lbl_a = attached[0]
            cx, cy = mdata["centroid"]
            other_nodes = {nid: nd for nid, nd in nodes.items() if nid != node_a}
            node_b = findIntended(other_nodes, cx, cy, threshold=25.0)
            if node_b:
                edges.append({
                    "src": node_a,
                    "tgt": node_b,
                    "cardinality": mdata["cardinality"],
                    "label": lbl_a,
                })
        elif edges:
            # Overlay marker placed on top of an existing edge: upgrade nearest edge's cardinality
            cx, cy = mdata["centroid"]
            best_edge = None
            best_dist = float("inf")
            for edge in edges:
                x1, y1 = nodes[edge["src"]]["centroid"]
                x2, y2 = nodes[edge["tgt"]]["centroid"]
                dist = point_to_segment_dist(cx, cy, x1, y1, x2, y2)
                if dist < best_dist:
                    best_dist = dist
                    best_edge = edge
            if best_edge is not None and best_dist <= 20.0:
                best_edge["cardinality"] = mdata["cardinality"]

    return nodes, edges


def merge_attributes_into_dictionary(nodes, edges):
    nodes_copy = copy.deepcopy(nodes)
    edges_copy = list(edges)

    for node_id, node_data in nodes.items():
        if node_data.get("type") == "Attribute":
            connected_edges = [
                edge for edge in edges_copy
                if edge["src"] == node_id or edge["tgt"] == node_id
            ]

            if connected_edges:
                connected_edge = connected_edges[0]
                target_node_id = (
                    connected_edge["src"]
                    if connected_edge["tgt"] == node_id
                    else connected_edge["tgt"]
                )

                if target_node_id in nodes_copy:
                    if "attributes" not in nodes_copy[target_node_id]:
                        nodes_copy[target_node_id]["attributes"] = []
                    nodes_copy[target_node_id]["attributes"].append(node_data)

                edges_copy = [edge for edge in edges_copy if edge not in connected_edges]

            del nodes_copy[node_id]

    return nodes_copy, edges_copy


def convert_to_vector(graph):
    counts = Counter()
    for node, data in graph.nodes(data=True):
        ntype = data.get("type", "unknown")
        deg = graph.degree(node)
        counts[f"node_{ntype}_{deg}"] += 1

    for u, v in graph.edges():
        t_u = str(graph.nodes[u].get("type", "unknown"))
        t_v = str(graph.nodes[v].get("type", "unknown"))
        t_a, t_b = sorted((t_u, t_v))
        counts[f"path_{t_a}_{t_b}"] += 1

    return counts


def compute_similarity(c1, c2):
    all_keys = set(c1.keys()).union(c2.keys())
    v1 = np.array([c1.get(k, 0) for k in all_keys], dtype=float)
    v2 = np.array([c2.get(k, 0) for k in all_keys], dtype=float)
    norm1, norm2 = np.linalg.norm(v1), np.linalg.norm(v2)

    return np.dot(v1, v2) / (norm1 * norm2) if norm1 and norm2 else 0.0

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
        "ent": 1,
        "isa": 2,
        "attr": 3,
    }
    cardinality_priority = {
        "=1": 0,
        "01": 1,
        "m": 2,
    }

    ent_structure_arr = []
    ent_detail_arr = []
    rel_ent_structure_arr = []
    rel_ent_detail_arr = []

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

        block_struct = []
        block_detail = []

        if "Entity" in node_type:
            block_struct.append("ent")
            block_detail.append({"weak": "Weak" in node_type})
        elif "Relationship" in node_type:  # Relationship with attributes, "upgraded" to entity level
            if "Attribute" in other_nodes_data:
                block_struct.append("rel_ent")
                block_detail.append({"weak": "Weak" in node_type})
            else:
                continue  # Relationship without attributes, skipped

        for neighbor_type, cardinality in neighbors:
            block_struct.append(mapper[neighbor_type])
            if "Relationship" in neighbor_type or "Entity" in neighbor_type:
                block_detail.append({
                    "weak": "Weak" in neighbor_type,
                    "cardinality": cardinality,
                })
            else:
                block_detail.append({})

        if "Entity" in node_type:
            block_struct.append("ent_end")
            block_detail.append({})
            ent_structure_arr.append(block_struct)
            ent_detail_arr.append(block_detail)
        elif "Relationship" in node_type:  # Relationship with attributes, "upgraded" to entity level
            block_struct.append("rel_ent_end")
            block_detail.append({})
            rel_ent_structure_arr.append(block_struct)
            rel_ent_detail_arr.append(block_detail)

    structure_arr = ent_structure_arr + rel_ent_structure_arr
    detail_arr = ent_detail_arr + rel_ent_detail_arr

    return structure_arr, detail_arr


def euclidean_subtree_normalization(structure_arr, detail_arr):
    def compute_distance_matrix(vectors):
        if not vectors:
            return np.empty((0, 0), dtype=float)
        arr = np.array(vectors, dtype=float)
        diff = arr[:, np.newaxis, :] - arr[np.newaxis, :, :]
        return np.sqrt(np.sum(diff ** 2, axis=-1))

    ent_vector_arr = []
    rel_ent_vector_arr = []
    for arr in structure_arr:
        c = Counter(arr[1:])
        vector = [c['rel'], c['ent'], c['isa'], c['attr']]

        # Normalizing
        norm = math.sqrt(sum(x * x for x in vector))
        if norm > 0:
            vector = [x / norm for x in vector]
        else:
            vector = [0.0, 0.0, 0.0, 0.0]

        # Appending to the right array
        if arr[0] == "ent":
            ent_vector_arr.append(vector)
        else:
            rel_ent_vector_arr.append(vector)

    def sort_group(group_struct, group_detail, dist_matrix):
        n = len(group_struct)
        if n <= 1:
            return list(group_struct), list(group_detail)

        # Start with the block having the most tokens (ties keep appearance order)
        curr = max(range(n), key=lambda i: len(group_struct[i]))
        order = [curr]
        remaining = [i for i in range(n) if i != curr]

        while remaining:
            nxt = min(remaining, key=lambda i: dist_matrix[curr, i])
            order.append(nxt)
            remaining.remove(nxt)
            curr = nxt

        return [group_struct[i] for i in order], [group_detail[i] for i in order]

    ent_dist_matrix = compute_distance_matrix(ent_vector_arr)
    rel_ent_dist_matrix = compute_distance_matrix(rel_ent_vector_arr)

    n_ent = len(ent_vector_arr)
    sorted_ent_struct, sorted_ent_detail = sort_group(
        structure_arr[:n_ent], detail_arr[:n_ent], ent_dist_matrix
    )
    sorted_rel_struct, sorted_rel_detail = sort_group(
        structure_arr[n_ent:], detail_arr[n_ent:], rel_ent_dist_matrix
    )

    sorted_structure = sorted_ent_struct + sorted_rel_struct
    sorted_detail = sorted_ent_detail + sorted_rel_detail

    return sorted_structure, sorted_detail
        

def greedy_string_tiling(A, B, MTM=3):
    highlighted_A = [False] * len(A)
    highlighted_B = [False] * len(B)
    tiles = []  # List of (start_A, start_B, length)
    total_matched = 0

    while True:
        longest_len = MTM
        best_matches = [] # Array of (start_A, start_B, length)

        for i in range(len(A)):
            if highlighted_A[i]:
                continue

            for j in range(len(B)):
                if highlighted_B[j]:
                    continue

                length = 0
                while (i + length < len(A) 
                       and j + length < len(B) 
                       and not highlighted_A[i + length]
                       and not highlighted_B[j + length]
                       and A[i + length] == B[j + length]): # If matched and not highlighted
                    length += 1

                if length > longest_len:
                    longest_len = length
                    best_matches = [(i, j, length)]
                elif length == longest_len:
                    best_matches.append((i, j, length))

        for start_A, start_B, length in best_matches:
            already_used = (
                any(highlighted_A[start_A: start_A+length])
                or any(highlighted_B[start_B: start_B+length])
            )
            if not already_used:
                for k in range(length):
                    highlighted_A[start_A + k] = True
                    highlighted_B[start_B + k] = True
                tiles.append((start_A, start_B, length))
                total_matched += length

        if longest_len == MTM:
            break

    return tiles, total_matched

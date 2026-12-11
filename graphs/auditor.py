import os
import xml.etree.ElementTree as ET
import networkx as nx
from graphs.utils import parse_drawio_xml

INPUT_PATH = "data/Lab 3 Final"
xml_files = sorted(f for f in os.listdir(INPUT_PATH) if f.endswith(".xml"))

flagged = []

for file in xml_files:
    xml_path = os.path.join(INPUT_PATH, file)
    issues = []

    try:
        nodes, edges = parse_drawio_xml(xml_path)
    except Exception as e:
        flagged.append((file, [f"CRASH: {e}"]))
        continue

    # 1. Compare parsed nodes vs raw XML vertices (catches silent drops / <object> wrappers)
    raw_vertices = len(ET.parse(xml_path).getroot().findall(".//mxCell[@vertex='1']"))
    if len(nodes) == 0 or (raw_vertices > 0 and len(nodes) / raw_vertices < 0.5):
        issues.append(f"Low node capture ({len(nodes)}/{raw_vertices} raw vertices)")

    # 2. Check for ghost nodes (edges pointing to missing IDs)
    ghosts = sum(1 for e in edges if e["src"] not in nodes or e["tgt"] not in nodes)
    if ghosts > 0:
        issues.append(f"{ghosts} ghost node refs")

    # 3. Check for unknown/unclassified shape types
    unknowns = sum(1 for d in nodes.values() if d.get("type") in (None, "Unknown"))
    if unknowns > 0:
        issues.append(f"{unknowns} Unknown node types")

    # 4. Build graph and check topology anomalies
    G = nx.MultiGraph()
    for nid, data in nodes.items():
        G.add_node(nid, **data)
    G.add_edges_from(
        (e["src"], e["tgt"], {"cardinality": e["cardinality"], "label": e["label"]})
        for e in edges
        if e["src"] in nodes and e["tgt"] in nodes
    )

    self_loops = nx.number_of_selfloops(G)
    isolates = nx.number_of_isolates(G)

    if len(edges) == 0 and len(nodes) > 1:
        issues.append("0 edges extracted")
    if self_loops > 0:
        issues.append(f"{self_loops} self-loops")
    if len(nodes) > 0 and (isolates / len(nodes)) > 0.25:
        issues.append(f"High isolates ({isolates}/{len(nodes)})")

    if issues:
        flagged.append((file, issues))

print(f"Audited {len(xml_files)} files. Flagged {len(flagged)} files:")
for fname, probs in flagged:
    print(f"  {fname}: {', '.join(probs)}")
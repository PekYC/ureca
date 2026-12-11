"""
    Inspect xml document to find anomaly.
"""

import xml.etree.ElementTree as ET
from graphs.utils import parse_drawio_xml

file_path = "data/Lab 3 Final/191-5-48.xml"

tree = ET.parse(file_path)
root = tree.getroot()


def is_arc_cell(cell):
    """Match any mxCell whose style suggests an arc, curve, or bracket."""
    style = (cell.get("style") or "").lower()
    return any(keyword in style for keyword in ("arc", "curved", "bracket", "halfcircle"))


def is_pointed_arrow_edge(cell):
    """
    Match edge mxCells that have a pointed arrow.
    In Draw.io, edges default to a classic arrow unless `endArrow=none` is set.
    """
    if cell.get("edge") != "1":
        return False
    style = cell.get("style") or ""
    has_end_arrow = "endArrow=none" not in style
    has_start_arrow = "startArrow=" in style and "startArrow=none" not in style
    return has_end_arrow or has_start_arrow


## Checks to run:
arc_cells = [cell for cell in root.findall(".//mxCell") if is_arc_cell(cell)]
arrow_edges = [cell for cell in root.findall(".//mxCell[@edge='1']") if is_pointed_arrow_edge(cell)]

print(f"=== Arc / Curved Cells ({len(arc_cells)}) ===")
for cell in arc_cells:
    print(ET.tostring(cell, encoding="unicode").strip())
    print("-" * 60)

print(f"\n=== Pointed Arrow Edges ({len(arrow_edges)}) ===")
for cell in arrow_edges:
    print(ET.tostring(cell, encoding="unicode").strip())
    print("-" * 60)



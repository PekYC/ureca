"""
Generate realistic synthetic plagiarised Draw.io XML files (Tier 1: Cosmetic,
Tier 3: Minor Structural) inside `data/Lab 3 Augmented/` and update its
`plagiarisms.txt` and `augmentation_manifest.json`.
"""

import json
import math
import os
import random
import re
import xml.etree.ElementTree as ET

SRC_GT_FILE = "data/Lab 3 Final/plagiarisms.txt"
AUG_DIR = "data/Lab 3 Augmented"
GT_FILE = os.path.join(AUG_DIR, "plagiarisms.txt")
MANIFEST_FILE = os.path.join(AUG_DIR, "augmentation_manifest.json")

NUM_TIER1 = 10
NUM_TIER2 = 5
NUM_TIER3 = 10
SEED = 42

# Domain-realistic Lab 3 synonym / phrasing variations
SYNONYMS = {
    "scholar": ["Researcher", "Academic", "SCHOLAR", "ScholarInfo"],
    "affiliation": ["Institution", "Organization", "AFFILIATION", "University"],
    "conference": ["Conf", "CONFERENCE", "Symposium", "Event"],
    "article": ["Paper", "Manuscript", "ARTICLE", "Publication"],
    "submission": ["PaperSubmission", "SUBMISSION", "SubmittedPaper"],
    "author": ["Writer", "AUTHOR", "PaperAuthor"],
    "reviewer": ["Referee", "Evaluator", "REVIEWER"],
    "authoring": ["Authorship", "WRITES", "AUTHORING", "Author_Article"],
    "assign_review": ["ReviewAssignment", "REVIEW_ASSIGN", "AssignReview"],
    "has": ["OWNS", "CONTAINS", "INCLUDES", "Has"],
    "for": ["OF", "RELATES_TO", "BELONGS_TO", "For"],
    "of": ["FOR", "BELONGS_TO", "Of"],
    "to": ["SUBMITTED_TO", "INTO", "To"],
    "affiliated with": ["BELONGS_TO", "WORKS_AT", "Affiliated"],
    "isa": ["IsA", "ISA", "is_a"],
    "email": ["EmailAddr", "E-mail", "Email_Address"],
    "name": ["FullName", "ScholarName", "Name_"],
    "address": ["StreetAddress", "Location", "Addr"],
    "country": ["Nation", "CountryName"],
    "edition": ["EditionNo", "YearEdition", "Vol"],
    "venue": ["Location", "ConfVenue", "Place"],
    "startdate": ["Start_Date", "BeginDate", "start_date"],
    "enddate": ["End_Date", "FinishDate", "end_date"],
    "conference title": ["ConfTitle", "Conference_Title", "Title"],
    "article title": ["PaperTitle", "Article_Title", "Title"],
    "abstract": ["Summary", "PaperAbstract"],
    "submission date": ["SubDate", "Submit_Date", "DateSubmitted"],
    "preferredcitationname": ["CitationName", "Preferred_Citation", "CiteName"],
    "rating": ["ReviewerRating", "AvgRating"],
    "score": ["ReviewScore", "Grade"],
    "comment": ["Comments", "Feedback", "Remarks"],
    "role": ["ReviewRole", "ReviewerRole"],
    "sequence": ["AuthorSeq", "Order", "SeqNo"],
    "corresponding": ["IsCorresponding", "CorrAuthor"],
    "affiliation name": ["InstName", "Affiliation_Name", "OrgName"],
}

EXTRA_ATTR_NAMES = [
    "Status", "Notes", "Phone", "Department", "Keywords",
    "CreatedDate", "Website", "Topic", "Category", "Remarks",
]

FONTS = ["Helvetica", "Arial", "Verdana", "Tahoma", "Georgia"]
LIGHT_FILLS = ["#ffffff", "#f5f5f5", "#dae8fc", "#d5e8d4", "#fff2cc", "#f8cecc", "#e1d5e7"]


def clean_text(raw_val: str) -> str:
    if not raw_val:
        return ""
    text = re.sub(r"<[^>]+>", "", raw_val)
    return text.replace("&gt;", ">").replace("&lt;", "<").replace("&nbsp;", " ").strip()


def set_style_prop(style: str, key: str, value: str) -> str:
    pattern = re.compile(rf"(^|;){re.escape(key)}=[^;]*")
    if pattern.search(style):
        return pattern.sub(rf"\g<1>{key}={value}", style)
    if style and not style.endswith(";"):
        style += ";"
    return f"{style}{key}={value};"


def rename_label(raw_val: str, rng: random.Random) -> str | None:
    """Return a realistic renamed label preserving underline formatting if present."""
    plain = clean_text(raw_val)
    if not plain:
        return None
    key = plain.lower()
    is_underlined = "<u>" in raw_val.lower() or "text-decoration: underline" in raw_val.lower()

    if key in SYNONYMS:
        choices = [c for c in SYNONYMS[key] if c != plain]
        new_plain = rng.choice(choices) if choices else plain
    else:
        # Casing / underscore variation for unmapped labels
        if " " in plain:
            new_plain = plain.replace(" ", "_")
        elif "_" in plain:
            new_plain = plain.replace("_", " ")
        elif plain.isupper():
            new_plain = plain.title()
        else:
            new_plain = plain.upper()

    if new_plain == plain:
        return None
    return f"<u>{new_plain}</u>" if is_underlined else new_plain


def get_shape_kind(style: str) -> str:
    if "rhombus" in style:
        return "Relationship"
    if "ellipse" in style:
        return "Attribute"
    if "triangle" in style:
        return "Subclass"
    if "shape=mxgraph.basic.arc" in style or "shape=stencil(" in style or "shape=requiredInterface" in style:
        return "Constraint"
    if "text" in style or "edgeLabel" in style:
        return "Text"
    if "shape=ext" in style or "whiteSpace=wrap" in style or "rounded=0" in style:
        return "Entity"
    return "Other"


def apply_tier1(tree: ET.ElementTree, rng: random.Random) -> list[str]:
    """Tier 1 (Cosmetic): label renaming, font/size/subtle fill tweaks, small position jitter."""
    root = tree.getroot()
    changes = []

    font = rng.choice(FONTS)
    font_delta = rng.choice([-1, 0, 1])
    tint_entities = rng.random() < 0.45
    ent_fill = rng.choice(LIGHT_FILLS[2:]) if tint_entities else None

    renamed_count = 0
    jittered_count = 0

    for cell in root.findall(".//mxCell[@vertex='1']"):
        cid = cell.get("id", "")
        if cid in ("0", "1"):
            continue
        style = cell.get("style", "")
        if "group" in [t.strip() for t in style.split(";")]:
            continue

        kind = get_shape_kind(style)
        if kind == "Constraint":
            continue

        # 1. Rename ~55% of shapes
        if kind in ("Entity", "Relationship", "Attribute", "Subclass") and rng.random() < 0.55:
            new_val = rename_label(cell.get("value", ""), rng)
            if new_val:
                cell.set("value", new_val)
                renamed_count += 1

        # 2. Subtle font / fill styling
        if kind in ("Entity", "Relationship", "Attribute"):
            style = set_style_prop(style, "fontFamily", font)
            if font_delta != 0:
                m = re.search(r"fontSize=(\d+)", style)
                base_fs = int(m.group(1)) if m else 12
                style = set_style_prop(style, "fontSize", str(max(9, base_fs + font_delta)))
            if ent_fill and kind == "Entity":
                style = set_style_prop(style, "fillColor", ent_fill)
            cell.set("style", style)

        # 3. Gentle position jitter + slight width/height resize on top-level shapes
        geom = cell.find("mxGeometry")
        if geom is not None and cell.get("parent") == "1" and kind in ("Entity", "Relationship", "Attribute", "Subclass"):
            x = float(geom.get("x", 0.0))
            y = float(geom.get("y", 0.0))
            w = float(geom.get("width", 0.0))
            h = float(geom.get("height", 0.0))

            dx = round(rng.uniform(-16.0, 16.0), 1)
            dy = round(rng.uniform(-16.0, 16.0), 1)
            geom.set("x", str(round(x + dx, 1)))
            geom.set("y", str(round(y + dy, 1)))

            if w > 30 and h > 20:
                scale_w = rng.uniform(0.94, 1.08)
                scale_h = rng.uniform(0.94, 1.08)
                geom.set("width", str(round(w * scale_w, 1)))
                geom.set("height", str(round(h * scale_h, 1)))
            jittered_count += 1

    changes.append(f"renamed={renamed_count}")
    changes.append(f"font={font}")
    if ent_fill:
        changes.append(f"entity_fill={ent_fill}")
    changes.append(f"jittered={jittered_count}")
    return changes


def apply_tier2(tree: ET.ElementTree, rng: random.Random) -> list[str]:
    """
    Tier 2 (Layout / Cluster Shifting — NO flipping):
    Partition top-level shapes into two spatial halves (Left/Right or Top/Bottom),
    keeping each Entity rigidly grouped with its Attributes, then swap the two
    clusters with clean translation offsets.
    """
    root = tree.getroot()
    cells_by_id = {c.get("id"): c for c in root.findall(".//mxCell") if c.get("id")}

    # Collect top-level vertices (parent == "1") and their bounding boxes
    top_verts = {}
    for cell in root.findall(".//mxCell[@vertex='1']"):
        cid = cell.get("id", "")
        if cid in ("0", "1") or cell.get("parent") != "1":
            continue
        geom = cell.find("mxGeometry")
        if geom is None:
            continue
        x = float(geom.get("x", 0.0))
        y = float(geom.get("y", 0.0))
        w = float(geom.get("width", 0.0))
        h = float(geom.get("height", 0.0))
        top_verts[cid] = {
            "cell": cell,
            "geom": geom,
            "bbox": (x, y, w, h),
            "cx": x + w / 2.0,
            "cy": y + h / 2.0,
            "kind": get_shape_kind(cell.get("style", "")),
        }

    if len(top_verts) < 4:
        return ["skipped=too_few_nodes"]

    # Choose swap axis based on diagram aspect ratio (wider -> swap Left/Right, taller -> swap Top/Bottom)
    xs = [v["cx"] for v in top_verts.values()]
    ys = [v["cy"] for v in top_verts.values()]
    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    axis = "x" if span_x >= span_y else "y"

    # Initial split of non-Attribute anchor nodes along the median of the chosen axis
    anchor_ids = [cid for cid, v in top_verts.items() if v["kind"] != "Attribute"]
    if not anchor_ids:
        anchor_ids = list(top_verts.keys())
    coords = sorted(top_verts[cid]["cx" if axis == "x" else "cy"] for cid in anchor_ids)
    median = coords[len(coords) // 2]

    cluster_of = {}
    for cid in anchor_ids:
        val = top_verts[cid]["cx" if axis == "x" else "cy"]
        cluster_of[cid] = 0 if val <= median else 1

    # Assign each Attribute to the same cluster as its connected parent (Entity/Relationship)
    edges = root.findall(".//mxCell[@edge='1']")
    for edge in edges:
        src, tgt = edge.get("source"), edge.get("target")
        if src in top_verts and tgt in top_verts:
            if top_verts[src]["kind"] == "Attribute" and tgt in cluster_of:
                cluster_of[src] = cluster_of[tgt]
            elif top_verts[tgt]["kind"] == "Attribute" and src in cluster_of:
                cluster_of[tgt] = cluster_of[src]

    # Any remaining unassigned nodes (e.g. floating attrs/constraints) snap to nearest assigned node
    for cid, v in top_verts.items():
        if cid not in cluster_of:
            nearest = min(
                cluster_of.keys(),
                key=lambda oid: math.hypot(v["cx"] - top_verts[oid]["cx"], v["cy"] - top_verts[oid]["cy"]),
            )
            cluster_of[cid] = cluster_of[nearest]

    c0_ids = [cid for cid, cl in cluster_of.items() if cl == 0]
    c1_ids = [cid for cid, cl in cluster_of.items() if cl == 1]
    if not c0_ids or not c1_ids:
        return ["skipped=single_cluster"]

    def group_bbox(ids):
        min_x = min(top_verts[i]["bbox"][0] for i in ids)
        min_y = min(top_verts[i]["bbox"][1] for i in ids)
        max_x = max(top_verts[i]["bbox"][0] + top_verts[i]["bbox"][2] for i in ids)
        max_y = max(top_verts[i]["bbox"][1] + top_verts[i]["bbox"][3] for i in ids)
        return min_x, min_y, max_x, max_y

    x0_min, y0_min, x0_max, y0_max = group_bbox(c0_ids)
    x1_min, y1_min, x1_max, y1_max = group_bbox(c1_ids)
    gap = 60.0

    # Translate cluster 1 to cluster 0's origin, and cluster 0 past cluster 1 (pure translation, NO flipping)
    if axis == "x":
        w1 = x1_max - x1_min
        shift_1 = (round(x0_min - x1_min, 1), round(rng.uniform(-25.0, 25.0), 1))
        shift_0 = (round(w1 + gap, 1), round(rng.uniform(-25.0, 25.0), 1))
    else:
        h1 = y1_max - y1_min
        shift_1 = (round(rng.uniform(-25.0, 25.0), 1), round(y0_min - y1_min, 1))
        shift_0 = (round(rng.uniform(-25.0, 25.0), 1), round(h1 + gap, 1))

    shifts = {0: shift_0, 1: shift_1}

    # Apply shifts to all top-level vertices
    for cid, cl in cluster_of.items():
        dx, dy = shifts[cl]
        geom = top_verts[cid]["geom"]
        x, y, _, _ = top_verts[cid]["bbox"]
        geom.set("x", str(round(x + dx, 1)))
        geom.set("y", str(round(y + dy, 1)))

    # Update edge waypoints / floating mxPoints to stay consistent with shifted clusters
    for edge in edges:
        src, tgt = edge.get("source"), edge.get("target")
        c_src = cluster_of.get(src)
        c_tgt = cluster_of.get(tgt)
        geom = edge.find("mxGeometry")
        if geom is None:
            continue

        # Shift floating sourcePoint / targetPoint if present
        for pt in geom.findall("./mxPoint"):
            role = pt.get("as")
            px, py = float(pt.get("x", 0.0)), float(pt.get("y", 0.0))
            if role == "sourcePoint":
                cl = c_src if c_src is not None else cluster_of[min(
                    cluster_of.keys(),
                    key=lambda oid: math.hypot(px - top_verts[oid]["cx"], py - top_verts[oid]["cy"]),
                )]
                dx, dy = shifts[cl]
                pt.set("x", str(round(px + dx, 1)))
                pt.set("y", str(round(py + dy, 1)))
            elif role == "targetPoint":
                cl = c_tgt if c_tgt is not None else cluster_of[min(
                    cluster_of.keys(),
                    key=lambda oid: math.hypot(px - top_verts[oid]["cx"], py - top_verts[oid]["cy"]),
                )]
                dx, dy = shifts[cl]
                pt.set("x", str(round(px + dx, 1)))
                pt.set("y", str(round(py + dy, 1)))

        # Shift or clear intermediate bend points (<Array as="points">)
        pts_array = geom.find("./Array[@as='points']")
        if pts_array is not None:
            if c_src is not None and c_src == c_tgt:
                dx, dy = shifts[c_src]
                for pt in pts_array.findall("./mxPoint"):
                    pt.set("x", str(round(float(pt.get("x", 0.0)) + dx, 1)))
                    pt.set("y", str(round(float(pt.get("y", 0.0)) + dy, 1)))
            else:
                # Bridge edge between swapped clusters: clear stale intermediate bends
                geom.remove(pts_array)

    return [
        f"swap_axis={axis}",
        f"cluster0_nodes={len(c0_ids)}",
        f"cluster1_nodes={len(c1_ids)}",
        f"shift0={shift_0}",
        f"shift1={shift_1}",
    ]


def apply_tier3(tree: ET.ElementTree, rng: random.Random) -> list[str]:
    """Tier 3 (Minor Structural + light cosmetic): drop 1 attr, add 1 attr, tweak 1 cardinality."""
    root = tree.getroot()
    parent_map = {child: parent for parent in root.iter() for child in parent}
    graph_root = root.find(".//root")
    changes = []

    cells_by_id = {c.get("id"): c for c in root.findall(".//mxCell") if c.get("id")}
    edges = root.findall(".//mxCell[@edge='1']")

    # Map entities and their cleanly-connected attributes
    entity_ids = []
    attr_ids = set()
    attr_style_sample = "ellipse;whiteSpace=wrap;html=1;"
    attr_size_sample = (110.0, 50.0)
    node_centroids = {}

    for cell in root.findall(".//mxCell[@vertex='1']"):
        cid = cell.get("id", "")
        if cid in ("0", "1"):
            continue
        style = cell.get("style", "")
        kind = get_shape_kind(style)
        geom = cell.find("mxGeometry")
        if geom is not None and cell.get("parent") == "1":
            x = float(geom.get("x", 0.0))
            y = float(geom.get("y", 0.0))
            w = float(geom.get("width", 0.0))
            h = float(geom.get("height", 0.0))
            node_centroids[cid] = (x + w / 2.0, y + h / 2.0, x, y, w, h)
            if kind == "Entity":
                entity_ids.append(cid)
            elif kind == "Attribute":
                attr_ids.add(cid)
                if w >= 50 and h >= 25:
                    attr_style_sample = style
                    attr_size_sample = (w, h)

    # Map entity -> list of (attr_id, edge_cell)
    ent_attrs = {eid: [] for eid in entity_ids}
    ent_rel_edges = []
    for edge in edges:
        src = edge.get("source")
        tgt = edge.get("target")
        if src in ent_attrs and tgt in attr_ids:
            ent_attrs[src].append((tgt, edge))
        elif tgt in ent_attrs and src in attr_ids:
            ent_attrs[tgt].append((src, edge))
        elif src in cells_by_id and tgt in cells_by_id:
            k_src = get_shape_kind(cells_by_id[src].get("style", ""))
            k_tgt = get_shape_kind(cells_by_id[tgt].get("style", ""))
            if {k_src, k_tgt} == {"Entity", "Relationship"}:
                ent_rel_edges.append(edge)

    # 1. Drop 1 non-PK attribute from an entity that has >= 2 attributes
    droppable = []
    for eid, pairs in ent_attrs.items():
        if len(pairs) >= 2:
            for aid, ecell in pairs:
                val = cells_by_id[aid].get("value", "")
                if "<u>" not in val.lower() and "underline" not in val.lower():
                    droppable.append((eid, aid))

    if droppable:
        drop_eid, drop_aid = rng.choice(droppable)
        drop_lbl = clean_text(cells_by_id[drop_aid].get("value", ""))
        # Remove attribute cell
        if drop_aid in cells_by_id and cells_by_id[drop_aid] in parent_map:
            parent_map[cells_by_id[drop_aid]].remove(cells_by_id[drop_aid])
        # Remove any edges attached to drop_aid
        for edge in list(edges):
            if edge.get("source") == drop_aid or edge.get("target") == drop_aid:
                if edge in parent_map:
                    parent_map[edge].remove(edge)
                    edges.remove(edge)
        node_centroids.pop(drop_aid, None)
        changes.append(f"dropped_attr={drop_lbl}")

    # 2. Add 1 plausible attribute to a random entity in an open spot
    if entity_ids and graph_root is not None:
        target_eid = rng.choice(entity_ids)
        cx, cy, ex, ey, ew, eh = node_centroids[target_eid]
        aw, ah = attr_size_sample

        # Test 8 compass directions around the entity and pick the spot farthest from existing nodes
        best_pos = (ex + ew + 40.0, ey)
        best_min_dist = -1.0
        radius_x = (ew + aw) / 2.0 + 45.0
        radius_y = (eh + ah) / 2.0 + 45.0
        for angle_deg in range(0, 360, 45):
            rad = math.radians(angle_deg)
            cand_cx = cx + radius_x * math.cos(rad)
            cand_cy = cy + radius_y * math.sin(rad)
            if cand_cx - aw / 2.0 < 10 or cand_cy - ah / 2.0 < 10:
                continue
            min_d = min(
                (math.hypot(cand_cx - ox, cand_cy - oy) for ox, oy, *_ in node_centroids.values()),
                default=999.0,
            )
            if min_d > best_min_dist:
                best_min_dist = min_d
                best_pos = (round(cand_cx - aw / 2.0, 1), round(cand_cy - ah / 2.0, 1))

        new_attr_name = rng.choice(EXTRA_ATTR_NAMES)
        new_aid = f"aug-attr-{rng.randint(10000, 99999)}"
        new_eid = f"aug-edge-{rng.randint(10000, 99999)}"

        attr_cell = ET.SubElement(
            graph_root,
            "mxCell",
            {
                "id": new_aid,
                "value": new_attr_name,
                "style": attr_style_sample,
                "vertex": "1",
                "parent": "1",
            },
        )
        ET.SubElement(
            attr_cell,
            "mxGeometry",
            {
                "x": str(best_pos[0]),
                "y": str(best_pos[1]),
                "width": str(round(aw, 1)),
                "height": str(round(ah, 1)),
                "as": "geometry",
            },
        )

        edge_cell = ET.SubElement(
            graph_root,
            "mxCell",
            {
                "id": new_eid,
                "value": "",
                "style": "endArrow=none;html=1;rounded=0;",
                "edge": "1",
                "parent": "1",
                "source": target_eid,
                "target": new_aid,
            },
        )
        ET.SubElement(edge_cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        changes.append(f"added_attr={new_attr_name}")

    # 3. Toggle cardinality (m <-> 01) on 1 Entity-Relationship edge (avoiding halfCircle arcs)
    toggleable = [
        e for e in ent_rel_edges
        if "halfcircle" not in e.get("style", "").lower()
    ]
    if toggleable:
        ecell = rng.choice(toggleable)
        style = ecell.get("style", "")
        if "endArrow=none" in style:
            style = set_style_prop(style, "endArrow", "classic")
            changes.append("cardinality=m->01")
        else:
            style = set_style_prop(style, "endArrow", "none")
            changes.append("cardinality=01->m")
        ecell.set("style", style)

    # 4. Light cosmetic tweaks (rename ~25% of labels + small ±10px jitter)
    renamed = 0
    for cell in root.findall(".//mxCell[@vertex='1']"):
        cid = cell.get("id", "")
        if cid in ("0", "1") or cid.startswith("aug-"):
            continue
        style = cell.get("style", "")
        kind = get_shape_kind(style)
        if kind in ("Entity", "Relationship", "Attribute") and rng.random() < 0.25:
            new_val = rename_label(cell.get("value", ""), rng)
            if new_val:
                cell.set("value", new_val)
                renamed += 1
        geom = cell.find("mxGeometry")
        if geom is not None and cell.get("parent") == "1" and kind in ("Entity", "Relationship", "Attribute"):
            x = float(geom.get("x", 0.0))
            y = float(geom.get("y", 0.0))
            geom.set("x", str(round(x + rng.uniform(-10.0, 10.0), 1)))
            geom.set("y", str(round(y + rng.uniform(-10.0, 10.0), 1)))
    changes.append(f"renamed={renamed}")

    return changes


def main():
    rng = random.Random(SEED)

    # Read original ground-truth files from Lab 3 Final so reruns are idempotent
    existing_gt_files = set()
    existing_gt_lines = []
    with open(SRC_GT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                existing_gt_lines.append(stripped)
                for p in stripped.split(","):
                    existing_gt_files.add(os.path.splitext(p.strip())[0] + ".xml")

    # Select clean candidate XMLs (exclude existing GT files and any already-augmented files)
    candidates = []
    for fname in sorted(os.listdir(AUG_DIR)):
        if not fname.endswith("-48.xml") or fname in existing_gt_files:
            continue
        tree = ET.parse(os.path.join(AUG_DIR, fname))
        root = tree.getroot()
        verts = root.findall(".//mxCell[@vertex='1']")
        ents = sum(1 for c in verts if get_shape_kind(c.get("style", "")) == "Entity")
        attrs = sum(1 for c in verts if get_shape_kind(c.get("style", "")) == "Attribute")
        if ents >= 5 and attrs >= 10:
            candidates.append(fname)

    chosen_1_3 = rng.sample(candidates, NUM_TIER1 + NUM_TIER3)
    tier1_sources = chosen_1_3[:NUM_TIER1]
    tier3_sources = chosen_1_3[NUM_TIER1:]
    remaining = [c for c in candidates if c not in chosen_1_3]
    tier2_sources = rng.sample(remaining, NUM_TIER2)

    manifest = []
    new_gt_lines = []

    for tier, suffix, sources, fn in [
        ("tier1_cosmetic", "01", tier1_sources, apply_tier1),
        ("tier2_layout_shift", "02", tier2_sources, apply_tier2),
        ("tier3_structural", "03", tier3_sources, apply_tier3),
    ]:
        for src_xml in sources:
            base_prefix = src_xml.rsplit("-", 1)[0]  # e.g. "102-6"
            dst_xml = f"{base_prefix}-{suffix}.xml"
            src_png = os.path.splitext(src_xml)[0] + ".png"
            dst_png = os.path.splitext(dst_xml)[0] + ".png"

            tree = ET.parse(os.path.join(AUG_DIR, src_xml))
            edits = fn(tree, rng)
            tree.write(os.path.join(AUG_DIR, dst_xml), encoding="utf-8", xml_declaration=False)

            new_gt_lines.append(f"{src_png}, {dst_png}")
            manifest.append({
                "tier": tier,
                "original_xml": src_xml,
                "plagiarised_xml": dst_xml,
                "original_png": src_png,
                "plagiarised_png": dst_png,
                "edits": edits,
            })

    with open(GT_FILE, "w", encoding="utf-8") as f:
        for line in existing_gt_lines + new_gt_lines:
            f.write(line + "\n")

    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Generated {len(manifest)} synthetic plagiarised XMLs in '{AUG_DIR}':")
    for item in manifest:
        print(f"  [{item['tier']}] {item['original_xml']} -> {item['plagiarised_xml']} ({', '.join(item['edits'])})")
    print(f"Updated '{GT_FILE}' ({len(existing_gt_lines) + len(new_gt_lines)} total pairs).")


if __name__ == "__main__":
    main()

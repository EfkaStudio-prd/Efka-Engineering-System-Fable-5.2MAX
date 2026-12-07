import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.environ.get("EES_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "lib"))
from eesx import diagram

TASK = "d2-diagram"

def local(tag):
    return tag.rsplit("}", 1)[-1]

def txt(e):
    return "".join(e.itertext()).strip()

def kit(report, cid):
    for row in report.rows:
        if row["id"] == "diagram." + cid:
            return row
    return None

def add(rows, cid, ok, detail):
    rows.append({"id": TASK + "." + cid, "name": cid.replace("_", " "), "status": "PASS" if ok else "FAIL", "detail": str(detail)})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    path = os.path.join(args.work, "diagram.svg")
    rows = []
    root = None
    report = None
    key = {}
    try:
        with open(os.path.join(os.path.dirname(__file__), "key", "system.json"), encoding="utf-8") as f:
            key = json.load(f)
        root = ET.parse(path).getroot()
        required_nodes = [x["id"] for x in key["nodes"]]
        required_edges = [x["from"] + "->" + x["to"] for x in key["edges"]]
        report = diagram.check_diagram(path, {"nodes": required_nodes, "edges": required_edges, "min_font": 12})
    except Exception as e:
        add(rows, "parse", False, "cannot parse diagram.svg: " + str(e))
        failed_checks = ["viewbox", "accessibility", "standalone", "required_nodes", "required_edges", "node_contract",
                         "node_labels", "edge_contract", "edge_labels", "font_size", "node_overlap", "text_fit",
                         "in_view", "edge_clearance", "arrows"]
        for cid in failed_checks:
            add(rows, cid, False, "not checked because SVG could not be parsed")
        return write(args.out, rows)

    def kpass(cid):
        r = kit(report, cid)
        return bool(r and r["status"] == "PASS"), (r or {}).get("detail", "kit row missing")
    ok, detail = kpass("parse")
    add(rows, "parse", ok, detail)
    ok, detail = kpass("viewbox")
    add(rows, "viewbox", ok, detail)
    title = next((e for e in root.iter() if local(e.tag) == "title" and txt(e)), None)
    desc = next((e for e in root.iter() if local(e.tag) == "desc" and txt(e)), None)
    add(rows, "accessibility", title is not None and desc is not None,
        "title=%s; desc=%s" % (title is not None, desc is not None))
    remote = []
    for e in root.iter():
        for k in ("href", "{http://www.w3.org/1999/xlink}href"):
            if re.match(r"https?://", e.attrib.get(k, ""), re.I):
                remote.append(local(e.tag))
        if local(e.tag) == "script":
            remote.append("script")
    add(rows, "standalone", not remote, "external/script elements: " + ", ".join(remote))
    groups = [e for e in root.iter() if local(e.tag) == "g" and e.attrib.get("data-node")]
    expected_nodes = {x["id"]: x["label"] for x in key["nodes"]}
    group_ids = [e.attrib.get("data-node") for e in groups]
    rnodes, detail = kpass("required_nodes")
    node_ok = rnodes and group_ids.count("order_intake") == 1 and set(group_ids) == set(expected_nodes)
    add(rows, "required_nodes", node_ok, detail + "; g node IDs=" + ",".join(group_ids))
    edge_lines = [e for e in root.iter() if local(e.tag) in ("line", "path") and e.attrib.get("data-edge") is not None]
    expected_edges = [x["from"] + "->" + x["to"] for x in key["edges"]]
    redges, detail = kpass("required_edges")
    edge_ids = [e.attrib.get("data-edge") for e in edge_lines]
    add(rows, "required_edges", redges and sorted(edge_ids) == sorted(expected_edges), detail + "; edge count=" + str(len(edge_lines)))
    contracts = []
    for g in groups:
        shapes = [e for e in list(g) if local(e.tag) in ("rect", "circle", "ellipse", "path")]
        labels = [e for e in list(g) if local(e.tag) == "text"]
        if len(shapes) != 1 or len(labels) != 1:
            contracts.append(g.attrib.get("data-node", "?"))
    add(rows, "node_contract", len(groups) == 9 and len(set(group_ids)) == 9 and not contracts, "bad node groups: " + ", ".join(contracts))
    wrong = []
    for g in groups:
        label = next((e for e in list(g) if local(e.tag) == "text"), None)
        if label is None or txt(label) != expected_nodes.get(g.attrib.get("data-node")):
            wrong.append(g.attrib.get("data-node", "?"))
    add(rows, "node_labels", len(groups) == 9 and not wrong, "wrong labels: " + ", ".join(wrong))
    valid_endpoints = set(expected_nodes)
    malformed_edges = [x for x in edge_ids if not re.match(r"^[^>]+->[^>]+$", x or "") or
                       any(y not in valid_endpoints for y in (x or "").split("->", 1))]
    edge_ok = len(edge_lines) == 12 and len(set(edge_ids)) == 12 and not malformed_edges
    add(rows, "edge_contract", edge_ok, "edges=%d; malformed=%s" % (len(edge_lines), malformed_edges))
    edge_labels = {x["label"] for x in key["edges"] if x.get("label")}
    all_text = {txt(e) for e in root.iter() if local(e.tag) == "text"}
    add(rows, "edge_labels", edge_labels.issubset(all_text), "missing edge labels: " + ", ".join(sorted(edge_labels - all_text)))
    ok, detail = kpass("font_size")
    add(rows, "font_size", ok, detail)
    for cid in ("node_overlap", "text_fit", "in_view"):
        ok, detail = kpass(cid)
        add(rows, cid, ok, detail)
    # Independently verify the kit's axis-aligned edge clearance for the rect node boxes.
    boxes = {}
    for g in groups:
        r = next((e for e in list(g) if local(e.tag) == "rect"), None)
        if r is not None:
            x = float(r.attrib.get("x", 0))
            y = float(r.attrib.get("y", 0))
            w = float(r.attrib.get("width", 0))
            h = float(r.attrib.get("height", 0))
            boxes[g.attrib["data-node"]] = (x, y, x + w, y + h)
    def segment_hits_box(x1, y1, x2, y2, box):
        # Liang-Barsky clipping catches horizontal, vertical, and diagonal line crossings.
        x, y, xx, yy = box
        dx, dy = x2 - x1, y2 - y1
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, x1 - x), (dx, xx - x1), (-dy, y1 - y), (dy, yy - y1)):
            if abs(p) < 1e-12:
                if q < 0:
                    return False
                continue
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
        return t1 > 1e-9 and t0 < 1 - 1e-9

    crossing = []
    for line in edge_lines:
        if local(line.tag) != "line":
            continue
        x1 = float(line.attrib.get("x1", 0))
        y1 = float(line.attrib.get("y1", 0))
        x2 = float(line.attrib.get("x2", 0))
        y2 = float(line.attrib.get("y2", 0))
        endpoints = line.attrib["data-edge"].split("->", 1)
        for nid, box in boxes.items():
            if nid not in endpoints and segment_hits_box(x1, y1, x2, y2, box):
                crossing.append(nid)
    add(rows, "edge_clearance", not crossing, "unrelated node crossings: " + ", ".join(crossing))
    ok, detail = kpass("arrows")
    # The contract is stronger than the kit's any-edge test: every edge must carry marker-end.
    every_arrow = all(e.attrib.get("marker-end") for e in edge_lines)
    arrow_count = sum(bool(e.attrib.get("marker-end")) for e in edge_lines)
    add(rows, "arrows", ok and every_arrow,
        detail + "; edges with marker-end=%d/%d" % (arrow_count, len(edge_lines)))
    return write(args.out, rows)

def write(path, rows):
    out = {"task": TASK, "rows": rows, "passed": sum(x["status"] == "PASS" for x in rows), "total": len(rows)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=True, separators=(",", ":"))
    print("%s: %d/%d checks passed" % (TASK, out["passed"], out["total"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

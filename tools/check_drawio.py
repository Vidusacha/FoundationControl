import sys, xml.etree.ElementTree as ET
from itertools import combinations

path = sys.argv[1]
tree = ET.parse(path)
root = tree.getroot()
cells = root.findall(".//mxCell")

nodes = {}
edges = []
for c in cells:
    if c.get("vertex") == "1":
        g = c.find("mxGeometry")
        if g is None or g.get("width") is None:
            continue
        nodes[c.get("id")] = dict(
            x=float(g.get("x")), y=float(g.get("y")),
            w=float(g.get("width")), h=float(g.get("height")),
            style=c.get("style") or "",
        )
    elif c.get("edge") == "1":
        st = c.get("style") or ""
        props = {}
        for part in st.split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                props[k] = v
        pts = []
        g = c.find("mxGeometry")
        if g is not None:
            arr = g.find("Array")
            if arr is not None:
                for p in arr.findall("mxPoint"):
                    pts.append((float(p.get("x")), float(p.get("y"))))
        edges.append(dict(id=c.get("id"), src=c.get("source"), tgt=c.get("target"),
                          ex=float(props.get("exitX", 0.5)), ey=float(props.get("exitY", 0.5)),
                          nx=float(props.get("entryX", 0.5)), ny=float(props.get("entryY", 0.5)),
                          pts=pts, style=st))

def segs(e):
    s, t = nodes[e["src"]], nodes[e["tgt"]]
    a = (s["x"] + s["w"] * e["ex"], s["y"] + s["h"] * e["ey"])
    b = (t["x"] + t["w"] * e["nx"], t["y"] + t["h"] * e["ny"])
    chain = [a] + e["pts"] + [b]
    return list(zip(chain, chain[1:]))

def orient(p, q, r):
    v = (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])
    return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)

def on_seg(p, q, r):
    return (min(p[0], q[0]) - 1e-9 <= r[0] <= max(p[0], q[0]) + 1e-9 and
            min(p[1], q[1]) - 1e-9 <= r[1] <= max(p[1], q[1]) + 1e-9)

def intersect(s1, s2):
    p1, p2 = s1; p3, p4 = s2
    o1, o2 = orient(p1, p2, p3), orient(p1, p2, p4)
    o3, o4 = orient(p3, p4, p1), orient(p3, p4, p2)
    if o1 != o2 and o3 != o4:
        return True
    for p, q, r in ((p1, p2, p3), (p1, p2, p4), (p3, p4, p1), (p3, p4, p2)):
        if orient(p, q, r) == 0 and on_seg(p, q, r):
            return True
    return False

bad = 0
for (i1, n1), (i2, n2) in combinations(nodes.items(), 2):
    if (n1["x"] < n2["x"] + n2["w"] and n2["x"] < n1["x"] + n1["w"] and
            n1["y"] < n2["y"] + n2["h"] and n2["y"] < n1["y"] + n1["h"]):
        print(f"OVERLAP {i1} <-> {i2}")
        bad += 1

cross = 0
for e1, e2 in combinations(edges, 2):
    if {e1["src"], e1["tgt"]} & {e2["src"], e2["tgt"]}:
        continue
    if any(intersect(a, b) for a in segs(e1) for b in segs(e2)):
        print(f"CROSSING {e1['id']} x {e2['id']}")
        cross += 1

through = 0
for e in edges:
    own = {e["src"], e["tgt"]}
    for seg in segs(e):
        (x1, y1), (x2, y2) = seg
        for nid, n in nodes.items():
            if nid in own:
                continue
            m = 1.0
            if (min(x1, x2) < n["x"] + n["w"] - m and max(x1, x2) > n["x"] + m and
                    min(y1, y2) < n["y"] + n["h"] - m and max(y1, y2) > n["y"] + m):
                if (abs(y1 - y2) < 1e-6 and n["y"] + m < y1 < n["y"] + n["h"] - m) or \
                   (abs(x1 - x2) < 1e-6 and n["x"] + m < x1 < n["x"] + n["w"] - m):
                    print(f"EDGE {e['id']} crosses node {nid}")
                    through += 1

print(f"nodes={len(nodes)} edges={len(edges)} overlaps={bad} crossings={cross} through-node={through}")
sys.exit(0 if (bad == 0 and cross == 0 and through == 0) else 1)

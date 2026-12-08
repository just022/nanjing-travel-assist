# -*- coding: utf-8 -*-
"""抓取厦门地铁 1/2/3 号线的有序站点序列与坐标（Overpass，小批次 + 重试）。"""
import json
import time
import urllib.parse
import urllib.request

BBOX = "24.40,117.85,24.90,118.50"
URL = "https://overpass-api.de/api/interpreter"


def overpass(query, tries=5):
    last = None
    for i in range(tries):
        try:
            data = urllib.parse.urlencode({"data": query}).encode()
            req = urllib.request.Request(URL, data=data, headers={"User-Agent": "nanjing-travel-bishe/1.0"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last = exc
            wait = 4 * (i + 1)
            print("   retry", i + 1, type(exc).__name__, str(exc)[:60], "wait", wait)
            time.sleep(wait)
    raise last


q1 = f'[out:json][timeout:120];relation["route"="subway"]({BBOX});out body;'
rels = [r for r in overpass(q1)["elements"] if r.get("tags", {}).get("ref") in ("1", "2", "3")]
print("kept relations:", [(r["id"], r["tags"].get("name")) for r in rels])

node_ids = sorted({m["ref"] for rel in rels for m in rel.get("members", []) if m["type"] == "node"})
print("nodes to fetch:", len(node_ids))

nodes = {}
BATCH = 50
for i in range(0, len(node_ids), BATCH):
    chunk = node_ids[i:i + BATCH]
    q = '[out:json][timeout:90];node(id:' + ",".join(str(x) for x in chunk) + ');out body;'
    for el in overpass(q)["elements"]:
        tags = el.get("tags", {})
        nodes[el["id"]] = {"name": tags.get("name"), "lat": el.get("lat"), "lng": el.get("lon"), "tags": tags}
    time.sleep(1.0)
print("nodes fetched:", len(nodes))

lines = {}
for rel in rels:
    tags = rel.get("tags", {})
    ref = tags.get("ref")
    seq = []
    for m in rel.get("members", []):
        if m["type"] != "node":
            continue
        info = nodes.get(m["ref"])
        if not info or not info["name"]:
            continue
        if info["name"].endswith("站"):
            info = dict(info, name=info["name"][:-1])
        if seq and seq[-1]["name"] == info["name"]:
            continue
        if info["name"] in [s["name"] for s in seq]:
            continue
        seq.append({"name": info["name"], "lat": info["lat"], "lng": info["lng"]})
    if len(seq) > len(lines.get(ref, {}).get("seq", [])):
        lines[ref] = {"ref": ref, "name": tags.get("name"), "colour": tags.get("colour"), "seq": seq}

out = list(lines.values())
with open("sql/_xiamen_lines_raw.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

for line in out:
    print("\n==", line["name"], len(line["seq"]), "站")
    print("   ", " → ".join(s["name"] for s in line["seq"]))
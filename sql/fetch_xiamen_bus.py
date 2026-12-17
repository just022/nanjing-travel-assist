# -*- coding: utf-8 -*-
"""从 OpenStreetMap 抓取厦门公交线路站序（route=bus 关系）。

数据源：Overpass API，镜像按顺序尝试；厦门 bbox 内共 71 条 bus 关系，
其中 OSM 社区维护较完整的 12 条被选入数据库（见 seed_xiamen_bus.py）。
注意：overpass-api.de 常返回 502/406，法国镜像 overpass.openstreetmap.fr 更稳。

用法： .venv\\Scripts\\python.exe sql/fetch_xiamen_bus.py
输出： sql/_xiamen_bus_raw.json（每条线的站序与坐标，供人工核对）
"""
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

BBOX = "24.40,117.85,24.90,118.50"
MIRRORS = [
    "https://overpass.openstreetmap.fr/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
UA = {"User-Agent": "nanjing-travel-bishe/1.0"}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def call(query, timeout=200, tries=3):
    last = None
    for url in MIRRORS:
        for i in range(tries):
            try:
                body = urllib.parse.urlencode({"data": query}).encode()
                req = urllib.request.Request(url, data=body, headers=UA)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    txt = r.read().decode("utf-8", "ignore")
                    if not txt.lstrip().startswith("{"):
                        raise RuntimeError("非 JSON 响应")
                    return json.loads(txt)
            except Exception as exc:  # noqa: BLE001
                last = exc
                print(f"  {url.split('/')[2]} 第 {i + 1} 次失败：{type(exc).__name__} {str(exc)[:50]}")
                time.sleep(3 * (i + 1))
    raise last


def main():
    print("① 取厦门 bbox 内全部公交关系…")
    rels = call(f'[out:json][timeout:180];relation["route"="bus"]({BBOX});out body;')["elements"]
    print(f"   关系 {len(rels)} 条")

    node_ids = sorted({m["ref"] for r in rels for m in r.get("members", []) if m["type"] == "node"})
    print(f"② 取 {len(node_ids)} 个站点的名称与坐标…")
    nodes = {}
    for i in range(0, len(node_ids), 400):
        chunk = node_ids[i:i + 400]
        q = '[out:json][timeout:120];node(id:' + ",".join(str(x) for x in chunk) + ');out body;'
        for el in call(q)["elements"]:
            t = el.get("tags", {})
            nodes[el["id"]] = {"name": t.get("name") or t.get("name:zh"), "lat": el.get("lat"), "lng": el.get("lon")}
        print(f"   批次 {i // 400 + 1}，累计 {len(nodes)}")
        time.sleep(1)

    print("③ 组装站序（保持成员顺序，剔除明显离群点）…")
    out = []
    for r in rels:
        t = r.get("tags", {})
        name = t.get("name", "")
        if "金門" in name or "金门" in name:  # bbox 覆盖到金门，剔除
            continue
        seq = []
        for m in r.get("members", []):
            if m["type"] != "node":
                continue
            info = nodes.get(m["ref"])
            if not info or not info.get("name") or info.get("lat") is None:
                continue
            nm = info["name"].strip()
            if seq and seq[-1]["name"] == nm:
                continue
            if nm in [s["name"] for s in seq]:
                continue
            seq.append({"name": nm, "lat": info["lat"], "lng": info["lon"]})
        if len(seq) < 4:
            continue
        n = len(seq)

        def gap(a, b):
            dy = (a["lat"] - b["lat"]) * 111.0
            dx = (a["lng"] - b["lng"]) * 111.0 * math.cos(math.radians(24.6))
            return math.hypot(dx, dy)

        drop = set()
        for i in range(n):
            prev_d = gap(seq[i - 1], seq[i]) if i > 0 else 0
            next_d = gap(seq[i], seq[i + 1]) if i < n - 1 else 0
            if i == 0 and next_d > 7:
                drop.add(i)
            elif i == n - 1 and prev_d > 7:
                drop.add(i)
            elif 0 < i < n - 1 and prev_d > 6 and next_d > 6:
                drop.add(i)
        out.append({
            "id": r["id"],
            "ref": t.get("ref", ""),
            "name": name,
            "from": t.get("from", ""),
            "to": t.get("to", ""),
            "seq": [s for i, s in enumerate(seq) if i not in drop],
        })

    out.sort(key=lambda x: (x["ref"], x["name"]))
    path = os.path.join(BASE_DIR, "sql", "_xiamen_bus_raw.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"④ 写出 {len(out)} 条线路 -> {path}")


if __name__ == "__main__":
    sys.exit(main())
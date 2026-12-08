# -*- coding: utf-8 -*-
"""下载厦门市界/区界 geojson，并尝试从 Overpass 抓 BRT 线路。"""
import json
import os
import urllib.parse
import urllib.request

os.makedirs("static/geo", exist_ok=True)

# 1) 阿里 DataV 行政区划边界
for code, name in (("350200", "xiamen"),):
    url = f"https://geo.datav.aliyun.com/areas_v3/bound/{code}_full.json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
        geo = json.loads(raw)
        print(name, "features:", len(geo.get("features", [])),
              "names:", [f["properties"].get("name") for f in geo.get("features", [])])
        with open(f"static/geo/{name}.json", "w", encoding="utf-8") as f:
            json.dump(geo, f, ensure_ascii=False)
        print("saved", f"static/geo/{name}.json", os.path.getsize(f"static/geo/{name}.json"), "bytes")
    except Exception as exc:  # noqa: BLE001
        print(name, "FAIL", type(exc).__name__, str(exc)[:120])

# 2) BRT / 快速公交线路关系
URL = "https://overpass-api.de/api/interpreter"
q = ('[out:json][timeout:120];'
     'relation["route"="bus"](24.40,117.85,24.90,118.50);'
     'out tags;')
try:
    data = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": "nanjing-travel-bishe/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    names = [r.get("tags", {}).get("name", "") for r in payload.get("elements", [])]
    print("bus relations:", len(names))
    brt = [n for n in names if "快" in n or "BRT" in n.upper()]
    print("BRT-ish:", brt[:30])
except Exception as exc:  # noqa: BLE001
    print("bus rel FAIL", type(exc).__name__, str(exc)[:120])
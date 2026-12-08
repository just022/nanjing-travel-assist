"""从 OpenStreetMap(Overpass) 抓取南京地铁站点坐标，多镜像重试。
输出 sql/_osm_stations.json，供 import_station_coords.py 导入。
"""
import json
import os
import time
import urllib.request

QUERY = '[out:json][timeout:120];node["station"="subway"](31.85,118.55,32.30,119.05);out body;'

MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.osm.ch/api/interpreter",
    "https://overpass.osm.jp/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

OUT = os.path.join(os.path.dirname(__file__), "_osm_stations.json")


def try_mirror(url):
    req = urllib.request.Request(
        url,
        data=QUERY.encode("utf-8"),
        headers={"User-Agent": "nanjing-travel-bys/1.0", "Content-Type": "text/plain"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    if not raw.lstrip().startswith("{"):
        raise RuntimeError("返回非 JSON: " + raw.strip().splitlines()[-3:].__str__()[:200])
    return json.loads(raw)


def fetch():
    for attempt in range(2):
        for url in MIRRORS:
            try:
                data = try_mirror(url)
                if data.get("elements"):
                    print("成功源:", url)
                    return data
                print("空结果:", url)
            except Exception as e:
                print("失败:", url.split("//")[1].split("/")[0], "-", str(e)[:120])
        if attempt == 0:
            print("全部镜像失败，30 秒后重试一轮")
            time.sleep(30)
    raise RuntimeError("所有 Overpass 镜像均不可用")


def clean_name(name):
    if "号口" in name:
        return None
    return name.strip()


def main():
    data = fetch()
    stations = {}
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        name = clean_name(tags.get("name") or "")
        lat, lon = el.get("lat"), el.get("lon")
        if not name or lat is None or lon is None:
            continue
        stations.setdefault(name, {"name": name, "lat": round(lat, 6), "lon": round(lon, 6)})

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(stations, f, ensure_ascii=False, indent=1)
    print("OSM 站点数:", len(stations))

    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from app import app
    from models import db
    from sqlalchemy import text

    with app.app_context():
        rows = db.session.execute(text("SELECT DISTINCT station_name FROM subway_station")).fetchall()
    db_names = [r[0] for r in rows]
    miss = [n for n in db_names if n not in stations]
    print(f"库内站名 {len(db_names)} 个，命中 {len(db_names) - len(miss)}，缺失 {len(miss)}")
    if miss:
        print("缺失:", "、".join(miss))


if __name__ == "__main__":
    main()
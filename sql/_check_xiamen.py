# -*- coding: utf-8 -*-
"""厦门数据自检：换乘路径、地图打点、站名容错。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from services import map_service, route_service  # noqa: E402

app = create_app()
with app.app_context():
    for o, d in [("镇海路", "厦门北站"), ("五缘湾", "蔡厝"), ("厦门火车站", "集美学村"), ("厦门北", "镇海路")]:
        r = route_service.plan_route(o, d, city_code="xiamen")
        head = f"{o} -> {d}: found={r['found']} {r.get('message') or ''}"
        print(head)
        for seg in r.get("segments", []):
            print(f"    {seg['kind']} {seg['line_name']} transfer={seg.get('transfer')} {seg['stations']}")

    print("南京容错:", route_service.plan_route("新街口", "南京南站", city_code="nanjing").get("found"))
    print("南京容错2:", route_service.plan_route("南京南", "新街口", city_code="nanjing").get("found"))

    data = map_service.get_map_data("xiamen")
    print("map lines:", [(l["name"], len(l["points"])) for l in data["lines"]])
    print("stations:", data["station_count"], "spots:", len(data["spots"]), "foods:", len(data["foods"]), "geo:", data["geo_file"])
    print("面板景点站点:", sorted({s.get("key") for s in data["spots"] if s.get("key")}))
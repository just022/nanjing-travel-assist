"""为地铁站补经纬度：读 sql/_osm_stations.json，写入 subway_station.lat/lng。

坐标来源：OpenStreetMap（ODbL）。个别站 OSM 命名不同，用 ALIAS 映射；
仍找不到的站（OSM 未标注）用同线路前后相邻站坐标线性插值，并在输出中标注。
脚本幂等，可重复执行。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from app import app
from models import db
from models.subway import SubwayLine, SubwayStation

SRC = os.path.join(os.path.dirname(__file__), "_osm_stations.json")

# 库内站名 -> OSM 站名
ALIAS = {
    "苏宁总部·徐庄": "徐庄·苏宁总部",
    "临江路": "临江·青奥体育公园",
}


def ensure_columns():
    with app.app_context():
        cols = {r[0] for r in db.session.execute(text("SHOW COLUMNS FROM subway_station")).fetchall()}
        for name, ddl in (("lat", "ALTER TABLE subway_station ADD COLUMN lat FLOAT NULL COMMENT '纬度，地图打点用'"),
                          ("lng", "ALTER TABLE subway_station ADD COLUMN lng FLOAT NULL COMMENT '经度，地图打点用'")):
            if name not in cols:
                db.session.execute(text(ddl))
                print("已加字段:", name)
        db.session.commit()


def main():
    ensure_columns()
    with open(SRC, encoding="utf-8") as f:
        osm = json.load(f)

    with app.app_context():
        lines = SubwayLine.query.order_by(SubwayLine.id).all()
        hit, interp, still = 0, [], []

        for line in lines:
            stations = sorted(line.stations, key=lambda s: s.sort)
            for idx, st in enumerate(stations):
                key = ALIAS.get(st.station_name, st.station_name)
                node = osm.get(key)
                if node:
                    st.lat, st.lng = node["lat"], node["lon"]
                    hit += 1
                    continue
                prev = next((x for x in reversed(stations[:idx]) if x.lat is not None), None)
                nxt = next((x for x in stations[idx + 1:] if x.station_name in osm or ALIAS.get(x.station_name) in osm), None)
                if prev and nxt:
                    n = osm.get(ALIAS.get(nxt.station_name, nxt.station_name))
                    st.lat = round((prev.lat + n["lat"]) / 2, 6)
                    st.lng = round((prev.lng + n["lon"]) / 2, 6)
                    interp.append((line.line_name, st.station_name))
                else:
                    still.append((line.line_name, st.station_name))
        db.session.commit()

        print(f"OSM 直接命中 {hit} 个")
        if interp:
            print("相邻站插值", len(interp), "个:", "、".join(f"{l}/{s}" for l, s in interp))
        if still:
            print("仍未定位", len(still), "个:", "、".join(f"{l}/{s}" for l, s in still))

        rows = db.session.execute(text(
            "SELECT COUNT(*) total, SUM(lat IS NULL) missing FROM subway_station"
        )).fetchone()
        print(f"库内站点 {rows[0]} 个，缺坐标 {rows[1] or 0} 个")


if __name__ == "__main__":
    main()
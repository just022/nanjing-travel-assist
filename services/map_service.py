# services/map_service.py
# 出行板块的城市地图数据：地铁线网坐标、站点汇总、规划路径高亮
from models.subway import SubwayLine, SubwayStation

# 地图线路配色：库里的官方色相太接近（1 号线红、7 号线粉，3 号线橙、10 号线棕），
# 直接压低饱和度后会糊成一片，这里按线路固定一套区分度够、又同为低饱和的色值。
LINE_COLORS = {
    "1号线": "#7f93a6",   # 雾蓝
    "2号线": "#c08d80",   # 陶土红
    "3号线": "#8fa886",   # 苔绿
    "4号线": "#9d8fb0",   # 灰紫
    "10号线": "#b9a079",  # 驼
    "7号线": "#c9a0ae",   # 灰粉
}
FALLBACK_COLOR = "#bfa091"


def line_color(line_name):
    return LINE_COLORS.get(line_name, FALLBACK_COLOR)


def get_map_data():
    """返回地图渲染所需的全部数据（经纬度为 [lng, lat] 顺序，直接给 ECharts 用）。"""
    lines = SubwayLine.query.order_by(SubwayLine.id).all()
    line_payload = []
    station_index = {}

    for line in lines:
        ordered = (
            SubwayStation.query
            .filter_by(line_id=line.id)
            .order_by(SubwayStation.sort)
            .all()
        )
        points, names = [], []
        for st in ordered:
            if st.lat is None or st.lng is None:
                continue
            points.append([st.lng, st.lat])
            names.append(st.station_name)
            entry = station_index.setdefault(st.station_name, {
                "name": st.station_name,
                "value": [st.lng, st.lat],
                "transfer": bool(st.is_transfer),
                "lines": [],
            })
            if line.line_name not in entry["lines"]:
                entry["lines"].append(line.line_name)

        line_payload.append({
            "name": line.line_name,
            "color": line.line_color or FALLBACK_COLOR,
            "soft_color": line_color(line.line_name),
            "points": points,
            "stations": names,
        })

    stations = sorted(station_index.values(), key=lambda s: (not s["transfer"], s["name"]))
    return {
        "lines": line_payload,
        "stations": stations,
        "station_count": len(stations),
    }


def route_highlight(result):
    """从规划结果里取出地铁段的站点顺序，供地图高亮。"""
    if not result or not result.get("found"):
        return []
    names = []
    for seg in result.get("segments", []):
        if seg.get("kind") != "地铁":
            continue
        for name in seg.get("stations", []):
            if not names or names[-1] != name:
                names.append(name)
    return names
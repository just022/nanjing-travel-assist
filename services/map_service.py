# services/map_service.py
# 出行板块的城市地图数据：地铁线网坐标、站点汇总、景点打点、规划路径高亮
from models.food import FoodSpecialty
from models.spot import ScenicSpot
from models.subway import SubwayLine, SubwayStation

# 地图线路配色：库里的官方色相太接近（1 号线红、7 号线粉，3 号线橙、10 号线棕），
# 直接压低饱和度后会糊成一片，这里按城市 + 线路固定一套区分度够、又同为低饱和的色值。
CITY_LINE_COLORS = {
    "nanjing": {
        "1号线": "#7f93a6",   # 雾蓝
        "2号线": "#c08d80",   # 陶土红
        "3号线": "#8fa886",   # 苔绿
        "4号线": "#9d8fb0",   # 灰紫
        "10号线": "#b9a079",  # 驼
        "7号线": "#c9a0ae",   # 灰粉
    },
    "xiamen": {
        "1号线": "#7f93a6",   # 雾蓝（跨海线）
        "2号线": "#8fa886",   # 苔绿
        "3号线": "#c08d80",   # 陶土红
    },
}
FALLBACK_COLOR = "#bfa091"

# 各城市底图（ECharts registerMap 用），均放在 static/geo 下，离线可用
CITY_GEO = {
    "nanjing": "nanjing.json",
    "xiamen": "xiamen.json",
}

# 部分景点的「最近站点」填的是公交站、索道或未收录的定制名，
# 地图上按就近的地铁站归位（不改库，避免影响既有查询与推荐逻辑）。
CITY_STATION_ALIAS = {
    "nanjing": {
        "中山陵": "苜蓿园",
        "明孝陵": "苜蓿园",
        "紫金山索道": "下马坊",
        "紫金山天文台": "下马坊",
        "玄武湖公园": "玄武门",
        "莫愁湖公园": "莫愁湖",
        "武定门": "夫子庙",
        "热河南路": "建宁路",
        "阅江楼": "建宁路",
    },
    "xiamen": {
        "厦门轮渡": "镇海路",
        "轮渡码头": "镇海路",
        "厦大": "镇海路",
        "厦门大学": "镇海路",
        "曾厝垵": "镇海路",
    },
}

# 落在主城视野外、地图上不展示的景点
CITY_MAP_SKIP = {
    "nanjing": ("高淳",),
    "xiamen": (),
}


def resolve_station(name, station_index, city_code="nanjing"):
    """把景点上的站点名解析成地图里真实存在的站点名。"""
    if not name:
        return None
    if name in station_index:
        return name
    alias = CITY_STATION_ALIAS.get(city_code, {}).get(name)
    if alias and alias in station_index:
        return alias
    stripped = name.replace("公园", "")
    if stripped in station_index:
        return stripped
    return None


def line_color(line_name, city_code="nanjing"):
    return CITY_LINE_COLORS.get(city_code, {}).get(line_name, FALLBACK_COLOR)


def geo_file(city_code="nanjing"):
    return CITY_GEO.get(city_code, "nanjing.json")


def get_map_data(city_code="nanjing"):
    """返回地图渲染所需的全部数据（经纬度为 [lng, lat] 顺序，直接给 ECharts 用）。"""
    lines = SubwayLine.query.filter_by(city_code=city_code).order_by(SubwayLine.id).all()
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
            "soft_color": line_color(line.line_name, city_code),
            "points": points,
            "stations": names,
        })

    stations = sorted(station_index.values(), key=lambda s: (not s["transfer"], s["name"]))
    return {
        "city_code": city_code,
        "geo_file": geo_file(city_code),
        "lines": line_payload,
        "stations": stations,
        "spots": _spot_points(station_index, city_code),
        "foods": _food_points(station_index, city_code),
        "station_count": len(stations),
    }


def _food_points(station_index, city_code="nanjing"):
    """美食打点：沿用「最近地铁站」，用于站点面板里列出这站能吃什么。"""
    points = []
    for food in FoodSpecialty.query.filter_by(city_code=city_code).order_by(FoodSpecialty.sort).all():
        st_name = resolve_station(food.nearest_station, station_index, city_code)
        if not st_name:
            continue
        points.append({
            "id": food.id,
            "name": food.food_name,
            "station": st_name,
        })
    return points


def _spot_points(station_index, city_code="nanjing"):
    """景点打点。

    有真实经纬度的用真实位置；没有的退回到「最近地铁站」的坐标，
    并用 approx 标记，前端据此在说明里注明是按最近站点定位的。
    """
    points = []
    skip = CITY_MAP_SKIP.get(city_code, ())
    for spot in ScenicSpot.query.filter_by(city_code=city_code).order_by(ScenicSpot.id).all():
        if any(k in spot.spot_name for k in skip):
            continue
        if spot.lat is not None and spot.lng is not None:
            points.append({
                "id": spot.id,
                "name": spot.spot_name,
                "value": [spot.lng, spot.lat],
                "approx": False,
                "station": spot.nearest_station,
                "key": resolve_station(spot.nearest_station, station_index, city_code),
            })
            continue
        st_name = resolve_station(spot.nearest_station, station_index, city_code)
        if not st_name:
            continue
        points.append({
            "id": spot.id,
            "name": spot.spot_name,
            "value": station_index[st_name]["value"],
            "approx": True,
            "station": st_name,
            "key": st_name,
        })
    return points


def route_highlight(result):
    """从规划结果里取出完整行程的站点顺序，供地图高亮。

    地铁段用实线画，公交段用虚线连，二者都并入同一条 path，
    这样地图上的起点、终点和用户选择的站点始终一致。
    """
    if not result or not result.get("found"):
        return {"path": [], "bus_hops": []}
    path, hops = [], []
    for seg in result.get("segments", []):
        stations = seg.get("stations") or []
        if not stations:
            continue
        if seg.get("kind") == "公交" and len(stations) >= 2:
            hops.append([stations[0], stations[-1]])
        for name in stations:
            if not path or path[-1] != name:
                path.append(name)
    return {"path": path, "bus_hops": hops}
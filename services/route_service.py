# services/route_service.py
import heapq
from models.subway import SubwayLine, SubwayStation
from models.bus import BusLine, BusStation
from models.city import City

# 城市编码 -> 城市名称 的兜底映射（数据库 city 表未灌入时使用）
DEFAULT_CITY_NAME = {"nanjing": "南京"}


def get_cities():
    """返回可选城市列表（已收录的优先），供页面下拉。"""
    cities = City.query.order_by(City.id).all()
    if cities:
        return [c.to_dict() for c in cities]
    return [{"code": code, "name": name, "enabled": True}
            for code, name in DEFAULT_CITY_NAME.items()]


def get_city_name(code):
    """根据城市编码取城市名。"""
    if not code:
        code = "nanjing"
    city = City.query.filter_by(code=code).first()
    if city:
        return city.name
    return DEFAULT_CITY_NAME.get(code, code)


def city_available(code):
    """判断该城市是否已收录交通数据。"""
    if not code:
        code = "nanjing"
    city = City.query.filter_by(code=code).first()
    if city is None:
        # 表里没有记录时，默认南京可用
        return code in DEFAULT_CITY_NAME
    return bool(city.enabled)


# 出行耗时估算（分钟）：地铁/公交站间平均行驶 + 停站；换乘额外步行等待
# 最短路直接以这套分钟数为代价，地铁与公交的差异体现在站间耗时上
SUBWAY_MIN_PER_STATION = 2.5
BUS_MIN_PER_STATION = 4
BRT_MIN_PER_STATION = 2.4  # BRT 走专用道、站距大，比普通公交快
TRANSFER_PENALTY_MIN = 6  # 每次换乘步行 + 等待
WALK_MIN = 5  # 起点/终点到站点的步行预留


def _bus_minutes(line_name, kind):
    """按线路类型取站间耗时：BRT 用专用道速度，普通公交按路面速度。"""
    if kind == "地铁":
        return SUBWAY_MIN_PER_STATION
    if line_name and "BRT" in line_name.upper():
        return BRT_MIN_PER_STATION
    return BUS_MIN_PER_STATION

# 票价简化规则（南京公交/地铁起步价，毕设演示用）
BUS_FARE = 2  # 公交统一 2 元
SUBWAY_BASE_FARE = 2  # 地铁起步 2 元（含 4 站以内）
SUBWAY_FARE_PER = 1  # 超出起步后每 4 站加 1 元


def _estimate_duration(segments, total_stations):
    """按分段类型估算全程耗时（分钟），返回取整后的分钟数。"""
    minutes = WALK_MIN
    for seg in segments:
        n = max(len(seg["stations"]) - 1, 0)
        minutes += n * _bus_minutes(seg.get("line_name"), seg["kind"])
    transfer_count = len(segments) - 1
    minutes += transfer_count * TRANSFER_PENALTY_MIN
    return max(round(minutes), total_stations + 2)


def _estimate_fare(segments):
    """简化估算票价：公交 2 元/段；地铁按站数分段计价。返回 (票价区间文本, 估算金额)。"""
    subway_segs = [s for s in segments if s["kind"] == "地铁"]
    bus_segs = [s for s in segments if s["kind"] == "公交"]
    fare = 0
    for seg in subway_segs:
        n = max(len(seg["stations"]) - 1, 0)
        fare += SUBWAY_BASE_FARE + (n // 4) * SUBWAY_FARE_PER
    fare += len(bus_segs) * BUS_FARE
    if fare <= 0:
        return "-", 0
    return f"约 {fare} 元", fare


def _build_graph(city_code="nanjing"):
    """
    基于数据库构建「地铁 + 公交」混合出行图（只取指定城市的数据）：
    - station_lines: 站点名 -> {线路标识: 线路名称}
    - adj: 邻接表，adj[a][b] = {线路标识: 该段乘车分钟数}
    同一名称站点视为同一节点，地铁与公交在此自然换乘。
    每段都带所属线路，便于把换乘代价算进最短路，避免"站数少但换乘两次"的绕路。
    """
    station_lines = {}
    adj = {}

    def _add_edge(a, b, key, line_name, minutes):
        if a == b:
            return
        adj.setdefault(a, {}).setdefault(b, {})[key] = minutes
        adj.setdefault(b, {}).setdefault(a, {})[key] = minutes
        station_lines.setdefault(a, {})[key] = line_name
        station_lines.setdefault(b, {})[key] = line_name

    # 地铁（限定城市）
    subway_lines = SubwayLine.query.filter_by(city_code=city_code).order_by(SubwayLine.id).all()
    line_ids = [ln.id for ln in subway_lines]
    subway = (
        SubwayStation.query
        .filter(SubwayStation.line_id.in_(line_ids))
        .order_by(SubwayStation.line_id, SubwayStation.sort)
        .all()
        if line_ids else []
    )
    line_names = {ln.id: ln.line_name for ln in subway_lines}
    lines = {}
    for st in subway:
        lines.setdefault(st.line_id, []).append(st.station_name)
        adj.setdefault(st.station_name, {})
        station_lines.setdefault(st.station_name, {})
    for line_id, names in lines.items():
        key = f"地铁:{line_id}"
        for i in range(len(names) - 1):
            _add_edge(names[i], names[i + 1], key, line_names.get(line_id, "地铁"), SUBWAY_MIN_PER_STATION)

    # 公交（按 line_id 取站点序列）
    bus_lines = BusLine.query.filter_by(city_code=city_code).order_by(BusLine.id).all()
    if bus_lines:
        bus_ids = [bl.id for bl in bus_lines]
        bus_stations = BusStation.query.filter(BusStation.line_id.in_(bus_ids)).all()
        bus_map = {}
        for bs in bus_stations:
            bus_map.setdefault(bs.line_id, []).append(bs)
        for bl in bus_lines:
            seq = sorted(bus_map.get(bl.id, []), key=lambda x: x.sort)
            names = [s.station_name for s in seq]
            key = f"公交:{bl.id}"
            for name in names:
                adj.setdefault(name, {})
                station_lines.setdefault(name, {})
            for i in range(len(names) - 1):
                _add_edge(names[i], names[i + 1], key, bl.line_name,
                          _bus_minutes(bl.line_name, "公交"))

    return station_lines, adj


def _line_label(line_key):
    """线路标识 -> 展示名（地铁/公交）。"""
    if not line_key:
        return "未知线路"
    kind, _ = line_key.split(":", 1)
    return "地铁" if kind == "地铁" else "公交"


def _build_segment(line_key, stations, station_lines, bus_times):
    """组装一个乘行分段，附带线路名、类型、站数与公交首末班。"""
    kind = _line_label(line_key)
    line_name = station_lines[stations[0]].get(line_key, "未知线路")
    seg = {
        "line_name": line_name,
        "kind": kind,
        "stations": stations,
        "station_count": max(len(stations) - 1, 0),
    }
    if kind == "公交" and line_key:
        _, bus_id = line_key.split(":", 1)
        times = bus_times.get(int(bus_id))
        if times:
            seg["first_time"], seg["last_time"] = times
    return seg


def find_station(name, city_code="nanjing"):
    """精确匹配站点，找不到时兼容多写/少写一个「站」字，仍找不到返回 None。"""
    if not name:
        return None
    line_ids = [ln.id for ln in SubwayLine.query.filter_by(city_code=city_code).all()]
    if not line_ids:
        return None
    name = name.strip()
    names = [name]
    if name.endswith("站") and len(name) > 1:
        names.append(name[:-1])
    else:
        names.append(name + "站")
    return SubwayStation.query.filter(
        SubwayStation.station_name.in_(names),
        SubwayStation.line_id.in_(line_ids),
    ).first()


def _match_station(name, station_lines):
    """在已建好的线网里宽松匹配站名，兼容用户多写/少写一个「站」字。"""
    name = (name or "").strip()
    if not name:
        return None
    if name in station_lines:
        return name
    variants = []
    if name.endswith("站") and len(name) > 1:
        variants.append(name[:-1])
    else:
        variants.append(name + "站")
    for word in ("地铁站", "车站"):
        if name.endswith(word):
            variants.append(name[: -len(word)])
    for v in variants:
        if v in station_lines:
            return v
    return None


def plan_route(origin, destination, city_code="nanjing"):
    """
    BFS 求起点到终点的最短站点路径（地铁 + 公交混合）。
    返回 dict：found / origin / destination / path / segments /
              total_stations / transfer_count / message / city_name
    """
    origin = (origin or "").strip()
    destination = (destination or "").strip()
    city_name = get_city_name(city_code)

    if not city_available(city_code):
        return {
            "found": False,
            "message": f"「{city_name}」的交通数据暂未收录，敬请期待。",
            "city_name": city_name,
        }

    if not origin or not destination:
        return {"found": False, "message": "请选择起点和终点", "city_name": city_name}

    if origin == destination:
        return {"found": False, "message": "起点和终点不能相同", "city_name": city_name}

    station_lines, adj = _build_graph(city_code)

    origin_matched = _match_station(origin, station_lines)
    destination_matched = _match_station(destination, station_lines)

    if not origin_matched:
        return {"found": False, "message": f"未找到站点「{origin}」，请核对名称", "city_name": city_name}
    if not destination_matched:
        return {"found": False, "message": f"未找到站点「{destination}」，请核对名称", "city_name": city_name}

    origin, destination = origin_matched, destination_matched
    if origin == destination:
        return {"found": False, "message": "起点和终点不能相同", "city_name": city_name}

    # Dijkstra：以「乘车时间 + 换乘代价」为代价，状态里带上当前所在线路
    start_state = (origin, "")
    dist = {start_state: 0.0}
    prev = {start_state: None}
    pq = [(0.0, origin, "")]

    while pq:
        cur_dist, cur, cur_line = heapq.heappop(pq)
        if cur_dist > dist.get((cur, cur_line), float("inf")):
            continue
        if cur == destination:
            break
        for nxt, line_map in adj.get(cur, {}).items():
            for line_key, minutes in line_map.items():
                extra = 0 if (not cur_line or line_key == cur_line) else TRANSFER_PENALTY_MIN
                nd = cur_dist + minutes + extra
                state = (nxt, line_key)
                if nd < dist.get(state, float("inf")):
                    dist[state] = nd
                    prev[state] = (cur, cur_line)
                    heapq.heappush(pq, (nd, nxt, line_key))

    if not any(st == destination for st, _ in dist):
        return {"found": False, "message": "当前线路数据中暂无可达路线", "city_name": city_name}

    # 取到达终点代价最小的那个「终点 + 线路」状态
    best_state = min(
        ((st, ln) for st, ln in dist if st == destination),
        key=lambda s: dist[s],
    )

    # 回溯「站点 + 线路」序列
    states = []
    cur_state = best_state
    while cur_state is not None:
        states.append(cur_state)
        cur_state = prev[cur_state]
    states.reverse()
    path = [st for st, _ in states]

    # 公交运营时间映射（供分段展示首末班提示）
    bus_times = {
        bl.id: (bl.first_time, bl.last_time)
        for bl in BusLine.query.filter_by(city_code=city_code).all()
    }

    # 分段：直接按回溯出的线路序列切分
    segments = []
    current_line = None
    segment_stations = [path[0]]

    for i in range(1, len(path)):
        line_key = states[i][1]
        if current_line is None:
            current_line = line_key
        elif line_key != current_line:
            segments.append(_build_segment(current_line, segment_stations, station_lines, bus_times))
            current_line = line_key
            segment_stations = [path[i - 1]]

        segment_stations.append(path[i])

    segments.append(_build_segment(current_line, segment_stations, station_lines, bus_times))

    transfer_count = len(segments) - 1
    total_stations = len(path) - 1
    duration_min = _estimate_duration(segments, total_stations)
    fare_text, fare_value = _estimate_fare(segments)

    # 换乘指引：逐段说明在哪站换乘哪条线
    guides = []
    for idx, seg in enumerate(segments):
        if idx == 0:
            guides.append(f"在 {path[0]} 站乘坐 {seg['line_name']}")
        else:
            prev_seg = segments[idx - 1]
            guides.append(f"在 {seg['stations'][0]} 站由 {prev_seg['line_name']} 换乘 {seg['line_name']}")
    guides.append(f"在 {path[-1]} 站下车后步行前往目的地")

    return {
        "found": True,
        "origin": origin,
        "destination": destination,
        "path": path,
        "segments": segments,
        "total_stations": total_stations,
        "transfer_count": transfer_count,
        "duration_min": duration_min,
        "fare_text": fare_text,
        "fare_value": fare_value,
        "guides": guides,
        "message": f"共 {total_stations} 站，换乘 {transfer_count} 次，约 {duration_min} 分钟，{fare_text}",
        "city_name": city_name,
    }


def all_station_names(city_code="nanjing"):
    """返回全部可选站点名（地铁 + 公交），供页面下拉。城市未收录时返回空。"""
    if not city_available(city_code):
        return []
    names = []
    seen = set()
    line_ids = [ln.id for ln in SubwayLine.query.filter_by(city_code=city_code).all()]
    subway_q = SubwayStation.query
    if line_ids:
        subway_q = subway_q.filter(SubwayStation.line_id.in_(line_ids))
    else:
        subway_q = None
    if subway_q is not None:
        for st in subway_q.order_by(SubwayStation.station_name).all():
            if st.station_name not in seen:
                seen.add(st.station_name)
                names.append(st.station_name)
    bus_ids = [bl.id for bl in BusLine.query.filter_by(city_code=city_code).all()]
    if bus_ids:
        for bs in BusStation.query.filter(BusStation.line_id.in_(bus_ids)).order_by(BusStation.station_name).all():
            if bs.station_name not in seen:
                seen.add(bs.station_name)
                names.append(bs.station_name)
    return sorted(names)

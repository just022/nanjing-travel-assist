# services/bus_service.py
from models.bus import BusLine, BusStation


def get_all_bus_lines(city_code="nanjing"):
    """获取指定城市的公交线路。"""
    return BusLine.query.filter_by(city_code=city_code).order_by(BusLine.id).all()


def search_bus_lines(keyword, city_code="nanjing"):
    """按线路名模糊搜索（限定城市）。"""
    if not keyword:
        return []
    return BusLine.query.filter(
        BusLine.city_code == city_code,
        BusLine.line_name.like(f"%{keyword}%"),
    ).order_by(BusLine.line_name).all()


def get_bus_detail(line_id):
    """获取单条线路及其站点序列。"""
    line = BusLine.query.get(line_id)
    if not line:
        return None, []
    stations = BusStation.query.filter_by(line_id=line_id).order_by(BusStation.sort).all()
    return line, [s.station_name for s in stations]


def bus_line_count(city_code="nanjing"):
    return BusLine.query.filter_by(city_code=city_code).count()
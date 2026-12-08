# services/subway_service.py
from models.subway import SubwayLine, SubwayStation


def get_all_lines(city_code="nanjing"):
    """获取指定城市的地铁线路，按 id 排序。"""
    return SubwayLine.query.filter_by(city_code=city_code).order_by(SubwayLine.id).all()


def get_stations_by_line(line_id):
    """按线路 id 获取站点，按站点顺序排序。"""
    return SubwayStation.query.filter_by(line_id=line_id).order_by(SubwayStation.sort).all()


def search_stations(keyword, city_code="nanjing"):
    """按站点名模糊搜索（限定城市）。"""
    if not keyword:
        return []
    line_ids = [ln.id for ln in SubwayLine.query.filter_by(city_code=city_code).all()]
    if not line_ids:
        return []
    return SubwayStation.query.filter(
        SubwayStation.station_name.like(f"%{keyword}%"),
        SubwayStation.line_id.in_(line_ids),
    ).order_by(SubwayStation.station_name).all()


def get_line_map(city_code="nanjing"):
    """返回线路图所需结构：线路 -> 站点序列（含线路颜色、名称）。"""
    return [ln.to_dict() for ln in get_all_lines(city_code)]
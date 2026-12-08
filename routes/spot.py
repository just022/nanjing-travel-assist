# routes/spot.py
from flask import Blueprint, render_template, abort, request
from services import spot_service, recommend_service, route_service

spot_bp = Blueprint("spot", __name__, url_prefix="/spot")

# 列表页城市切换：只展示已收录交通数据的城市
LIST_CITIES = [("nanjing", "南京"), ("xiamen", "厦门")]


@spot_bp.route('/')
def spot_index():
    city_code = (request.args.get("city") or "nanjing").strip()
    if city_code not in dict(LIST_CITIES):
        city_code = "nanjing"
    spots = spot_service.get_all_spots(city_code)
    return render_template(
        "spot.html",
        spots=spots,
        cities=LIST_CITIES,
        city_code=city_code,
        city_name=dict(LIST_CITIES)[city_code],
    )


@spot_bp.route('/<int:spot_id>')
def spot_detail(spot_id):
    spot = spot_service.get_spot_detail(spot_id)
    if not spot:
        abort(404)

    origin = request.args.get("origin", "").strip()
    # 景点属于哪个城市，就用哪个城市的站点与线网
    city_code = spot.city_code or "nanjing"
    stations = route_service.all_station_names(city_code)
    spot_route = None
    if origin:
        spot_route = recommend_service.plan_to_spot(spot.spot_name, origin, city_code=city_code)

    return render_template(
        "spot_detail.html",
        spot=spot,
        stations=stations,
        origin=origin,
        spot_route=spot_route,
        city_code=city_code,
        city_name=route_service.get_city_name(city_code),
    )
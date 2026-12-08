from flask import Blueprint, render_template
from services import food_service, overview_service, spot_service

main_bp = Blueprint("main", __name__)

# 首页推荐按城市配额取，避免被单一城市的库序占满
HOME_SPOT_PLAN = [("nanjing", 3), ("xiamen", 3)]
HOME_FOOD_PLAN = [("nanjing", 2), ("xiamen", 2)]


def _mixed_spots():
    spots = []
    for city, quota in HOME_SPOT_PLAN:
        spots.extend(spot_service.get_all_spots(city)[:quota])
    return spots


def _mixed_foods():
    foods = []
    for city, quota in HOME_FOOD_PLAN:
        foods.extend(food_service.get_featured(quota, city))
    return foods


@main_bp.route('/')
def index():
    stats = overview_service.get_stats()
    picks = overview_service.get_today_picks(2)
    return render_template("index.html", spots=_mixed_spots(), foods=_mixed_foods(),
                           stats=stats, picks=picks,
                           city_names={"nanjing": "南京", "xiamen": "厦门"})
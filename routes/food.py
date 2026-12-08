# routes/food.py
from flask import Blueprint, abort, render_template, request

from services import food_service

food_bp = Blueprint("food", __name__, url_prefix="/food")

LIST_CITIES = [("nanjing", "南京"), ("xiamen", "厦门")]


@food_bp.route('/')
def food_index():
    city_code = (request.args.get("city") or "nanjing").strip()
    if city_code not in dict(LIST_CITIES):
        city_code = "nanjing"
    category = (request.args.get("category") or "").strip()
    foods = food_service.get_foods(category, city_code)
    return render_template(
        "food.html",
        foods=foods,
        category=category,
        categories=food_service.category_counts(city_code),
        total=food_service.total_count(city_code),
        daily_plan=food_service.get_daily_plan(city_code),
        cities=LIST_CITIES,
        city_code=city_code,
        city_name=dict(LIST_CITIES)[city_code],
    )


@food_bp.route('/<int:food_id>')
def food_detail(food_id):
    food = food_service.get_food(food_id)
    if not food:
        abort(404)
    city_code = food.city_code or "nanjing"
    related = [
        f for f in food_service.get_foods(food.category, city_code)
        if f.id != food.id
    ][:3]
    return render_template(
        "food_detail.html",
        food=food,
        related=related,
        city_code=city_code,
        city_name=dict(LIST_CITIES).get(city_code, "南京"),
    )
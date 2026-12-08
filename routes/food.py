# routes/food.py
from flask import Blueprint, abort, render_template, request

from services import food_service

food_bp = Blueprint("food", __name__, url_prefix="/food")


@food_bp.route('/')
def food_index():
    category = (request.args.get("category") or "").strip()
    foods = food_service.get_foods(category)
    return render_template(
        "food.html",
        foods=foods,
        category=category,
        categories=food_service.category_counts(),
        total=food_service.total_count(),
        daily_plan=food_service.get_daily_plan(),
    )


@food_bp.route('/<int:food_id>')
def food_detail(food_id):
    food = food_service.get_food(food_id)
    if not food:
        abort(404)
    related = [
        f for f in food_service.get_foods(food.category)
        if f.id != food.id
    ][:3]
    return render_template("food_detail.html", food=food, related=related)
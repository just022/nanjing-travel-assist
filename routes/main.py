# routes/main.py
from flask import Blueprint, render_template
from services import food_service, overview_service, spot_service

main_bp = Blueprint("main", __name__)


@main_bp.route('/')
def index():
    spots = spot_service.get_all_spots()[:6]
    foods = food_service.get_featured(4)
    stats = overview_service.get_stats()
    picks = overview_service.get_today_picks(2)
    return render_template("index.html", spots=spots, foods=foods,
                           stats=stats, picks=picks)
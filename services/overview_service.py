# services/overview_service.py
# 首页概览：数据统计条 + 今日推荐（按日期固定，刷新不变）
import random
from datetime import date

from models import BusLine, FoodSpecialty, ScenicSpot, SubwayStation


def get_stats():
    """首页数据条：四个最能体现收录规模的数字。"""
    return [
        {"value": ScenicSpot.query.count(), "unit": "处", "label": "热门景点"},
        {"value": FoodSpecialty.query.count(), "unit": "道", "label": "本地美食"},
        {"value": SubwayStation.query.count(), "unit": "座", "label": "地铁车站"},
        {"value": BusLine.query.count(), "unit": "条", "label": "公交线路"},
    ]


def _spot_pick(spot):
    sub = " · ".join(x for x in (spot.ticket, spot.duration) if x) or "景区详情"
    return {
        "kind": "景点",
        "title": spot.spot_name,
        "sub": sub,
        "image": spot.image,
        "url": f"/spot/{spot.id}",
    }


def _food_pick(food):
    sub = f"{food.price} · {food.flavor}"
    return {
        "kind": "美食",
        "title": food.food_name,
        "sub": sub,
        "image": food.image,
        "url": f"/food/{food.id}",
    }


def get_today_picks(n=2):
    """今日推荐：用当天日期做随机种子，同一天内刷新结果不变。"""
    pool = [_spot_pick(s) for s in ScenicSpot.query.all()]
    pool += [_food_pick(f) for f in FoodSpecialty.query.all()]
    if not pool:
        return []
    rnd = random.Random(int(date.today().strftime("%Y%m%d")))
    picks = []
    kinds = set()
    for item in rnd.sample(pool, len(pool)):
        if item["kind"] in kinds:      # 尽量景点与美食各一
            continue
        picks.append(item)
        kinds.add(item["kind"])
        if len(picks) >= n:
            return picks
    return picks or rnd.sample(pool, min(n, len(pool)))
# services/food_service.py
# 城市特色美食板块：分类筛选、详情查询、一日吃法建议
from models.food import FoodSpecialty

CATEGORIES = ["鸭味经典", "面点小吃", "甜品糕团", "时令硬菜", "茶饮"]

# 一日吃法：把已收录的菜品串成一条可执行的觅食动线
DAILY_PLAN = [
    {"slot": "早餐", "time": "07:30 — 09:00", "area": "夫子庙 · 老门东",
     "foods": ["什锦豆腐涝", "鸭油酥烧饼"], "station": "夫子庙",
     "note": "两样都在步行圈内，吃完顺势逛夫子庙。"},
    {"slot": "午餐", "time": "11:30 — 13:00", "area": "三山街 · 评事街",
     "foods": ["鸭血粉丝汤", "牛肉锅贴"], "station": "三山街",
     "note": "汤配锅贴是本地标准组合，人均 30 元上下。"},
    {"slot": "下午茶", "time": "15:00 — 16:30", "area": "老门东",
     "foods": ["赤豆元宵", "梅花糕"], "station": "夫子庙",
     "note": "甜咸各一样，边逛边吃，老门东巷子里就有现做的。"},
    {"slot": "晚餐", "time": "18:00 — 19:30", "area": "新街口 · 太平南路",
     "foods": ["盐水鸭", "清炖蟹粉狮子头"], "station": "新街口",
     "note": "一冷一热两道硬菜，适合坐下慢慢吃。"},
    {"slot": "带走", "time": "任意", "area": "雨花台 · 中山陵茶场",
     "foods": ["雨花茶"], "station": "雨花门",
     "note": "伴手礼首选，明前茶最紧俏。"},
]


# 首页精选：一个分类挑一样，覆盖汤、点、鸭、甜，比按库序取前四条有代表性
FEATURED = ["鸭血粉丝汤", "小笼汤包", "盐水鸭", "梅花糕"]

SORT_ORDER = {cat: i for i, cat in enumerate(CATEGORIES)}


def get_foods(category=None):
    q = FoodSpecialty.query
    if category and category in CATEGORIES:
        q = q.filter_by(category=category)
    rows = q.all()
    return sorted(rows, key=lambda f: (SORT_ORDER.get(f.category, 99), f.sort or 0, f.id))


def get_featured(n=4):
    """首页精选：按 FEATURED 顺序取，不足时用其余菜品补足。"""
    index = {f.food_name: f for f in FoodSpecialty.query.all()}
    picked = [index[name] for name in FEATURED if name in index]
    if len(picked) < n:
        chosen = {f.id for f in picked}
        for f in get_foods():
            if f.id not in chosen:
                picked.append(f)
                chosen.add(f.id)
            if len(picked) >= n:
                break
    return picked[:n]


def get_food(food_id):
    return FoodSpecialty.query.get(food_id)


def category_counts():
    """返回 [(分类, 数量)]，只统计已收录的分类，保持固定顺序。"""
    counts = []
    for cat in CATEGORIES:
        n = FoodSpecialty.query.filter_by(category=cat).count()
        if n:
            counts.append((cat, n))
    return counts


def total_count():
    return FoodSpecialty.query.count()


def get_daily_plan():
    """一日吃法：把建议里的菜名换成数据库里的记录，方便前端直接链接。"""
    index = {f.food_name: f for f in FoodSpecialty.query.all()}
    plan = []
    for step in DAILY_PLAN:
        dishes = [index[name] for name in step["foods"] if name in index]
        plan.append({
            "slot": step["slot"],
            "time": step["time"],
            "area": step["area"],
            "station": step["station"],
            "note": step["note"],
            "dishes": dishes,
        })
    return plan
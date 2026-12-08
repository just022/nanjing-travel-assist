# services/food_service.py
# 城市特色美食板块：按城市配置分类顺序、精选与一日吃法
from models.food import FoodSpecialty

CITY_NAME = {"nanjing": "南京", "xiamen": "厦门"}

# 每个城市一套分类顺序：菜品分类不同，不能共用一套排序
CITY_CATEGORIES = {
    "nanjing": ["鸭味经典", "面点小吃", "甜品糕团", "时令硬菜", "茶饮"],
    "xiamen": ["古早小吃", "面食汤羹", "海鲜硬菜", "甜汤茶点"],
}

# 一日吃法：把已收录的菜品串成一条可执行的觅食动线
CITY_DAILY_PLAN = {
    "nanjing": [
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
    ],
    "xiamen": [
        {"slot": "早餐", "time": "07:00 — 08:30", "area": "中山路 · 八市",
         "foods": ["面线糊", "花生汤"], "station": "镇海路",
         "note": "两样都在步行圈里，吃完顺势逛骑楼老街。"},
        {"slot": "午餐", "time": "11:30 — 13:00", "area": "八市 · 开禾路",
         "foods": ["沙茶面", "五香卷"], "station": "镇海路",
         "note": "一碗面配一份炸物，人均 30 元出头。"},
        {"slot": "下午茶", "time": "15:00 — 16:30", "area": "沙坡尾 · 中山路",
         "foods": ["石花冻", "马蹄酥"], "station": "镇海路",
         "note": "避风坞边坐下来，冰的配酥的，正好歇脚。"},
        {"slot": "晚餐", "time": "18:00 — 19:30", "area": "八市海鲜排档",
         "foods": ["白灼小管", "炒海瓜子"], "station": "镇海路",
         "note": "现买现做，海鲜按斤称，适合几个人一起吃。"},
        {"slot": "带走", "time": "任意", "area": "中山路 · 八市",
         "foods": ["马蹄酥", "铁观音"], "station": "镇海路",
         "note": "一甜一茶，最稳的厦门伴手礼组合。"},
    ],
}

# 首页精选：一个分类挑一样，比按库序取前几条有代表性
CITY_FEATURED = {
    "nanjing": ["鸭血粉丝汤", "小笼汤包", "盐水鸭", "梅花糕"],
    "xiamen": ["沙茶面", "土笋冻", "海蛎煎", "花生汤"],
}


def city_name(city_code="nanjing"):
    return CITY_NAME.get(city_code, "南京")


def categories(city_code="nanjing"):
    return CITY_CATEGORIES.get(city_code, CITY_CATEGORIES["nanjing"])


def _sort_order(city_code):
    return {cat: i for i, cat in enumerate(categories(city_code))}


def get_foods(category=None, city_code="nanjing"):
    cats = categories(city_code)
    q = FoodSpecialty.query.filter_by(city_code=city_code)
    if category and category in cats:
        q = q.filter_by(category=category)
    order = _sort_order(city_code)
    return sorted(q.all(), key=lambda f: (order.get(f.category, 99), f.sort or 0, f.id))


def get_featured(n=4, city_code="nanjing"):
    """首页精选：按各城市指定顺序取，不足时用其余菜品补足。"""
    index = {f.food_name: f for f in FoodSpecialty.query.filter_by(city_code=city_code).all()}
    picked = [index[name] for name in CITY_FEATURED.get(city_code, []) if name in index]
    if len(picked) < n:
        chosen = {f.id for f in picked}
        for f in get_foods(city_code=city_code):
            if f.id not in chosen:
                picked.append(f)
                chosen.add(f.id)
            if len(picked) >= n:
                break
    return picked[:n]


def get_food(food_id):
    return FoodSpecialty.query.get(food_id)


def category_counts(city_code="nanjing"):
    """返回 [(分类, 数量)]，只统计已收录的分类，保持固定顺序。"""
    counts = []
    for cat in categories(city_code):
        n = FoodSpecialty.query.filter_by(city_code=city_code, category=cat).count()
        if n:
            counts.append((cat, n))
    return counts


def total_count(city_code="nanjing"):
    return FoodSpecialty.query.filter_by(city_code=city_code).count()


def get_daily_plan(city_code="nanjing"):
    """一日吃法：把建议里的菜名换成数据库里的记录，方便前端直接链接。"""
    index = {f.food_name: f for f in FoodSpecialty.query.filter_by(city_code=city_code).all()}
    plan = []
    for step in CITY_DAILY_PLAN.get(city_code, CITY_DAILY_PLAN["nanjing"]):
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
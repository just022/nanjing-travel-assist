"""后台重试抓取景点坐标：Overpass 镜像不稳定，成功一次即写库。

范围只取主城（31.85-32.30, 118.55-119.05），一次抓回 tourism/historic 地物，
再按名称与 scenic_spot 匹配，写入 lat/lng。最多重试 12 轮、每轮间隔 40 秒。
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from app import app
from models import db

BBOX = "31.85,118.55,32.30,119.05"
QUERY = (
    '[out:json][timeout:180];('
    f'nwr["tourism"~"^(attraction|museum|viewpoint)$"]({BBOX});'
    f'nwr["historic"~"^(monument|memorial|archaeological_site|castle)$"]({BBOX});'
    f'nwr["leisure"="park"]["name"]({BBOX});'
    f'nwr["amenity"="university"]["name"]({BBOX});'
    ");out center;"
)
MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nchc.org.tw/api/interpreter",
    "https://overpass.osm.jp/api/interpreter",
]
CACHE = os.path.join("sql", "_osm_poi.json")
LOG = os.path.join("sql", "_osm_poi.log")

PREFER = {
    "夫子庙·秦淮河": "夫子庙",
    "中山陵": "中山陵音乐台",
    "南京博物院": "南京博物院",
    "总统府": "总统府",
    "玄武湖公园": "玄武湖公园",
    "老门东": "老门东牌坊",
    "牛首山": "牛首烟岚",
    "莫愁湖公园": "莫愁湖公园",
    "大报恩寺遗址公园": "大报恩寺",
    "阅江楼": "阅江楼",
    "雨花台风景区": "雨花台风景名胜区",
    "南京大学·鼓楼校区": "南京大学(鼓楼校区)",
    "大报恩寺·南京城墙（中华门瓮城）": "中华门",
    "南京鱼嘴湿地公园": "南京鱼嘴湿地公园",
}
BAD = ("停车场", "入口", "出口", "售票", "酒店", "饭店", "餐厅", "商店", "厕所", "码头", "管理处", "游客中心", "地铁站")


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def fetch_once():
    for url in MIRRORS:
        try:
            req = urllib.request.Request(
                url, data=QUERY.encode("utf-8"),
                headers={"User-Agent": "nanjing-travel-bys/1.0", "Content-Type": "text/plain"},
                method="POST")
            with urllib.request.urlopen(req, timeout=200) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            if not raw.lstrip().startswith("{"):
                raise RuntimeError("非 JSON 返回")
            data = json.loads(raw)
            if len(data.get("elements", [])) < 50:
                raise RuntimeError(f"结果过少({len(data.get('elements', []))})")
            log(f"成功 {url.split('//')[1].split('/')[0]} 元素 {len(data['elements'])}")
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return data
        except Exception as e:
            log(f"失败 {url.split('//')[1].split('/')[0]}: {str(e)[:70]}")
    return None


def center_of(el):
    if el.get("lat") is not None:
        return el["lat"], el["lon"]
    c = el.get("center") or {}
    return (c.get("lat"), c.get("lon")) if c.get("lat") is not None else (None, None)


def import_to_db(data):
    items = []
    for el in data["elements"]:
        tags = el.get("tags") or {}
        name = tags.get("name") or ""
        if not name or any(b in name for b in BAD):
            continue
        lat, lon = center_of(el)
        if lat is None:
            continue
        items.append({"name": name, "lat": lat, "lon": lon})
    log(f"可用地物 {len(items)} 条")

    with app.app_context():
        spots = db.session.execute(text("SELECT id, spot_name FROM scenic_spot ORDER BY id")).fetchall()
        hit, miss = 0, []
        # 先清空，保证「未定位」的景点不会被上一版错误坐标残留
        db.session.execute(text("UPDATE scenic_spot SET lat=NULL, lng=NULL"))
        for sid, sname in spots:
            target = PREFER.get(sname)
            if not target:
                miss.append(sname)
                continue
            cands = [i for i in items if i["name"] == target]
            if not cands:
                # 名称带括号写法差异（全角/半角）时退回包含匹配
                cands = [i for i in items if target in i["name"]]
            if not cands:
                miss.append(sname)
                continue
            m = cands[0]
            db.session.execute(text("UPDATE scenic_spot SET lat=:la, lng=:lo WHERE id=:i"),
                               {"la": round(m["lat"], 6), "lo": round(m["lon"], 6), "i": sid})
            hit += 1
            log(f"  {sname} -> {m['name']} ({m['lat']:.4f},{m['lon']:.4f})")
        db.session.commit()
        log(f"写入 {hit} 个，未定位 {len(miss)} 个：{'、'.join(miss)}")
        return hit


def main():
    if os.path.exists(CACHE):
        log("已有缓存，直接导入")
        with open(CACHE, encoding="utf-8") as f:
            import_to_db(json.load(f))
        return
    for i in range(12):
        log(f"第 {i + 1} 轮")
        data = fetch_once()
        if data:
            import_to_db(data)
            return
        time.sleep(40)
    log("全部重试失败，放弃景点坐标")


if __name__ == "__main__":
    main()
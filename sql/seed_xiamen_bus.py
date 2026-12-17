# -*- coding: utf-8 -*-
"""灌入厦门公交线路（12 条，站序取自 OpenStreetMap route=bus 关系，已按坐标核对方向）。

幂等：先删 city_code='xiamen' 的旧线路与站点再插入。
用法：.venv\\Scripts\\python.exe sql/seed_xiamen_bus.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from models import db, BusLine, BusStation  # noqa: E402

CITY = "xiamen"

# (线路名, 起点, 终点, 首班, 末班, [站序])
LINES = [
    ("BRT快1线", "第一码头", "厦门北", "06:00", "22:30",
     ["第一码头", "开禾路口", "思北", "斗西路", "二市", "文灶", "厦门火车站", "莲坂", "龙山桥",
      "卧龙晓城", "东芳山庄", "蔡塘", "金山", "市政务服务中心", "双十中学", "县后", "T4候机楼",
      "嘉庚体育馆", "诚毅学院", "华侨大学", "大学城", "中科院", "厦门北"]),
    ("BRT快2线", "第一码头", "同安枢纽", "06:00", "21:30",
     ["第一码头", "开禾路口", "思北", "斗西路", "二市", "文灶", "厦门火车站", "莲坂", "龙山桥",
      "卧龙晓城", "东芳山庄", "蔡塘", "金山", "市政务服务中心", "双十中学", "县后", "T4候机楼",
      "凤林", "东垵", "后田", "东亭", "美峰", "蔡店", "潘涂", "滨海新城 (西柯) 枢纽", "官浔",
      "轻工食品园", "四口圳", "工业集中区", "第三医院", "城南", "同安枢纽"]),
    ("BRT快3线", "第一码头", "前埔枢纽", "06:00", "22:30",
     ["第一码头", "开禾路口", "思北", "斗西路", "二市", "文灶", "厦门火车站", "莲坂", "龙山桥",
      "卧龙晓城", "东芳山庄", "洪文", "前埔枢纽"]),
    ("BRT快6线", "前埔枢纽", "厦门北", "06:00", "22:00",
     ["前埔枢纽", "洪文", "蔡塘", "金山", "市政务服务中心", "双十中学", "县后", "T4候机楼",
      "嘉庚体育馆", "诚毅学院", "华侨大学", "大学城", "中科院", "厦门北"]),
    ("29路", "第一码头", "华林花园", "05:40", "22:30",
     ["第一码头", "鹭江道", "轮渡码头", "和平码头", "胡里山", "名仕", "珍珠湾", "小白鹭艺术中心",
      "曾厝垵", "曾山", "溪头下", "塔头", "海韵台", "黄厝海滨", "黄厝浴场", "椰风寨",
      "黄厝石胄头", "环岛东路", "会展南路口", "明发新城", "前埔村", "前埔南区", "华林花园"]),
    ("15路", "天湖苑", "石亭路口", "06:00", "22:00",
     ["天湖苑", "白鹭洲公园", "外国语学校", "厦门茶厂", "石亭路口"]),
    ("24路", "武警支队", "岳阳小区", "05:50", "22:30",
     ["武警支队", "太薇山庄", "宏山新村", "金山小区", "金山", "国际山庄", "太薇花园", "中医院",
      "中医院分院", "白果山", "岳阳花园", "文化宫", "文化艺术中心", "岳阳小区"]),
    ("101路", "东芳山庄", "文化艺术中心", "05:40", "22:20",
     ["东芳山庄", "卧龙西路口", "龙山桥", "莲坂北", "文化宫", "岳阳小区", "瑞景新村", "文化艺术中心"]),
    ("123路", "赤坡山", "公园东路", "06:00", "22:00",
     ["赤坡山", "古地石社", "蔡塘学校", "蔡塘广场", "公路征费中心", "泰和花园", "报业大厦", "吕厝",
      "宝龙中心", "莲坂北", "思明法院", "绿家园小区", "湖滨中学", "闽南大厦", "非矿", "普利大厦",
      "袁厝", "公园东路"]),
    ("656路", "闽南大厦", "岭兜佳园", "06:00", "21:30",
     ["闽南大厦", "思明法院", "莲前", "龙山桥", "卧龙西路口", "西林云顶", "东芳山庄", "蔡塘广场",
      "蔡塘学校", "古地石社", "赤坡山", "岭兜佳园"]),
    ("855路", "体育中心", "西林云顶", "06:10", "22:10",
     ["体育中心", "思明法院", "莲前", "龙山桥", "西林云顶"]),
    ("951路", "中埔", "顺承大厦", "05:50", "22:30",
     ["中埔", "马垅", "塘边", "SM城市广场", "武警支队", "岳阳花园", "莲岳路口", "松柏", "筼筜街道",
      "体育东村", "体育中心", "邮电大楼", "顺承大厦"]),
]


def main():
    app = create_app()
    with app.app_context():
        old = BusLine.query.filter_by(city_code=CITY).all()
        old_ids = [b.id for b in old]
        if old_ids:
            BusStation.query.filter(BusStation.line_id.in_(old_ids)).delete(synchronize_session=False)
            BusLine.query.filter(BusLine.id.in_(old_ids)).delete(synchronize_session=False)
            db.session.commit()

        total = 0
        for i, (name, start, end, first, last, seq) in enumerate(LINES):
            row = BusLine(
                city_code=CITY, line_name=name, start_station=start, end_station=end,
                stations=",".join(seq), first_time=first, last_time=last,
            )
            db.session.add(row)
            db.session.flush()
            for idx, st in enumerate(seq):
                db.session.add(BusStation(line_id=row.id, station_name=st, sort=idx))
            total += len(seq)
            print(f"  {name}: {len(seq)} 站  {start} → {end}")
        db.session.commit()
        print(f"公交：{len(LINES)} 条线 / {total} 站")

        names = {b.line_name for b in BusLine.query.filter_by(city_code=CITY).all()}
        print("库内厦门线路:", sorted(names))


if __name__ == "__main__":
    main()
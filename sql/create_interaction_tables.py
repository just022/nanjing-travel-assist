# 创建推荐行为与评论两张预留表（幂等，已存在则跳过）
# 用法：python sql/create_interaction_tables.py
import sys

sys.path.insert(0, r"E:\byys")

from app import app
from models import db, RecEvent, Comment

with app.app_context():
    engine = db.engine
    for model in (RecEvent, Comment):
        model.__table__.create(bind=engine, checkfirst=True)
        print(f"已就绪：{model.__tablename__}")

    from sqlalchemy import text
    with engine.connect() as conn:
        rows = conn.execute(text("SHOW TABLES LIKE '%comment%'")).fetchall()
        rows += conn.execute(text("SHOW TABLES LIKE 'rec_event'")).fetchall()
        print("库中匹配表：", [r[0] for r in rows])

        for tbl in ("rec_event", "comment"):
            cols = conn.execute(text(f"DESCRIBE {tbl}")).fetchall()
            print(f"\n[{tbl}] {len(cols)} 列")
            for c in cols:
                print(f"  {c[0]:16s} {c[1]:14s} null={c[2]:3s} key={c[3]:3s} default={c[4]}")
# -*- coding: utf-8 -*-
"""多城市改造：给交通/景点/美食表补 city_code，并把厦门写进 city 表。

可重复执行（幂等）。
"""
import pymysql

conn = pymysql.connect(host="localhost", port=3306, user="root", password="Root1234",
                       database="nanjing_travel", charset="utf8mb4", autocommit=True)
cur = conn.cursor()

TABLES = ("subway_line", "bus_line", "scenic_spot", "food_specialty")

for table in TABLES:
    cur.execute(f"show columns from {table}")
    cols = {r[0] for r in cur.fetchall()}
    if "city_code" in cols:
        print(f"{table}: city_code 已存在，跳过")
    else:
        cur.execute(
            f"alter table {table} add column city_code varchar(20) not null "
            f"default 'nanjing' comment '所属城市编码' after id"
        )
        cur.execute(f"alter table {table} add index idx_{table}_city (city_code)")
        print(f"{table}: 已新增 city_code")

# 历史数据统一归到南京
for table in TABLES:
    cur.execute(f"update {table} set city_code='nanjing' where city_code is null or city_code=''")
print("历史数据已归到 nanjing")

# city 表：补厦门
cur.execute("select id, code, enabled from city where code in ('nanjing','xiamen')")
rows = cur.fetchall()
print("city 现状:", rows)
cur.execute("insert into city(code, name, enabled) values('xiamen','厦门',1) "
            "on duplicate key update name=values(name), enabled=values(enabled)")
cur.execute("update city set enabled=1 where code='nanjing'")
cur.execute("select id, code, name, enabled from city order by id")
for row in cur.fetchall():
    print(row)

cur.close()
conn.close()
# -*- coding: utf-8 -*-
"""检查厦门配图是否有重复（同一张图被多次下载）。"""
import hashlib
import os

IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "images")
seen = {}
for name in sorted(os.listdir(IMG)):
    if not name.startswith("xm_"):
        continue
    path = os.path.join(IMG, name)
    h = hashlib.md5(open(path, "rb").read()).hexdigest()
    seen.setdefault(h, []).append((name, os.path.getsize(path) // 1024))
dups = {h: v for h, v in seen.items() if len(v) > 1}
print("文件数:", sum(len(v) for v in seen.values()), "唯一图:", len(seen))
for h, v in dups.items():
    print("重复:", v)
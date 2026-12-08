# -*- coding: utf-8 -*-
"""把厦门配图拼成一张检查图，便于一次看清全部素材。"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "static", "images")
OUT = os.path.join(ROOT, "sql", "_xiamen_sheet.jpg")

names = sorted(n for n in os.listdir(IMG) if n.startswith("xm_"))
CELL_W, CELL_H = 260, 200
COLS = 5
rows = (len(names) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * CELL_W, rows * CELL_H), "white")
draw = ImageDraw.Draw(sheet)
for i, name in enumerate(names):
    im = Image.open(os.path.join(IMG, name)).convert("RGB")
    im.thumbnail((CELL_W - 8, CELL_H - 26))
    x = (i % COLS) * CELL_W + 4
    y = (i // COLS) * CELL_H + 4
    sheet.paste(im, (x, y))
    draw.text((x + 2, y + CELL_H - 24), name.replace(".jpg", ""), fill="#333")
sheet.save(OUT, "JPEG", quality=82)
print(OUT, sheet.size, len(names))
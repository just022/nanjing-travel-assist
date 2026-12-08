"""下载美食配图并统一裁剪成 4:3，存到 static/images/food_XX.jpg。

图源为公开网络图片，仅用于教学演示；URI 记录在 sql/_food_images.json 便于溯源。
"""
import json
import os
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "static", "images")
TMP = os.path.join(ROOT, "sql", "_dl")
TARGET_RATIO = 4 / 3
TARGET_W = 1200

IMAGES = {
    "food_01": ("鸭血粉丝汤", "https://aka.doubaocdn.com/l/y89WLgqXms"),
    "food_02": ("盐水鸭", "https://aka.doubaocdn.com/l/VUaEYvNxkf"),
    "food_03": ("金陵烤鸭", "https://aka.doubaocdn.com/l/dsbrA78S9Y"),
    "food_04": ("鸭油酥烧饼", "https://aka.doubaocdn.com/l/vUcTFUVaW0"),
    "food_05": ("小笼汤包", "https://aka.doubaocdn.com/l/zSPhNvC9i4"),
    "food_06": ("牛肉锅贴", "https://aka.doubaocdn.com/l/V5auzOa04Z"),
    "food_07": ("皮肚面", "https://aka.doubaocdn.com/l/W9BgEYzCH0"),
    "food_08": ("老卤面", "https://aka.doubaocdn.com/l/9pWW7rGVJj"),
    "food_09": ("什锦豆腐涝", "https://aka.doubaocdn.com/l/L2Bfqnf89o"),
    "food_10": ("蒸儿糕", "https://aka.doubaocdn.com/l/HdjkZsVz7j"),
    "food_11": ("赤豆元宵", "https://aka.doubaocdn.com/l/stuPsjkVLO"),
    "food_12": ("糖芋苗", "https://aka.doubaocdn.com/l/ehHsSABHKk"),
    "food_13": ("梅花糕", "https://aka.doubaocdn.com/l/UvGp2I7XH1"),
    "food_14": ("桂花糖粥藕", "https://aka.doubaocdn.com/l/7wU72eYa7x"),
    "food_15": ("清炖蟹粉狮子头", "https://aka.doubaocdn.com/l/iBvlgGKmHI"),
    "food_16": ("芦蒿炒香干", "https://aka.doubaocdn.com/l/ysuTevxRlL"),
    "food_17": ("菊花脑蛋汤", "https://aka.doubaocdn.com/l/PjNr7ybBVF"),
    "food_18": ("雨花茶", "https://aka.doubaocdn.com/l/SQjpU46MdF"),
    "food_19": ("松鼠桂鱼", "https://aka.doubaocdn.com/l/EQga2a8Uqo"),
    "food_20": ("美人肝", "https://aka.doubaocdn.com/l/rXStUtpV8w"),
    "food_21": ("炖生敲", "https://aka.doubaocdn.com/l/zfBOu3YEw7"),
    "food_22": ("状元豆", "https://aka.doubaocdn.com/l/LRegPEFO5B"),
    "food_23": ("如意回卤干", "https://aka.doubaocdn.com/l/8UB4spCiR2"),
    "food_24": ("五香蛋", "https://aka.doubaocdn.com/l/Box1m3R6p0"),
}


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.doubao.com/"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        data = resp.read()
    if len(data) < 8000:
        raise RuntimeError(f"文件过小 {len(data)} 字节")
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def crop_to_ratio(im):
    w, h = im.size
    ratio = w / h
    if ratio > TARGET_RATIO:
        new_w = int(h * TARGET_RATIO)
        left = (w - new_w) // 2
        box = (left, 0, left + new_w, h)
    else:
        new_h = int(w / TARGET_RATIO)
        top = int((h - new_h) * 0.42)   # 稍微偏上，菜品主体大多在中上部
        box = (0, top, w, top + new_h)
    return im.crop(box)


def main():
    os.makedirs(TMP, exist_ok=True)
    json_path = os.path.join(ROOT, "sql", "_food_images.json")
    report = {}
    if os.path.exists(json_path):          # 保留已有记录，只增量更新
        with open(json_path, "r", encoding="utf-8") as f:
            report = json.load(f)
    for key, (name, url) in IMAGES.items():
        raw_path = os.path.join(TMP, key + ".src")
        out_path = os.path.join(OUT_DIR, key + ".jpg")
        if os.path.exists(out_path) and key in report:   # 已下载过的跳过
            print(f"{key} {name}: 已存在，跳过")
            continue
        try:
            size = download(url, raw_path)
            im = Image.open(raw_path).convert("RGB")
            src_size = im.size
            im = crop_to_ratio(im)
            if im.width > TARGET_W:
                im = im.resize((TARGET_W, int(TARGET_W / TARGET_RATIO)), Image.LANCZOS)
            im.save(out_path, "JPEG", quality=86, optimize=True, progressive=True)
            final = os.path.getsize(out_path)
            report[key] = {"name": name, "url": url, "src": src_size, "bytes": final}
            print(f"{key} {name}: 下载 {size // 1024}KB -> {src_size[0]}x{src_size[1]} -> 输出 {final // 1024}KB")
        except Exception as e:
            print(f"{key} {name}: 失败 {str(e)[:80]}")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("完成", len(report), "张")


if __name__ == "__main__":
    main()
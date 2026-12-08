# -*- coding: utf-8 -*-
"""批量抓取厦门景点 / 美食配图。

图源：Bing 图片搜索的公开结果（scripts 仅解析 murl 原图地址），
下载后统一裁成 4:3、压到 1200px 宽，存 static/images/xm_spot_XX.jpg、xm_food_XX.jpg，
并把每张图的来源写进 sql/_xiamen_images.json 便于溯源。
"""
import html
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "static", "images")
TMP = os.path.join(ROOT, "sql", "_dl")
REPORT = os.path.join(ROOT, "sql", "_xiamen_images.json")
TARGET_RATIO = 4 / 3
TARGET_W = 1200

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
}

# 文件名前缀 -> (实体名, 搜索词)
TARGETS = [
    ("xm_spot_01", "鼓浪屿", "鼓浪屿 全景 厦门"),
    ("xm_spot_02", "厦门大学", "厦门大学 芙蓉湖 校园"),
    ("xm_spot_03", "南普陀寺", "南普陀寺 厦门 天王殿"),
    ("xm_spot_04", "胡里山炮台", "胡里山炮台 克虏伯大炮"),
    ("xm_spot_05", "曾厝垵", "曾厝垵 厦门 街景"),
    ("xm_spot_06", "环岛路", "厦门 环岛路 海岸线"),
    ("xm_spot_07", "中山路步行街", "厦门 中山路 骑楼 夜景"),
    ("xm_spot_08", "沙坡尾艺术西区", "厦门 沙坡尾 避风坞"),
    ("xm_spot_09", "厦门园林植物园", "厦门 万石植物园 雨林世界"),
    ("xm_spot_10", "白鹭洲公园", "厦门 白鹭洲公园 筼筜湖"),
    ("xm_spot_11", "集美学村", "集美学村 龙舟池 嘉庚建筑"),
    ("xm_spot_12", "厦门园博苑", "厦门园博苑 杏林阁"),
    ("xm_spot_13", "五缘湾湿地公园", "厦门 五缘湾湿地公园 栈道"),
    ("xm_spot_14", "观音山沙滩", "厦门 观音山 沙滩"),
    ("xm_food_01", "沙茶面", "厦门 沙茶面 一碗"),
    ("xm_food_02", "土笋冻", "厦门 土笋冻 小吃"),
    ("xm_food_03", "海蛎煎", "厦门 海蛎煎 家常"),
    ("xm_food_04", "面线糊", "闽南 面线糊 早餐"),
    ("xm_food_05", "鱼丸汤", "厦门 鱼丸汤 一碗"),
    ("xm_food_06", "烧肉粽", "闽南 烧肉粽 一个"),
    ("xm_food_07", "芋包", "厦门 芋包 小吃"),
    ("xm_food_08", "五香卷", "闽南 五香卷 炸"),
    ("xm_food_09", "麻糍", "闽南 麻糍 花生 现做"),
    ("xm_food_10", "姜母鸭", "厦门 姜母鸭 砂锅"),
    ("xm_food_11", "白灼小管", "厦门 白灼小管 鱿鱼"),
    ("xm_food_12", "炒海瓜子", "厦门 炒海瓜子 排档"),
    ("xm_food_13", "花生汤", "厦门 花生汤 黄则和"),
    ("xm_food_14", "石花冻", "闽南 石花冻 甜品"),
    ("xm_food_15", "马蹄酥", "厦门 马蹄酥 阿吉仔"),
    ("xm_food_16", "铁观音", "安溪 铁观音 茶汤 盖碗"),
]


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def sogou_images(query, need=15):
    """从搜狗图片的公开搜索页解析原图地址（比搜索引擎 API 稳定，无需 key）。"""
    url = "https://pic.sogou.com/pics?query=" + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={**UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        page = resp.read().decode("utf-8", "ignore")
    raw = re.findall(r'"(?:oriPicUrl|picUrl)":"(.*?)"', page)
    urls, seen = [], set()
    for item in raw:
        u = item.replace("\\u002F", "/").replace("\\/", "/")
        if not u.startswith("http") or u in seen:
            continue
        seen.add(u)
        urls.append(u)
    return urls[:need]


def download(url, path):
    headers = dict(UA)
    headers["Referer"] = urllib.parse.urlsplit(url).scheme + "://" + urllib.parse.urlsplit(url).netloc + "/"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = resp.read()
    if len(data) < 20000:
        raise RuntimeError(f"too small {len(data)}")
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def crop_ratio(im):
    w, h = im.size
    ratio = w / h
    if ratio > TARGET_RATIO:
        new_w = int(h * TARGET_RATIO)
        left = (w - new_w) // 2
        box = (left, 0, left + new_w, h)
    else:
        new_h = int(w / TARGET_RATIO)
        top = int((h - new_h) * 0.4)
        box = (0, top, w, top + new_h)
    return im.crop(box)


def main():
    os.makedirs(TMP, exist_ok=True)
    report = {}
    if os.path.exists(REPORT):
        with open(REPORT, encoding="utf-8") as f:
            report = json.load(f)

    # 已经用过的图（按「下载原始字节」和「最终文件」两种哈希去重，避免同一张图配到不同条目）
    used_raw = set()
    used_out = set()
    for name in os.listdir(OUT_DIR):
        if name.startswith("xm_"):
            p = os.path.join(OUT_DIR, name)
            used_out.add(hashlib.md5(open(p, "rb").read()).hexdigest())

    for key, name, query in TARGETS:
        out_path = os.path.join(OUT_DIR, key + ".jpg")
        if os.path.exists(out_path) and report.get(key, {}).get("unique"):
            print(f"{key} {name}: 已存在，跳过")
            continue
        try:
            cands = sogou_images(query, need=18)
        except Exception as exc:  # noqa: BLE001
            print(f"{key} {name}: 搜索失败 {str(exc)[:60]}")
            continue
        ok = False
        for src_url in cands:
            raw_path = os.path.join(TMP, key + ".src")
            try:
                size = download(src_url, raw_path)
                raw_digest = hashlib.md5(open(raw_path, "rb").read()).hexdigest()
                if raw_digest in used_raw:
                    raise RuntimeError("与已有原图重复")
                im = Image.open(raw_path).convert("RGB")
                if im.width < 700:
                    raise RuntimeError(f"分辨率偏小 {im.size}")
                src_size = im.size
                im = crop_ratio(im)
                if im.width > TARGET_W:
                    im = im.resize((TARGET_W, int(TARGET_W / TARGET_RATIO)), Image.LANCZOS)
                tmp_out = raw_path + ".out.jpg"
                im.save(tmp_out, "JPEG", quality=86, optimize=True, progressive=True)
                out_digest = hashlib.md5(open(tmp_out, "rb").read()).hexdigest()
                if out_digest in used_out:
                    raise RuntimeError("与已有成品重复")
                os.replace(tmp_out, out_path)
                used_raw.add(raw_digest)
                used_out.add(out_digest)
                report[key] = {"name": name, "url": src_url, "src": src_size,
                               "bytes": os.path.getsize(out_path), "unique": True}
                print(f"{key} {name}: {size // 1024}KB {src_size} -> ok")
                ok = True
                break
            except Exception as exc:  # noqa: BLE001
                print(f"   retry {key}: {type(exc).__name__} {str(exc)[:40]}")
                continue
        if not ok:
            print(f"{key} {name}: 全部候选失败")
        time.sleep(0.5)

    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("完成", len(report), "张")


if __name__ == "__main__":
    main()
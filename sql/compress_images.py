# 全站图片分档压缩：小原图原样保留 / 场景大图 1920·q86 / 其余 1400·q82
# 用法: python sql/compress_images.py [源目录]
#   源目录为空时原地处理 static/images；否则从源目录重压并写入 static/images
import os
import io
import sys
import shutil
from PIL import Image

SRC_DIR = sys.argv[1] if len(sys.argv) > 1 else r"E:\byys\static\images"
DST_DIR = r"E:\byys\static\images"

BIG_SIDE, BIG_Q = 1920, 86        # 景点大图：详情页会放大展示
SMALL_SIDE, SMALL_Q = 1400, 82    # 穿搭/妆容等卡片图
KEEP_SIDE, KEEP_BYTES = 900, 700 * 1024   # 本来就不大，重编码只掉画质，原样保留

total_old = total_new = 0
kept = big = small = failed = 0

for name in sorted(os.listdir(SRC_DIR)):
    if not name.lower().endswith((".jpg", ".jpeg")):
        continue
    src = os.path.join(SRC_DIR, name)
    dst = os.path.join(DST_DIR, name)
    old = os.path.getsize(src)
    total_old += old
    try:
        with Image.open(src) as im:
            w, h = im.size
            if max(w, h) <= KEEP_SIDE and old <= KEEP_BYTES:
                if os.path.abspath(src) != os.path.abspath(dst):
                    shutil.copyfile(src, dst)
                total_new += old
                kept += 1
                continue
            im = im.convert("RGB")
            is_card = name.startswith("outfit_") or name.startswith("makeup")
            if (not is_card) and w >= 1600:
                max_side, q = BIG_SIDE, BIG_Q
                big += 1
            else:
                max_side, q = SMALL_SIDE, SMALL_Q
                small += 1
            if max(w, h) > max_side:
                scale = max_side / max(w, h)
                im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=q, optimize=True,
                    progressive=True, subsampling=2)
            data = buf.getvalue()
        with open(dst, "wb") as f:
            f.write(data)
        total_new += len(data)
    except Exception as e:
        total_new += old
        failed += 1
        print(f"FAIL {name}: {e}")

print(f"保留原样 {kept} / 大图档 {big} / 常规档 {small} / 失败 {failed}")
print(f"总体积: {total_old/1048576:.1f} MB -> {total_new/1048576:.1f} MB "
      f"（{total_new/total_old*100:.1f}%，省 {(total_old-total_new)/1048576:.1f} MB）")

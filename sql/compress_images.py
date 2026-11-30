# 统一压缩 static/images 下的 JPG：限制长边、降质量、渐进式、去元数据
import os
import io
from PIL import Image

IMG_DIR = r"E:\byys\static\images"
MAX_SIDE = 1400      # 长边上限，页面容器 960px，够 2x 屏
QUALITY = 82
MIN_BYTES = 120 * 1024   # 已小于 120KB 的再压缩收益有限，仅在尺寸超标时处理

total_old = total_new = 0
changed = skipped = failed = 0
rows = []

for name in sorted(os.listdir(IMG_DIR)):
    if not name.lower().endswith((".jpg", ".jpeg")):
        continue
    path = os.path.join(IMG_DIR, name)
    old = os.path.getsize(path)
    total_old += old
    try:
        with Image.open(path) as im:
            im = im.convert("RGB")
            w, h = im.size
            long_side = max(w, h)
            need_resize = long_side > MAX_SIDE
            if old < MIN_BYTES and not need_resize:
                total_new += old
                skipped += 1
                continue
            if need_resize:
                scale = MAX_SIDE / long_side
                im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=QUALITY, optimize=True,
                    progressive=True, subsampling=2)
            data = buf.getvalue()
        if len(data) >= old * 0.92:      # 压不动就保留原图
            total_new += old
            skipped += 1
            continue
        with open(path, "wb") as f:
            f.write(data)
        total_new += len(data)
        changed += 1
        rows.append((name, old, len(data), f"{w}x{h}->{im.size[0]}x{im.size[1]}"))
    except Exception as e:
        total_new += old
        failed += 1
        print(f"FAIL {name}: {e}")

print(f"处理: {changed} 压缩 / {skipped} 跳过 / {failed} 失败")
print(f"总体积: {total_old/1048576:.1f} MB -> {total_new/1048576:.1f} MB "
      f"（压缩至 {total_new/total_old*100:.1f}%，省 {(total_old-total_new)/1048576:.1f} MB）")
print("\n压缩最多的 8 张:")
for n, o, nw, dim in sorted(rows, key=lambda r: r[1] - r[2], reverse=True)[:8]:
    print(f"  {n:34s} {o/1024:7.0f}KB -> {nw/1024:6.0f}KB  {dim}")

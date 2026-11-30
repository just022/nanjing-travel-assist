# 下载新增 4 种风格（学院 / 复古 / 度假 / 街头）的穿搭专属图，共 32 张
import os
import urllib.request

IMG_DIR = r"E:\byys\static\images"
os.makedirs(IMG_DIR, exist_ok=True)

IMAGES = {
    # 炎热 summer · 女
    "outfit_summer_f_preppy.jpg": "https://aka.doubaocdn.com/s/f0qiU9Qvan",
    "outfit_summer_f_retro.jpg": "https://aka.doubaocdn.com/s/JQ8JhefQnK",
    "outfit_summer_f_resort.jpg": "https://aka.doubaocdn.com/s/2uqX7eVVuc",
    "outfit_summer_f_street.jpg": "https://aka.doubaocdn.com/s/AUQ86h0NF4",
    # 炎热 summer · 男
    "outfit_summer_m_preppy.jpg": "https://aka.doubaocdn.com/s/8CHoxcVmB2",
    "outfit_summer_m_retro.jpg": "https://aka.doubaocdn.com/s/knHIT2aLr5",
    "outfit_summer_m_resort.jpg": "https://aka.doubaocdn.com/s/F10SVeOYnw",
    "outfit_summer_m_street.jpg": "https://aka.doubaocdn.com/s/rAdOs3Wz27",
    # 温和 spring · 女
    "outfit_spring_f_preppy.jpg": "https://aka.doubaocdn.com/s/kiiyPb3uJj",
    "outfit_spring_f_retro.jpg": "https://aka.doubaocdn.com/s/22A0qu4fdi",
    "outfit_spring_f_resort.jpg": "https://aka.doubaocdn.com/s/TIIqJzttoG",
    "outfit_spring_f_street.jpg": "https://aka.doubaocdn.com/s/C7uh9UJIFt",
    # 温和 spring · 男
    "outfit_spring_m_preppy.jpg": "https://aka.doubaocdn.com/s/emDlSxoPyw",
    "outfit_spring_m_retro.jpg": "https://aka.doubaocdn.com/s/wUvKXWp6DO",
    "outfit_spring_m_resort.jpg": "https://aka.doubaocdn.com/s/UlkF8RFSoO",
    "outfit_spring_m_street.jpg": "https://aka.doubaocdn.com/s/FDyayTrx5q",
    # 凉爽 autumn · 女
    "outfit_autumn_f_preppy.jpg": "https://aka.doubaocdn.com/s/aZUW2Go3tH",
    "outfit_autumn_f_retro.jpg": "https://aka.doubaocdn.com/s/Cp3LOPSzgB",
    "outfit_autumn_f_resort.jpg": "https://aka.doubaocdn.com/s/IdJJomdNwb",
    "outfit_autumn_f_street.jpg": "https://aka.doubaocdn.com/s/i2U1A3OqCS",
    # 凉爽 autumn · 男
    "outfit_autumn_m_preppy.jpg": "https://aka.doubaocdn.com/s/zsMxoT22px",
    "outfit_autumn_m_retro.jpg": "https://aka.doubaocdn.com/s/UlSlJiIVIQ",
    "outfit_autumn_m_resort.jpg": "https://aka.doubaocdn.com/s/0CqFpS0ux5",
    "outfit_autumn_m_street.jpg": "https://aka.doubaocdn.com/s/d9EwuCuWNE",
    # 寒冷 winter · 女
    "outfit_winter_f_preppy.jpg": "https://aka.doubaocdn.com/s/WrURYZgabo",
    "outfit_winter_f_retro.jpg": "https://aka.doubaocdn.com/s/7zZfXMYUV5",
    "outfit_winter_f_resort.jpg": "https://aka.doubaocdn.com/s/yBlyHMZV0V",
    "outfit_winter_f_street.jpg": "https://aka.doubaocdn.com/s/3VbxygBRaB",
    # 寒冷 winter · 男
    "outfit_winter_m_preppy.jpg": "https://aka.doubaocdn.com/s/WPyKPDjMkz",
    "outfit_winter_m_retro.jpg": "https://aka.doubaocdn.com/s/7u5D2FO4r3",
    "outfit_winter_m_resort.jpg": "https://aka.doubaocdn.com/s/3tVuH3kFZw",
    "outfit_winter_m_street.jpg": "https://aka.doubaocdn.com/s/CoWLtxkh8l",
}

headers = {"User-Agent": "Mozilla/5.0"}
ok = fail = 0
for filename, url in IMAGES.items():
    path = os.path.join(IMG_DIR, filename)
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        with open(path, "wb") as f:
            f.write(data)
        print(f"OK  {filename}  {len(data)} bytes")
        ok += 1
    except Exception as e:
        print(f"FAIL {filename}  {e}")
        fail += 1

print(f"\n完成：成功 {ok}，失败 {fail}")

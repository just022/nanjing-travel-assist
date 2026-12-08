# services/makeup_service.py
import urllib.request
import json
import time
import os

IMG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "images")

# 天气结果短时缓存：避免每次打开页面都同步请求外部接口造成卡顿（按城市分别缓存）
_WEATHER_CACHE = {}
_GEO_CACHE = {}  # 经纬度基本不变，缓存地理编码结果，省去每次首次的 geo 请求
CACHE_TTL = 300  # 秒，5 分钟内复用缓存天气
HTTP_TIMEOUT = 6  # 单次请求超时，超时即换下一个数据源，避免长时间阻塞

# 城市 -> 天气数据源参数（国内接口城市编码 + Open-Meteo 英文城市名）
CITY_WEATHER = {
    "nanjing": {"itboy": "101190101", "en": "Nanjing", "cn": "南京"},
    "xiamen": {"itboy": "101230201", "en": "Xiamen", "cn": "厦门"},
}

# 数据源一：国内天气接口，直连快、无需 key
ITBOY_URL = "http://t.weather.itboy.net/api/weather/city/{code}"

# 数据源二（备用）：Open-Meteo，海外域名，部分地区 TCP 不可达
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search?name={name}&count=1&language=zh"
WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast?"
    "latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,"
    "weather_code,wind_speed_10m&timezone=Asia%2FShanghai"
)

# 中文天气现象 -> 天气代码（用于晴雨雪判断）
TEXT_TO_CODE = [
    ("雷阵雨", 95), ("暴雨", 82), ("大雨", 65), ("中雨", 63), ("小雨", 61),
    ("阵雨", 80), ("雨夹雪", 71), ("大雪", 75), ("中雪", 73), ("小雪", 71),
    ("雾", 45), ("霾", 45), ("阴", 3), ("多云", 2), ("晴", 0),
]

# 风力等级 -> 风速估值（km/h），用于判断是否大风
WIND_LEVEL_KMH = {0: 1, 1: 4, 2: 9, 3: 16, 4: 24, 5: 34, 6: 44, 7: 56, 8: 65}

# 接口不可用时的兜底天气（南京春秋常见值）
FALLBACK_WEATHER = {
    "temperature": 18,
    "humidity": 60,
    "wind_speed": 10,
    "weather_code": 2,
    "weather_text": "多云",
    "city": "南京",
    "fallback": True,
}

# 天气代码 -> 中文描述
WEATHER_MAP = {
    0: "晴", 1: "晴间多云", 2: "多云", 3: "阴",
    45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "毛毛雨", 55: "浓毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪",
    80: "阵雨", 81: "强阵雨", 82: "暴雨",
    95: "雷阵雨",
}

RAIN_CODES = (51, 53, 55, 61, 63, 65, 80, 81, 82, 95)
SNOW_CODES = (71, 73, 75)

# 肤质 / 肤色可选项（供页面下拉选择）
SKIN_TYPES = ["中性", "油性", "干性", "混合"]
SKIN_TONES = ["白皙", "自然偏白", "自然黄皮", "健康小麦"]

# 穿搭场景可选项
OUTFIT_SCENES = ["日常通勤", "出游逛街", "约会聚餐", "运动休闲", "正式商务", "校园青春"]

# 穿搭风格偏好可选项
OUTFIT_STYLES = [
    "随性休闲", "简约通勤", "精致约会", "运动机能",
    "学院青春", "复古文艺", "度假休闲", "街头潮流",
]

# 性别可选项
GENDERS = ["女", "男"]

# 妆容场景可选项（含自动/天气场景与细分风格）
MAKEUP_SCENES = [
    ("auto", "自动（按天气）"),
    ("commute", "通勤淡妆"),
    ("trip", "出游元气"),
    ("date", "约会甜美"),
    ("interview", "面试正式"),
    ("party", "派对精致"),
    ("sweet", "日系甜美"),
    ("retro", "复古港风"),
    ("rainy", "雨天防脱"),
    ("snowy", "雪景氛围"),
]

# 妆容完整流程步骤（顺序即展示顺序）
MAKEUP_STEP_LABELS = [
    ("prep", "① 妆前护肤"),
    ("base", "② 底妆"),
    ("concealer", "③ 遮瑕"),
    ("set", "④ 定妆"),
    ("brow", "⑤ 眉毛"),
    ("eyeshadow", "⑥ 眼影"),
    ("liner", "⑦ 眼线 · 睫毛"),
    ("blush", "⑧ 腮红"),
    ("contour", "⑨ 修容 · 高光"),
    ("lip", "⑩ 唇妆"),
    ("touchup", "⑪ 补妆 · 持妆"),
    ("avoid", "⑫ 避雷提醒"),
]

# 穿搭完整清单项（顺序即展示顺序）
OUTFIT_ITEM_LABELS = [
    ("coat", "外套"),
    ("top", "内搭 · 上衣"),
    ("bottom", "下装"),
    ("shoes", "鞋履"),
    ("socks", "袜子 · 打底"),
    ("acc", "配饰"),
    ("bag", "包袋"),
    ("fabric", "面料选择"),
    ("colors", "配色方案"),
    ("layering", "叠穿 · 温差"),
    ("avoid", "避雷提醒"),
]


def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _text_to_code(text):
    """中文天气现象 -> 天气代码。"""
    for kw, code in TEXT_TO_CODE:
        if kw in text:
            return code
    return 2


def _weather_from_itboy(city_code="nanjing"):
    """数据源一：国内天气接口，返回实时温湿度与当日天气现象。"""
    meta = CITY_WEATHER.get(city_code, CITY_WEATHER["nanjing"])
    data = _get_json(ITBOY_URL.format(code=meta["itboy"]))
    cur = data["data"]
    today = (cur.get("forecast") or [{}])[0]
    text = (today.get("type") or "").strip() or "多云"
    # 湿度形如 "55%"
    humidity = int(str(cur.get("shidu", "60%")).replace("%", "") or 60)
    # 风力形如 "2级"，换算成风速估值用于大风判断
    fl = str(today.get("fl", "2级"))
    level = int("".join(ch for ch in fl if ch.isdigit()) or 2)
    return {
        "temperature": round(float(cur["wendu"])),
        "humidity": humidity,
        "wind_speed": WIND_LEVEL_KMH.get(min(level, 8), 9),
        "wind_text": today.get("fx", ""),
        "wind_level": fl,
        "weather_code": _text_to_code(text),
        "weather_text": text,
        "high": today.get("high", ""),
        "low": today.get("low", ""),
        "city": (data.get("cityInfo") or {}).get("city", meta["cn"]),
        "fallback": False,
        "source": "国内天气接口",
    }


def _weather_from_openmeteo(city_code="nanjing"):
    """数据源二（备用）：Open-Meteo，海外域名在部分网络下不可达。"""
    meta = CITY_WEATHER.get(city_code, CITY_WEATHER["nanjing"])
    loc = _GEO_CACHE.get(city_code)
    if loc is None:
        geo = _get_json(GEO_URL.format(name=meta["en"]))
        loc = geo["results"][0]
        _GEO_CACHE[city_code] = loc
    lat, lon = loc["latitude"], loc["longitude"]
    data = _get_json(WEATHER_URL.format(lat=lat, lon=lon))
    cur = data["current"]
    code = cur.get("weather_code", 0)
    return {
        "temperature": round(cur["temperature_2m"]),
        "humidity": cur["relative_humidity_2m"],
        "wind_speed": round(cur["wind_speed_10m"]),
        "wind_text": "",
        "wind_level": "",
        "weather_code": code,
        "weather_text": WEATHER_MAP.get(code, "未知"),
        "high": "",
        "low": "",
        "city": meta["cn"],
        "fallback": False,
        "source": "Open-Meteo",
    }


def get_city_weather(city_code="nanjing"):
    """获取指定城市当前天气：多数据源依次降级，5 分钟内复用缓存，全部失败才用示例数据。"""
    now = time.time()
    cache = _WEATHER_CACHE.get(city_code)
    if cache and now - cache["ts"] < CACHE_TTL:
        return dict(cache["data"])

    for fetch in (_weather_from_itboy, _weather_from_openmeteo):
        try:
            weather = fetch(city_code)
            if weather and weather.get("temperature") is not None:
                _WEATHER_CACHE[city_code] = {"data": weather, "ts": now}
                return dict(weather)
        except Exception:
            continue  # 当前源不可用，换下一个

    meta = CITY_WEATHER.get(city_code, CITY_WEATHER["nanjing"])
    weather = dict(FALLBACK_WEATHER)
    weather["city"] = meta["cn"]
    weather["fallback"] = True
    weather["source"] = "示例数据"
    weather["wind_text"] = ""
    weather["wind_level"] = ""
    weather["high"] = ""
    weather["low"] = ""
    _WEATHER_CACHE[city_code] = {"data": weather, "ts": now}
    return weather


def get_nanjing_weather():
    """兼容旧调用：等同于取南京天气。"""
    return get_city_weather("nanjing")


def _skin_type_tip(skin_type):
    """按肤质给出妆前侧重建议（定妆、补妆由后续步骤分别处理）。"""
    tips = {
        "油性": "妆前用控油型水乳，T 区薄涂控油妆前乳，避免出油过快顶妆。",
        "干性": "妆前加强保湿，用保湿精华或面膜打底，面霜不能省。",
        "混合": "分区处理：T 区用控油妆前，两颊用保湿妆前，避免一边油腻一边起皮。",
        "中性": "肤质稳定，按季节选妆前即可，注意日常保湿。",
    }
    return tips.get(skin_type, "")


def _skin_tone_tip(skin_tone):
    """按肤色分别给出粉底色号、唇色、腮红建议，避免集中堆在一行。"""
    tips = {
        "白皙": {
            "base": "粉底可选粉调或冷调一白，不必刻意变深",
            "lip": "唇色适合红棕、莓果、正红，白皮驾驭力强",
            "blush": "腮红可用粉调或冷粉，与白皮更协调",
        },
        "自然偏白": {
            "base": "粉底选自然一白或二白，注意与颈部衔接",
            "lip": "唇色豆沙、蜜桃、珊瑚都稳妥，日常不出错",
            "blush": "腮红选蜜桃或浅玫瑰，自然不突兀",
        },
        "自然黄皮": {
            "base": "避开过白粉底以免发灰，选暖调自然色",
            "lip": "唇色推荐番茄、橘红、红棕，避开发灰的浅粉色",
            "blush": "腮红选橘调或珊瑚色，黄皮更显气色",
        },
        "健康小麦": {
            "base": "粉底选暖调健康色，不要追求过白",
            "lip": "唇色用焦糖、土棕、橘红，避免过浅粉调",
            "blush": "腮红选砖红或土橘，与小麦肤色更协调",
        },
    }
    return tips.get(skin_tone, {})


# ============ 妆容：温度档基础全流程 ============
def _makeup_base_steps(temp_key):
    """按温度档返回 12 步基础妆容方案。"""
    if temp_key == "summer":
        return {
            "prep": "清爽型洁面 + 控油水乳，防晒选清爽不搓泥的 SPF50+ PA++++，涂完等 5 分钟成膜再上妆，避免搓泥。",
            "base": "轻薄持妆粉底液或气垫，选接近颈部肤色的色号，用微湿美妆蛋薄涂一层，T 区少量叠加，两颊尽量透出皮肤。",
            "concealer": "只在黑眼圈、鼻翼、痘印处点涂，用遮瑕刷轻点按开，不要大片平铺，否则高温更易浮粉。",
            "set": "T 区、鼻翼、额头用控油散粉轻压，两颊只扫极薄一层，最后定妆喷雾远距离喷 2 下锁妆。",
            "brow": "防水眉笔顺毛流填补空隙，眉尾略收显清爽，画完用透明眉胶固定，防止出汗花掉。",
            "eyeshadow": "清透杏色或浅大地色大面积打底，眼窝用浅棕轻扫，眼头少量珠光提亮，避开大面积深色。",
            "liner": "极细防水眼线笔只填内眼线，眼尾平拉 2mm，睫毛用防水纤长型，忌浓密假睫毛。",
            "blush": "蜜桃或珊瑚色腮红扫在颧骨上方偏外侧，少量多次，避免腮红过重显油光。",
            "contour": "鼻影轻薄带过，下颌线少量修容；高光只点鼻梁与颧骨最高点，忌全脸大面积高光。",
            "lip": "水润哑光唇釉或染唇液，橘红、番茄、珊瑚色提气色，上色前先涂薄润唇膏打底。",
            "touchup": "随身吸油纸 + 定妆喷雾 + 同色唇釉。出油先吸油再补少量粉，忌反复叠粉导致斑驳。",
            "avoid": "忌厚重粉底、忌大颗粒珠光高光、忌全脸深色修容、忌防晒未成膜就上妆。",
        }
    if temp_key == "spring":
        return {
            "prep": "温和洁面 + 基础水乳，干区可加一滴保湿精华；防晒 SPF30+ PA+++，等 3 分钟再上底妆。",
            "base": "自然光泽型粉底液，色号按颈部选，用粉底刷或美妆蛋薄涂，保留皮肤质感不要假面。",
            "concealer": "眼下先用蜜桃色遮瑕校色，再叠一层接近肤色的遮瑕；痘印用点涂方式覆盖。",
            "set": "全脸薄扫透明散粉，两颊少扫保留光泽，T 区重点定妆，最后喷一层保湿定妆喷雾。",
            "brow": "眉粉打底 + 眉笔勾形，眉形柔和有毛流感，眉色比发色浅一度更自然。",
            "eyeshadow": "奶茶、淡粉或浅棕打底，眼尾用中棕晕染加深，卧蚕用细闪提亮中段。",
            "liner": "棕色眼线笔填内眼线，眼尾自然平拉，睫毛夹翘后刷纤长型睫毛膏，根根分明。",
            "blush": "豆沙或蜜桃色斜扫颧骨，与唇色呼应，位置略高于鼻翼线显提气色。",
            "contour": "修容淡扫颧骨下方与发际线，高光点鼻梁、眉骨、颧骨上方，注意过渡自然。",
            "lip": "豆沙、玫瑰或蜜桃色唇膏，可叠一层唇蜜增加光泽，先润唇打底防干纹。",
            "touchup": "午间补 T 区散粉，唇部补色时先擦掉残色再补，注意唇部保湿。",
            "avoid": "忌底妆过白、忌眼影大面积深色、忌腮红打在鼻翼以下显下垂。",
        }
    if temp_key == "autumn":
        return {
            "prep": "保湿型洁面 + 滋润水乳，干皮加一层面霜；防晒仍需 SPF30，避免秋风干燥起皮。",
            "base": "滋润型粉底，色号偏暖自然，薄涂两层增强遮瑕，用微湿美妆蛋按压更服帖。",
            "concealer": "眼下遮瑕 + 局部提亮，鼻翼红血丝先用绿色校色再盖肤色遮瑕。",
            "set": "以保湿定妆喷雾为主，散粉只压 T 区，避免全脸哑光显干显纹。",
            "brow": "眉笔勾勒眉形，眉尾稍上扬显精神，眉色选暖棕与发色呼应。",
            "eyeshadow": "暖棕、红棕、枫叶色系，眼窝加深制造深邃感，眼中用细闪提亮。",
            "liner": "深棕眼线笔填内眼线，眼尾平拉微微上扬，睫毛卷翘刷浓密型。",
            "blush": "砖红或杏橘腮红，位置略靠内扫，配合秋日暖调更显气色。",
            "contour": "修容适度加强轮廓，高光选细闪香槟色，避免过亮抢眼。",
            "lip": "红棕、枫叶、豆沙红唇膏，哑光质地更应季；先厚涂润唇膏 5 分钟再上色防干裂。",
            "touchup": "唇部容易干，随身带润唇膏；底妆浮粉时用保湿喷雾 + 少量粉底按压补妆。",
            "avoid": "忌全脸哑光厚粉、忌唇部干裂直接上哑光唇、忌冷调粉底在暖光下显灰。",
        }
    return {
        "prep": "温水温和洁面 + 高保湿精华 + 面霜，防晒选滋润型，妆前可用保湿妆前乳填补干纹。",
        "base": "高保湿粉底或滋润气垫，少量多次薄涂，用微湿美妆蛋按压，避免干皮卡粉起皮。",
        "concealer": "眼下用滋润型遮瑕，点按不要拉扯，干纹处先涂眼霜打底再遮。",
        "set": "以定妆喷雾为主，散粉只在鼻翼、额头少量轻压，脸颊尽量不扫粉防起皮。",
        "brow": "眉笔 + 眉粉组合，眉形清晰利落，眉色偏深棕，注意眉毛也要保湿不起屑。",
        "eyeshadow": "大地色加深眼窝，暖棕晕染过渡，眼中用细闪提亮，避免大面积冷色。",
        "liner": "眼线可略加粗提神，睫毛刷浓密卷翘型，放大眼神显得有精神。",
        "blush": "玫瑰或莓果色腮红，位置稍高显红润，可用膏状腮红更服帖不卡粉。",
        "contour": "修容适度即可，高光选滋润膏状质地，避免粉状高光卡纹。",
        "lip": "滋润正红、莓果或红棕唇膏，先厚涂润唇膏 10 分钟软化唇部再上色。",
        "touchup": "室内外温差大，进室内先吸油再补妆；随身带润唇膏与保湿喷雾防干。",
        "avoid": "忌干皮直接上哑光粉底、忌频繁补粉导致斑驳、忌冷调过重显气色不足。",
    }


# ============ 妆容：场景覆盖（只覆盖有差异的步骤） ============
def _makeup_scene_steps(scene):
    """按场景返回需要覆盖的步骤与场景标签。"""
    table = {
        "commute": ("通勤", {
            "base": "哑光持妆粉底，遮瑕均匀，整体干净利落，重点是不泛油不脱妆。",
            "eyeshadow": "哑光大地色眼影，浅棕打底 + 中棕加深眼尾，不叠加珠光。",
            "liner": "极细内眼线，眼尾不拉长或只拉 1mm，睫毛自然卷翘即可。",
            "blush": "裸粉或浅豆沙腮红，淡淡一层提升气色不抢眼。",
            "lip": "裸粉、豆沙等低饱和唇膏，选持久不沾杯质地，方便喝水开会。",
            "touchup": "午休补一次 T 区散粉与唇色即可，通勤妆以省时为主。",
            "avoid": "忌浓重眼影、忌亮片、忌夸张唇色，办公室光线下容易显突兀。",
        }),
        "trip": ("出游", {
            "prep": "防晒要足量并随身补涂，妆前用控油保湿型，户外优先防汗。",
            "base": "水光肌轻薄底妆，避免厚涂，户外出汗后厚底妆最容易斑驳。",
            "set": "定妆喷雾 + T 区散粉双重定妆，随身带吸油纸和小包装散粉。",
            "eyeshadow": "橘粉、蜜桃色系眼影，卧蚕提亮，拍照更显元气。",
            "liner": "防水眼线 + 防水睫毛膏，户外活动量大会出汗，防水优先。",
            "blush": "蜜桃或珊瑚色腮红，位置略靠上，拍照显气色。",
            "lip": "亮泽唇蜜或染唇液，蜜桃、珊瑚色，补涂方便不挑状态。",
            "touchup": "每 3~4 小时补一次防晒与唇色，出油先吸油再补粉。",
            "avoid": "忌厚重底妆、忌不防水眼妆、忌忘记补防晒。",
        }),
        "date": ("约会", {
            "base": "清透光泽底妆，底妆轻薄保留皮肤质感，重点在光线下自然。",
            "eyeshadow": "粉橘眼影 + 卧蚕提亮，眼中少量细闪，眼神柔和有神。",
            "liner": "棕色眼线眼尾微微下垂拉长，营造温柔感，睫毛纤长不结块。",
            "blush": "柔焦玫瑰或蜜桃腮红，打在苹果肌偏上，营造自然红晕。",
            "lip": "蜜桃、玫瑰色水光唇，可叠唇蜜，注意不要沾到牙齿。",
            "touchup": "约会前补一次唇色与腮红，用餐后先擦嘴再补唇。",
            "avoid": "忌浓重修容、忌过白底妆、忌哑光深色唇显距离感。",
        }),
        "interview": ("面试", {
            "base": "哑光持妆底妆，遮瑕均匀无油光，整体干净利落有精神。",
            "brow": "眉形提前修整干净，眉色自然，眉尾清晰不杂乱。",
            "eyeshadow": "哑光大地色，浅色打底 + 浅棕轻扫眼窝，完全不叠加珠光。",
            "liner": "细窄内眼线，眼尾不拉长，睫毛自然卷翘不夸张。",
            "blush": "极淡裸粉腮红，只需一点气色，不宜明显。",
            "lip": "裸粉或豆沙低饱和唇膏，端庄不显夸张。",
            "avoid": "忌亮片、忌浓眉、忌鲜艳唇色、忌浓香水。",
        }),
        "party": ("派对", {
            "base": "高遮瑕底妆，轮廓修容立体，腮红偏气场色，灯光下更立体。",
            "eyeshadow": "珠光或亮片眼影叠加，眼中到眼尾渐层加深，可加眼尾提亮。",
            "liner": "上扬眼线勾勒眼型，睫毛浓密卷翘，可搭配自然款假睫毛。",
            "blush": "玫瑰或砖红腮红，位置偏高，配合修容强化轮廓。",
            "contour": "修容加强颧骨与下颌线，高光点颧骨、鼻梁、眉骨，灯光下有层次。",
            "lip": "正红、莓果或金属感唇釉，妆面有存在感。",
            "touchup": "随身带唇釉与吸油纸，灯光热容易出油，及时吸油补妆。",
            "avoid": "忌底妆过厚假面、忌眼影与唇色同时过重，选一个重点即可。",
        }),
        "sweet": ("甜美", {
            "base": "水光奶油肌底妆，轻薄通透保留皮肤光泽。",
            "eyeshadow": "粉棕眼影 + 卧蚕提亮，眼型偏圆，睫毛纤长根根分明。",
            "liner": "棕色眼线只填内眼线，眼尾微微下拉，眼神更柔和。",
            "blush": "团状腮红打在苹果肌正中，草莓或粉调，显嫩。",
            "lip": "水润蜜桃、草莓色唇釉，可做咬唇效果。",
            "avoid": "忌浓重修容、忌哑光深唇、忌眼线过粗。",
        }),
        "retro": ("复古", {
            "base": "哑光带瓷感底妆，遮瑕到位，肤色均匀。",
            "brow": "浓眉有型，眉峰略高，眉色偏深棕或黑棕。",
            "eyeshadow": "红棕或橘棕眼影，眼窝加深，眼尾向外晕染。",
            "liner": "上扬眼线勾勒眼尾，可略粗，配合浓密睫毛。",
            "contour": "修容强调颧骨与下颌线，高光克制，整体偏哑光质感。",
            "lip": "哑光红棕或复古正红唇，唇线清晰饱满。",
            "avoid": "忌清透水光底妆、忌淡色唇、忌眉形过淡。",
        }),
        "rainy": ("雨天", {
            "prep": "妆前控油 + 保湿，选防水型妆前乳，减少雨水与湿气影响。",
            "base": "高持妆防水底妆，妆前控油，上完用定妆喷雾二次固妆。",
            "set": "散粉 + 定妆喷雾双层定妆，重点压 T 区与鼻翼。",
            "eyeshadow": "低饱和大地色，避免大面积晕染型眼影，减少花妆风险。",
            "liner": "防水眼线 + 防水睫毛膏，绝对避免普通睫毛膏。",
            "lip": "持久唇釉或染唇液，豆沙、红棕不易掉色，避免滋润型易蹭掉。",
            "touchup": "随身带纸巾先按压吸湿再补妆，不要直接擦，容易擦花一片。",
            "avoid": "忌非防水眼妆、忌厚重粉底遇湿结块、忌只带雨伞不做定妆。",
        }),
        "snowy": ("雪景", {
            "prep": "高保湿妆前，雪天冷风容易吹干起皮，先做好保湿打底。",
            "base": "水润保湿底妆，避免哑光厚粉，冷光下更容易显干纹。",
            "eyeshadow": "冷调粉棕眼影，睫毛卷翘，眼头提亮增强通透感。",
            "blush": "腮红适当加重提升红润感，选玫瑰或莓果色，与冷白雪景呼应。",
            "lip": "莓果或正红滋润唇膏，冷调显白，注意唇部保湿。",
            "avoid": "忌过干哑光妆面、忌腮红过淡显得没气色、忌冷调过重显病态。",
        }),
    }
    return table.get(scene, ("", {}))


def recommend_makeup(weather, skin_type="中性", skin_tone="自然偏白", scene="auto"):
    """
    根据天气、肤质、肤色、场景推荐完整 12 步妆容流程。
    返回 dict: 风格、steps（(标签, 内容) 列表）、小贴士、图集、场景标签、温度档
    """
    if not weather:
        base = _makeup_base_steps("spring")
        return {
            "style": "清爽通勤妆",
            "step_list": [(label, base.get(key, "")) for key, label in MAKEUP_STEP_LABELS],
            "tips": "天气信息获取失败，以下为通用建议。",
            "images": ["makeup_default.jpg"],
            "scene": "通用",
            "temp_key": "spring",
            "temp_band": "温和",
        }

    temp = weather["temperature"]
    humidity = weather["humidity"]
    code = weather["weather_code"]
    rainy = code in RAIN_CODES
    snowy = code in SNOW_CODES

    # 1) 温度分档：基础风格 + 图集 + 全流程
    if temp >= 28:
        style = "清爽夏日裸妆"
        images = ["makeup_summer.jpg", "makeup_summer_2.jpg", "makeup_summer_3.jpg"]
        temp_key, band = "summer", "炎热"
    elif temp >= 15:
        style = "温柔日常妆"
        images = ["makeup_spring.jpg", "makeup_spring_2.jpg", "makeup_spring_3.jpg"]
        temp_key, band = "spring", "温和"
    elif temp >= 5:
        style = "暖棕秋冬妆"
        images = ["makeup_autumn.jpg", "makeup_autumn_2.jpg", "makeup_autumn_3.jpg"]
        temp_key, band = "autumn", "凉爽"
    else:
        style = "暖冬氛围感妆"
        images = ["makeup_winter.jpg", "makeup_winter_2.jpg", "makeup_winter_3.jpg"]
        temp_key, band = "winter", "寒冷"

    steps = _makeup_base_steps(temp_key)

    # 2) 场景覆盖（auto 时按天气自动落到雨天 / 雪景）
    scene_key = scene
    if scene == "auto":
        scene_key = "rainy" if rainy else ("snowy" if snowy else "")

    scene_label = ""
    if scene_key:
        scene_label, override = _makeup_scene_steps(scene_key)
        if override:
            steps.update(override)
            style = {
                "commute": "干练通勤淡妆", "trip": "出游元气淡妆", "date": "约会甜美妆",
                "interview": "面试正式妆", "party": "派对精致妆", "sweet": "日系甜美妆",
                "retro": "复古港风妆", "rainy": "雨天防脱妆", "snowy": "雪景氛围妆",
            }.get(scene_key, style)
        scene_img = {
            "commute": ["makeup_commute.jpg"], "trip": ["makeup_trip.jpg"],
            "rainy": ["makeup_rainy.jpg"], "snowy": ["makeup_snowy.jpg"],
            "date": ["makeup_spring_3.jpg"], "interview": ["makeup_commute.jpg"],
            "party": ["makeup_winter.jpg"], "sweet": ["makeup_spring.jpg"],
            "retro": ["makeup_autumn.jpg"],
        }.get(scene_key)
        if scene_img:
            images = scene_img

    # 3) 肤质覆盖（妆前 + 定妆 + 补妆）
    skin_tip = _skin_type_tip(skin_type)
    if skin_tip:
        steps["prep"] += f" 【{skin_type}肤质】{skin_tip}"
        if skin_type == "油性":
            steps["set"] = "以控油散粉为主分层定妆，T 区可叠压两次，最后定妆喷雾锁妆；随身备吸油纸。"
            steps["touchup"] = "出油先用吸油纸按压吸油，再薄补散粉，忌直接叠粉结块。"
        elif skin_type == "干性":
            steps["set"] = "以保湿定妆喷雾为主，散粉只在鼻翼、额头少量，两颊尽量不扫粉。"
            steps["touchup"] = "浮粉时先喷保湿喷雾软化，再用少量粉底按压补妆。"
        elif skin_type == "混合":
            steps["set"] = "分区定妆：T 区散粉压实，两颊用定妆喷雾，兼顾控油与保湿。"
            steps["touchup"] = "T 区吸油补粉，两颊补妆以喷雾 + 少量粉底为主。"
        else:
            steps["set"] = "全脸薄扫透明散粉后用定妆喷雾锁妆，干区可少扫，兼顾持妆与舒适。"
            steps["touchup"] = "补妆前先吸油或喷雾软化，再少量补粉与唇色。"

    # 4) 肤色覆盖（分别落到 底妆 / 唇妆 / 腮红 三步）
    tone = _skin_tone_tip(skin_tone)
    if tone:
        steps["base"] += f" 【{skin_tone}】{tone['base']}。"
        steps["lip"] += f" 【{skin_tone}】{tone['lip']}。"
        steps["blush"] += f" 【{skin_tone}】{tone['blush']}。"

    # 5) 天气状况叠加
    if rainy:
        tips = "雨天湿度大，底妆优先防水防脱，眼妆务必用防水眼线和睫毛膏，随身带纸巾按压吸湿。"
    elif snowy:
        tips = "雪天光线偏冷，腮红可适当加重提升红润感，注意唇部与面部保湿。"
    elif humidity >= 70:
        tips = "湿度较高，定妆要到位，T 区可叠压散粉，避免妆容黏腻。"
    elif humidity <= 30:
        tips = "空气干燥，妆前加强补水，底妆选滋润型，避免浮粉卡纹。"
    else:
        tips = "湿度适中，按上述流程上妆即可，注意定妆与补妆节奏。"

    return {
        "style": style,
        "step_list": [(label, steps.get(key, "")) for key, label in MAKEUP_STEP_LABELS],
        "tips": tips,
        "images": images,
        "scene": scene_label or "日常",
        "temp_key": temp_key,
        "temp_band": band,
    }


# ============ 穿搭：温度档 × 性别 基础清单 ============
def _outfit_base(temp_key, gender):
    """按温度档与性别返回基础穿搭清单（外套/内搭/下装/鞋/袜/面料/配色/叠穿/避雷）。"""
    female = gender == "女"
    data = {
        ("summer", True): {
            "coat": "无需外套，室内空调强可备一件薄开衫或防晒衣",
            "top": "短袖 T 恤、吊带或薄衬衫，棉麻透气材质",
            "bottom": "短裤、短裙、阔腿裤或薄款长裤",
            "shoes": "凉鞋、帆布鞋或透气运动鞋",
            "socks": "隐形船袜或薄棉短袜，裙装可光腿",
            "acc": "墨镜、草帽或细手链，防晒同时提升造型",
            "bag": "藤编包、帆布包或轻便斜挎包",
            "fabric": "棉、麻、雪纺、速干面料，透气排汗优先",
            "colors": "主色浅蓝或白，辅色米色，点缀浅粉，整体清爽",
            "layering": "单层为主，室内空调备薄开衫，避免忽冷忽热",
            "avoid": "忌化纤不透气、忌深色大面积吸热、忌新鞋长时间步行",
        },
        ("summer", False): {
            "coat": "无需外套，可备一件薄防晒外套应对空调与日晒",
            "top": "短袖 T 恤、Polo 衫或薄棉麻衬衫，版型宽松",
            "bottom": "休闲短裤、工装裤或薄款直筒长裤",
            "shoes": "板鞋、帆布鞋或透气运动鞋",
            "socks": "低帮隐形袜或薄棉袜，避免高筒闷脚",
            "acc": "墨镜、简约腕表或棒球帽，利落不累赘",
            "bag": "斜挎小包或轻薄双肩包",
            "fabric": "纯棉、麻、速干功能性面料",
            "colors": "主色白或浅灰，辅色卡其、藏蓝，整体清爽利落",
            "layering": "单层为主，商务场合备薄衬衫外套",
            "avoid": "忌紧身不透气、忌背心出入正式场合、忌深色吸热",
        },
        ("spring", True): {
            "coat": "风衣、薄西装或牛仔外套，早晚加一件",
            "top": "长袖 T 恤、薄针织或衬衫",
            "bottom": "牛仔裤、休闲长裤或过膝半裙",
            "shoes": "小白鞋、休闲鞋或短靴",
            "socks": "中筒棉袜或薄打底袜，裙装配裸色/黑色打底",
            "acc": "丝巾或细项链、贝雷帽，呼应春秋氛围",
            "bag": "中号托特或斜挎包，容量够放薄外套",
            "fabric": "针织、棉质、薄风衣料，厚度适中方便叠穿",
            "colors": "主色奶茶或卡其，辅色豆绿、雾蓝，柔和大地色系",
            "layering": "三件式叠穿：内搭 + 针织 + 薄外套，午后可脱外层",
            "avoid": "忌只穿单件早晚受凉、忌厚外套过于闷热",
        },
        ("spring", False): {
            "coat": "夹克、薄风衣或牛仔外套，方便穿脱",
            "top": "衬衫、薄针织或卫衣",
            "bottom": "直筒牛仔裤、休闲西裤或工装长裤",
            "shoes": "板鞋、休闲皮鞋或低帮靴",
            "socks": "中筒棉袜，颜色与裤装呼应",
            "acc": "棒球帽或简约腕表，克制有型",
            "bag": "单肩包或轻便双肩包",
            "fabric": "棉、针织、斜纹布，兼顾挺括与透气",
            "colors": "主色卡其或藏蓝，辅色灰绿、米白，沉稳大地色",
            "layering": "内搭 + 薄外套两层，早晚加一层针织",
            "avoid": "忌单件 T 恤过早晚、忌裤长堆积拖沓",
        },
        ("autumn", True): {
            "coat": "风衣、薄棉服或短款毛呢外套",
            "top": "毛衣、卫衣内搭长袖打底",
            "bottom": "厚牛仔裤、灯芯绒裤或加绒半裙配打底袜",
            "shoes": "短靴、马丁靴或加绒休闲鞋",
            "socks": "加厚棉袜或薄绒打底袜，裙装配光腿神器",
            "acc": "格纹围巾或针织帽，秋日叠穿点睛",
            "bag": "皮质托特或中号斜挎，容量实用",
            "fabric": "羊毛、灯芯绒、厚棉，保暖且有质感",
            "colors": "主色焦糖或棕红，辅色橄榄绿、灰色，暖调秋系",
            "layering": "内搭 + 针织 + 外套三层，围巾备用防风",
            "avoid": "忌单层薄衣、忌裤脚过长拖地、忌凉鞋配厚袜",
        },
        ("autumn", False): {
            "coat": "夹克、风衣或薄棉服",
            "top": "针织毛衣、卫衣内搭长袖",
            "bottom": "厚牛仔裤、休闲工装裤或灯芯绒长裤",
            "shoes": "马丁靴、工装靴或加绒休闲鞋",
            "socks": "加厚棉袜，与靴子搭配选同色系",
            "acc": "纯色围巾或针织帽，保暖兼造型",
            "bag": "单肩包或工装斜挎包",
            "fabric": "羊毛混纺、灯芯绒、厚棉斜纹",
            "colors": "主色棕褐或藏蓝，辅色军绿、深灰，暖调沉稳",
            "layering": "内搭 + 针织 + 外套三层，风大加围巾",
            "avoid": "忌薄外套单穿、忌裤脚堆在鞋面显拖沓",
        },
        ("winter", True): {
            "coat": "羽绒服或厚呢大衣，注意领口袖口防风",
            "top": "毛衣或针织打底 + 保暖内衣，内薄外厚",
            "bottom": "加绒长裤、羽绒裤或厚呢裙配保暖袜",
            "shoes": "保暖雪地靴或加绒皮鞋，防滑优先",
            "socks": "加绒厚袜或羊毛袜，可叠穿两层",
            "acc": "围巾、针织帽、手套三件套，必要时加耳罩",
            "bag": "中号背包或手提包，注意与厚外套肩带不挤",
            "fabric": "羽绒、羊毛、抓绒，外层防风内层保暖",
            "colors": "主色黑或藏蓝，辅色灰、酒红，深色耐脏，亮色围巾点缀",
            "layering": "保暖内衣 + 毛衣 + 羽绒/大衣三层，帽子围巾手套齐备",
            "avoid": "忌只求厚不防风、忌雪地穿布鞋、忌裤脚积雪",
        },
        ("winter", False): {
            "coat": "厚羽绒服或棉服，选防风面料",
            "top": "毛衣或抓绒打底 + 保暖内衣",
            "bottom": "加绒长裤、工装棉裤或厚牛仔裤",
            "shoes": "保暖雪地靴、加绒皮鞋或防滑运动鞋",
            "socks": "加厚羊毛袜，靴子内可加一层薄绒袜",
            "acc": "围巾、针织帽、手套，深色为主易搭配",
            "bag": "双肩包或斜挎包，注意不压厚外套",
            "fabric": "羽绒、抓绒、羊毛，外层防风内层锁温",
            "colors": "主色黑或深灰，辅色藏蓝、深棕，围巾帽子提亮",
            "layering": "保暖内衣 + 毛衣 + 羽绒三层，注意内层便于穿脱",
            "avoid": "忌单层厚外套内无打底、忌雪天穿低帮鞋、忌裤脚拖地沾雪",
        },
    }
    return dict(data[(temp_key, female)])


# ============ 穿搭：风格覆盖（外套/内搭/下装/鞋/配饰/包袋/配色） ============
def _style_outfit(style, gender, temp_key):
    """风格偏好 -> 单品覆盖（按性别给不同版型）；未覆盖字段沿用基础款。"""
    F = {
        "随性休闲": {
            "coat": "宽松开衫、牛仔外套或用 oversize 衬衫当外搭",
            "top": "大版型卫衣、宽松 T 恤或针织开衫叠穿，版型舒适无束缚",
            "bottom": "直筒牛仔裤、休闲阔腿裤或随性半裙",
            "shoes": "帆布鞋、小白鞋或休闲板鞋",
            "acc": "棒球帽、细项链或简约手环，随性不刻意",
            "bag": "帆布托特包或斜挎小包",
            "colors": "主色牛仔蓝，辅色米白、浅灰，点缀卡其，松弛基础色",
        },
        "简约通勤": {
            "coat": "西装外套或挺括风衣，肩线利落",
            "top": "衬衫或薄针织塞衣角，线条干净",
            "bottom": "烟管裤、直筒西裤或过膝半裙",
            "shoes": "乐福鞋、低跟踝靴或简约通勤鞋",
            "acc": "细腰带、简约耳钉或通勤手表，克制有质感",
            "bag": "结构感手提包或中号托特包",
            "colors": "主色黑白，辅色藏蓝、驼色，低饱和干练配色",
        },
        "精致约会": {
            "coat": "短款小香风外套或垂感开衫",
            "top": "雪纺衫、蕾丝上衣或质感针织，可带设计感细节",
            "bottom": "碎花裙、A 字半裙或垂感阔腿裤",
            "shoes": "细带凉鞋、小高跟或精致短靴",
            "acc": "珍珠耳饰、细链项链或丝巾，点睛但不过量",
            "bag": "小方包或链条包",
            "colors": "主色柔粉或奶白，辅色酒红、香槟，温柔显气色",
        },
        "运动机能": {
            "coat": "防风冲锋衣或运动外套，轻量好收纳",
            "top": "速干 T 恤或运动卫衣，排汗透气",
            "bottom": "束脚运动裤、工装束脚裤或瑜伽leggings外搭短裤",
            "shoes": "专业运动鞋、跑鞋或户外徒步鞋",
            "acc": "运动手表、发带或腰包，功能优先",
            "bag": "运动双肩包或轻便腰包",
            "colors": "主色黑灰，辅色藏蓝，荧光色小面积点缀",
        },
        "学院青春": {
            "coat": "针织开衫、短款棒球服或牛角扣大衣，带学院制服感",
            "top": "衬衫配针织背心，或带小翻领的贴身上衣",
            "bottom": "百褶裙、A 字短裙或直筒牛仔裤",
            "shoes": "乐福鞋、玛丽珍鞋或干净白球鞋",
            "acc": "发箍、细格纹围巾或帆布挂饰，干净学生气",
            "bag": "学院风剑桥包或双肩书包",
            "colors": "主色藏蓝或米白，辅色酒红，格纹条纹点缀",
        },
        "复古文艺": {
            "coat": "复古西装、麂皮夹克或长款风衣，垂感要好",
            "top": "复古花衬衫、荷叶边衬衫或针织 Polo",
            "bottom": "高腰微喇裤、直筒牛仔或过膝印花裙",
            "shoes": "乐福鞋、复古玛丽珍或及踝短靴",
            "acc": "贝雷帽、珍珠耳饰或复古丝巾，克制的旧时光感",
            "bag": "复古腋下包或皮质小挎包",
            "colors": "主色焦糖或墨绿，辅色酒红、奶油，复古低饱和",
        },
        "度假休闲": {
            "coat": "亚麻衬衫敞开当外搭、薄防晒开衫或针织披肩",
            "top": "吊带、露肩上衣或宽松亚麻衬衫",
            "bottom": "长款印花裙、亚麻阔腿裤或垂感短裤",
            "shoes": "平底凉鞋、草编坡跟或帆布鞋",
            "acc": "草帽、大框墨镜或贝壳耳饰，度假氛围",
            "bag": "草编包、藤编手袋或大容量托特",
            "colors": "主色米白或沙色，辅色海蓝、珊瑚，清爽度假色",
        },
        "街头潮流": {
            "coat": "oversize 夹克、棒球服或工装外套，版型要大",
            "top": "短款卫衣、crop 上衣或大印花 T 恤",
            "bottom": "工装裤、直筒宽松牛仔或运动束脚裤",
            "shoes": "老爹鞋、厚底运动鞋或高帮板鞋",
            "acc": "棒球帽、墨镜或金属链条饰品，态度感造型",
            "bag": "腰包、斜挎小包或机能双肩包",
            "colors": "黑白灰打底，荧光绿或亮紫单点撞色",
        },
    }
    M = {
        "随性休闲": {
            "coat": "工装夹克、牛仔外套或宽松衬衫外套",
            "top": "宽松卫衣、连帽衫或休闲衬衫，落肩版型",
            "bottom": "直筒牛仔裤、工装裤或宽松休闲裤",
            "shoes": "板鞋、帆布鞋或复古慢跑鞋",
            "acc": "棒球帽或简约运动手表，干净不堆砌",
            "bag": "帆布斜挎包或轻便双肩包",
            "colors": "主色牛仔蓝或灰，辅色卡其、军绿，松弛基础色",
        },
        "简约通勤": {
            "coat": "西装夹克或针织开衫，肩线挺括",
            "top": "衬衫或薄针织，领口整齐",
            "bottom": "修身直筒西裤或弹力牛仔裤，裤线整齐",
            "shoes": "德比鞋、休闲皮鞋或干净板鞋",
            "acc": "简约腕表或窄版皮带，细节克制",
            "bag": "皮质公文包或方形单肩包",
            "colors": "主色藏蓝或灰，辅色棕、米白，沉稳干练",
        },
        "精致约会": {
            "coat": "质感风衣或短款羊毛大衣，剪裁合身",
            "top": "质感针织衫或衬衫，注重面料与剪裁",
            "bottom": "垂感西裤或合身休闲裤，避免过于宽松",
            "shoes": "皮质休闲鞋、切尔西靴或利落短靴",
            "acc": "简约腕表或细链条项链，精致不夸张",
            "bag": "皮质单肩包或手拿包",
            "colors": "主色深棕或墨绿，辅色酒红、藏蓝，有质感配色",
        },
        "运动机能": {
            "coat": "防风冲锋衣或运动夹克，轻量防风",
            "top": "速干运动 T 恤或抓绒卫衣",
            "bottom": "束脚运动裤、工装裤或户外长裤",
            "shoes": "跑鞋、户外徒步鞋或复古运动鞋",
            "acc": "运动手表、运动腰包或压缩护臂，功能优先",
            "bag": "运动双肩包或抽绳包",
            "colors": "主色黑或深蓝，辅色灰，橙绿小面积点缀",
        },
        "学院青春": {
            "coat": "棒球服、牛角扣大衣或针织开衫，学生气",
            "top": "衬衫配针织背心，或 Polo 衫打底",
            "bottom": "直筒卡其裤、深色直筒牛仔或五分西裤",
            "shoes": "乐福鞋、白球鞋或德比鞋",
            "acc": "针织领带、格纹围巾或棒球帽，干净利落",
            "bag": "帆布双肩包或剑桥包",
            "colors": "主色藏蓝或卡其，辅色米白，格纹条纹点缀",
        },
        "复古文艺": {
            "coat": "复古夹克、灯芯绒外套或格纹西装",
            "top": "复古花衬衫、针织 Polo 或纯色衬衫",
            "bottom": "高腰直筒西裤、灯芯绒裤或微喇牛仔",
            "shoes": "乐福鞋、切尔西靴或复古皮鞋",
            "acc": "复古墨镜、贝雷帽或怀表链，细节有故事感",
            "bag": "皮质邮差包或复古手提包",
            "colors": "主色焦糖或深棕，辅色墨绿、酒红，复古低饱和",
        },
        "度假休闲": {
            "coat": "亚麻衬衫敞开当外套或薄针织开衫",
            "top": "亚麻衬衫、古巴领短袖或纯棉 T 恤",
            "bottom": "亚麻长裤、休闲短裤或轻薄直筒裤",
            "shoes": "帆布鞋、皮凉鞋或草编底鞋",
            "acc": "草帽、墨镜或编织手绳，松弛度假感",
            "bag": "帆布托特或草编单肩包",
            "colors": "主色米白或沙色，辅色海蓝、橄榄，清爽度假色",
        },
        "街头潮流": {
            "coat": "oversize 工装夹克、棒球服或机能外套",
            "top": "大版型 T 恤、连帽卫衣或衬衫外穿",
            "bottom": "工装裤、宽松直筒牛仔或束脚运动裤",
            "shoes": "老爹鞋、高帮板鞋或厚底运动鞋",
            "acc": "棒球帽、链条项链或墨镜，街头态度",
            "bag": "斜挎腰包或机能双肩包",
            "colors": "黑白灰打底，亮橙或荧光绿单点撞色",
        },
    }
    table = F if gender == "女" else M
    return table.get(style)


def recommend_outfit(weather, scene="日常通勤", gender="女", style="随性休闲"):
    """
    根据天气、场景、性别与风格偏好推荐完整穿搭清单。
    返回 items（(标签, 内容) 列表）、配色、提示、图集等。
    """
    if gender not in GENDERS:
        gender = "女"
    if style not in OUTFIT_STYLES:
        style = "随性休闲"

    if not weather:
        base = _outfit_base("spring", gender)
        return {
            "temp_band": "未知",
            "item_list": [(label, base.get(key, "")) for key, label in OUTFIT_ITEM_LABELS],
            "colors": base["colors"],
            "tips": "天气信息获取失败，以下为通用建议。",
            "weather_label": "通用",
            "images": ["outfit_default.jpg"],
            "gender": gender,
            "style": style,
            "temp_key": "spring",
        }

    temp = weather["temperature"]
    code = weather["weather_code"]
    windy = weather.get("wind_speed", 0) >= 20
    rainy = code in RAIN_CODES
    snowy = code in SNOW_CODES

    # 1) 温度档 × 性别：基础清单
    if temp >= 28:
        band, temp_key = "炎热", "summer"
        tips = "高温注意防晒，出汗多选速干面料，随身补水。"
    elif temp >= 15:
        band, temp_key = "温和", "spring"
        tips = "昼夜温差较大，方便穿脱的叠穿最稳妥。"
    elif temp >= 5:
        band, temp_key = "凉爽", "autumn"
        tips = "风大时注意颈部保暖，可选围巾叠穿。"
    else:
        band, temp_key = "寒冷", "winter"
        tips = "室内外温差大，内层便于穿脱；出门注意护手护耳。"

    items = _outfit_base(temp_key, gender)

    # 2) 风格偏好覆盖（在温度基础上换版型与搭配思路）
    style_override = _style_outfit(style, gender, temp_key)
    if style_override:
        for k, v in style_override.items():
            items[k] = v

    # 图集：优先「温度×性别×风格」专属图，缺图回退到温度性别通用图
    g_key = "f" if gender == "女" else "m"
    s_key = {"随性休闲": "casual", "简约通勤": "commute",
             "精致约会": "date", "运动机能": "sport",
             "学院青春": "preppy", "复古文艺": "retro",
             "度假休闲": "resort", "街头潮流": "street"}.get(style, "casual")
    style_img = f"outfit_{temp_key}_{g_key}_{s_key}.jpg"
    generic = [f"outfit_{temp_key}_{g_key}.jpg", f"outfit_{temp_key}_{g_key}_2.jpg"]
    images = [style_img] if os.path.exists(os.path.join(IMG_DIR, style_img)) else generic

    # 3) 天气状况叠加
    weather_label = weather["weather_text"]
    if rainy:
        tips += " 雨天建议穿防水外套、备伞，鞋履选防滑不怕湿的款式，避免布鞋。"
        items["shoes"] += "；雨天优先防水防滑款，避开布面"
        items["colors"] += "；雨天选耐脏深色，避免浅色下装溅湿显脏"
        items["avoid"] += "；雨天忌布鞋、忌拖地长裤"
    elif snowy:
        tips += " 雪天注意防滑保暖，裤脚避免拖地，鞋子优先防滑防水。"
        items["shoes"] += "；雪天优先防滑防水款"
        items["avoid"] += "；雪天忌光滑鞋底、忌拖地裤脚"
    elif windy:
        tips += " 风力较大，外套选防风面料，长裙注意防吹翻。"
        items["coat"] += "；风力较大，选防风面料或收口设计"

    # 4) 场景微调（tips + 面料）
    scene_tips = {
        "日常通勤": "版型利落简约，配色低调百搭，方便久坐与挤公共交通。",
        "出游逛街": "以舒适耐走为主，方便步行与拍照，可搭配亮色小配饰。",
        "约会聚餐": "可选有质感的单品，注重版型与配色协调，整体精致但不夸张。",
        "运动休闲": "速干运动面料为主，宽松透气，运动鞋最便于活动。",
        "正式商务": "选挺括面料与合身剪裁，配色沉稳，避免过于休闲的款式。",
        "校园青春": "单品宽松有活力，配色明快，便于长时间步行与课间走动。",
    }
    tips += f" 【{scene}】{scene_tips.get(scene, '')}"

    scene_fabric = {
        "正式商务": "；商务场合优先羊毛混纺、挺括衬布等易打理面料",
        "运动休闲": "；优先速干、弹力、透气功能面料",
        "出游逛街": "；选耐磨、易打理、抗皱面料",
        "约会聚餐": "；选有垂感或质感明显的面料",
        "校园青春": "；选耐洗耐磨的棉质与牛仔",
        "日常通勤": "；选抗皱免烫、通勤易打理面料",
    }
    items["fabric"] += scene_fabric.get(scene, "")

    return {
        "temp_band": band,
        "item_list": [(label, items.get(key, "")) for key, label in OUTFIT_ITEM_LABELS],
        "colors": items["colors"],
        "tips": tips,
        "images": images,
        "weather_label": weather_label,
        "gender": gender,
        "style": style,
        "temp_key": temp_key,
    }

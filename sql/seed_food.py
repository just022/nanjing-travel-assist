"""创建并初始化「城市特色美食」表。

幂等：按 food_name 判断，已存在则更新文案字段，不重复插入。
运行：.venv\\Scripts\\python.exe sql\\seed_food.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import FoodSpecialty, db

FOODS = [
    {
        "food_name": "鸭血粉丝汤", "category": "鸭味经典", "image": "food_01.jpg",
        "flavor": "鲜香微辣", "price": "15—25 元/碗", "area": "夫子庙 · 三山街",
        "shops": "回味；鸭得堡；小金陵", "best_time": "全天", "nearest_station": "夫子庙",
        "tags": "南京名片,人气第一,汤头鲜", "sort": 1,
        "description": "南京的国民小吃。老鸭架与猪骨同熬的清汤打底，鸭血、鸭肝、鸭肠、油豆腐泡在汤里，粉丝吸饱汤汁后滑溜弹牙，撒一把香菜和辣油才算齐活。",
        "tip": "先喝一口原汤再加辣油，鸭肠别泡太久会老；点单可以说「全套」或「少肝多血」，量给得很实在。",
    },
    {
        "food_name": "盐水鸭", "category": "鸭味经典", "image": "food_02.jpg",
        "flavor": "咸鲜回甘", "price": "40—60 元/斤", "area": "新街口 · 三山街",
        "shops": "桂花鸭（韩复兴）；小苏州", "best_time": "全天", "nearest_station": "三山街",
        "tags": "非遗,冷盘,桂花香", "sort": 2,
        "description": "又称「桂花鸭」，中秋前后桂花盛开时腌制的最香。低温慢煮后皮白肉嫩、骨里带香，肥而不腻，是南京人饭桌上最日常的一道冷盘。",
        "tip": "买现斩的前脯更嫩，回家冷藏半小时再吃口感更紧实；配一瓶淡口啤酒或一杯雨花茶最好。",
    },
    {
        "food_name": "金陵烤鸭", "category": "鸭味经典", "image": "food_03.jpg",
        "flavor": "皮脆肉嫩、卤汁微甜", "price": "30—50 元/半只", "area": "水西门 · 评事街",
        "shops": "水西门烤鸭；章云板鸭", "best_time": "午 / 晚", "nearest_station": "三山街",
        "tags": "现斩,卤汁,本地人气", "sort": 3,
        "description": "与北京烤鸭不同，南京烤鸭讲究「皮脆、肉嫩、带卤」。烤好的鸭子斩块后浇一勺温热的甜咸卤汁，鸭皮吸汁后依然脆，是标准米饭杀手。",
        "tip": "一定要现斩现浇卤，打包建议卤汁单独装；半只够两人，整只适合三四个人再配两道素菜。",
    },
    {
        "food_name": "鸭油酥烧饼", "category": "面点小吃", "image": "food_04.jpg",
        "flavor": "酥香咸鲜", "price": "3—6 元/个", "area": "老门东 · 夫子庙",
        "shops": "奇芳阁；蒋有记", "best_time": "早 / 午", "nearest_station": "夫子庙",
        "tags": "现烤,层多,老字号", "sort": 4,
        "description": "用鸭油起酥，一层一层能撕出十几层，出炉时芝麻香混着鸭油香。咸口夹葱油，甜口夹桂花糖，配一碗鸭血粉丝汤是标准南京早饭。",
        "tip": "认准刚出炉的那一炉，凉了酥皮会回软；咸甜各来一个，配汤吃不容易腻。",
    },
    {
        "food_name": "小笼汤包", "category": "面点小吃", "image": "food_05.jpg",
        "flavor": "汤汁鲜甜", "price": "15—25 元/笼", "area": "鸡鸣寺 · 湖南路",
        "shops": "鸡鸣汤包；小厨娘", "best_time": "早 / 午", "nearest_station": "鸡鸣寺",
        "tags": "皮薄,汤汁多,常年排队", "sort": 5,
        "description": "南京汤包皮薄如纸、褶子朝下，一口咬开先吸汤。馅里猪皮冻化成的汤汁清亮微甜，蘸一点香醋和姜丝，配一碗蛋皮汤是经典组合。",
        "tip": "「先开窗、后喝汤、再蘸醋」，别一口闷会烫；上桌趁热三分钟内吃完皮最劲道。",
    },
    {
        "food_name": "牛肉锅贴", "category": "面点小吃", "image": "food_06.jpg",
        "flavor": "底脆馅鲜", "price": "10—18 元/两", "area": "评事街 · 七家湾",
        "shops": "李记清真馆；蒋有记", "best_time": "早 / 午", "nearest_station": "三山街",
        "tags": "清真,月牙形,现煎", "sort": 6,
        "description": "南京锅贴是月牙形，牛肉馅加牛骨汤打上劲，平底锅煎到金黄，底部焦脆、上部柔韧。老南京人习惯配一碗牛肉汤或牛杂汤。",
        "tip": "按「两」卖，一两四只，两个人点三两再配汤刚好；出锅前五分钟去排队最省时间。",
    },
    {
        "food_name": "皮肚面", "category": "面点小吃", "image": "food_07.jpg",
        "flavor": "汤浓料足", "price": "15—25 元/碗", "area": "秦淮 · 鼓楼",
        "shops": "易记皮肚面；杨记面馆", "best_time": "午", "nearest_station": "张府园",
        "tags": "大碗,料多,南京家常", "sort": 7,
        "description": "皮肚是猪皮油炸后泡发，吸汤能力极强。一碗面里卧着皮肚、肉丝、青菜、腰花或大排，汤头用猪骨熬到乳白，是南京人心里最踏实的一碗。",
        "tip": "面要「宽汤」还是「紧汤」可以提前说；皮肚加一份才够吃，怕咸可以让老板少放酱油。",
    },
    {
        "food_name": "老卤面", "category": "面点小吃", "image": "food_08.jpg",
        "flavor": "卤香浓郁", "price": "18—30 元/碗", "area": "城南",
        "shops": "刘长兴；绿柳居", "best_time": "早 / 午", "nearest_station": "三山街",
        "tags": "老卤,浇头多样,碱水面", "sort": 8,
        "description": "一锅老卤传几十年，卤汁浇头是关键。大肉、小排、熏鱼、素鸡任选，面条用碱水细面，拌上卤汁后颜色发亮，越吃越香。",
        "tip": "浇头可以双拼，大肉加熏鱼是本地常见搭配；面条过桥（另装）能避免泡软。",
    },
    {
        "food_name": "什锦豆腐涝", "category": "面点小吃", "image": "food_09.jpg",
        "flavor": "清淡鲜滑", "price": "6—12 元/碗", "area": "老门东",
        "shops": "蒋有记；奇芳阁", "best_time": "早", "nearest_station": "夫子庙",
        "tags": "素,温热,老南京早点", "sort": 9,
        "description": "豆腐脑的南京版本，浇头给得极足：虾米、榨菜末、木耳、黄花菜、肉末一样不少，再淋一勺辣油和香菜，豆香里全是鲜味。",
        "tip": "不吃辣提前说，辣油一浇就化不开；配一根油条或一块烧饼就是完整的南京早餐。",
    },
    {
        "food_name": "蒸儿糕", "category": "面点小吃", "image": "food_10.jpg",
        "flavor": "米香清甜", "price": "5—10 元/份", "area": "老门东 · 夫子庙",
        "shops": "老门东小吃摊；夫子庙小吃城", "best_time": "早 / 下午", "nearest_station": "夫子庙",
        "tags": "现蒸,米制,童年味", "sort": 10,
        "description": "米粉加糖浆倒进小竹筒蒸，出锅白胖微甜，口感像更紧实的发糕。老南京人小时候最常吃的街边点心，如今在老门东还能找到现蒸的摊子。",
        "tip": "趁热吃最松软，凉了会变硬；喜欢甜的可以要「双糖」，配豆浆当早餐也不违和。",
    },
    {
        "food_name": "赤豆元宵", "category": "甜品糕团", "image": "food_11.jpg",
        "flavor": "甜糯绵密", "price": "8—15 元/碗", "area": "太平南路",
        "shops": "芳婆糕团店；绿柳居", "best_time": "下午", "nearest_station": "常府街",
        "tags": "老字号,热甜汤,秋冬限定", "sort": 11,
        "description": "红豆熬到起沙，小元宵煮得软糯，勾一点薄芡让汤变得顺滑，撒上糖桂花。南京人冬天的下午，一碗下去从胃里暖到手指。",
        "tip": "芳婆常年排队，避开 15:00 前后高峰；喜欢稠一点可以让老板多勾芡，少加糖更显豆香。",
    },
    {
        "food_name": "糖芋苗", "category": "甜品糕团", "image": "food_12.jpg",
        "flavor": "甜糯带桂花香", "price": "8—15 元/碗", "area": "老门东",
        "shops": "蓝老大糖粥藕；绿柳居", "best_time": "下午", "nearest_station": "夫子庙",
        "tags": "桂花,小芋头,秋冬", "sort": 12,
        "description": "小芋头煮到软烂，加红糖和桂花熬成琥珀色的甜汤，入口即化。这是南京秋天的固定仪式，过了芋头季就只能等明年。",
        "tip": "红糖甜度高，两人分一碗再配一份梅花糕刚好；芋头要煮到勺子一压就散才够糯。",
    },
    {
        "food_name": "梅花糕", "category": "甜品糕团", "image": "food_13.jpg",
        "flavor": "外脆内软、豆沙甜", "price": "5—10 元/个", "area": "老门东",
        "shops": "左师傅梅花糕；老门东梅花糕", "best_time": "下午", "nearest_station": "夫子庙",
        "tags": "现烤,五瓣造型,出片", "sort": 13,
        "description": "铜模具五瓣梅花形，面糊里塞豆沙或鲜肉馅，撒上红绿丝、瓜子仁和小元宵，出炉时边缘焦脆、内里绵软，是南京最有辨识度的街头甜点。",
        "tip": "认准铜模现烤的摊子，铁模的口感差一截；刚出炉别急着咬，里面的豆沙非常烫。",
    },
    {
        "food_name": "桂花糖粥藕", "category": "甜品糕团", "image": "food_14.jpg",
        "flavor": "甜糯拉丝", "price": "8—15 元/碗", "area": "老门东",
        "shops": "蓝老大糖粥藕", "best_time": "下午", "nearest_station": "夫子庙",
        "tags": "糯米灌藕,桂花,秋冬", "sort": 14,
        "description": "糯米灌进藕孔里，和红糖、桂花一起慢炖到藕身软透，切开断面全是糯米，咬下去又糯又拉丝，糖水带着桂花香。",
        "tip": "点「藕段」比切片更完整，能看到灌米的效果；和一碗糖芋苗一起吃是本地组合。",
    },
    {
        "food_name": "清炖蟹粉狮子头", "category": "时令硬菜", "image": "food_15.jpg",
        "flavor": "鲜嫩清口", "price": "60—100 元/份", "area": "新街口 · 太平南路",
        "shops": "江苏酒家；马祥兴；绿柳居", "best_time": "午 / 晚", "nearest_station": "新街口",
        "tags": "淮扬菜,手工斩肉,宴客菜", "sort": 15,
        "description": "淮扬菜的门面菜。五花肉手工切成石榴粒，拌上蟹粉团成大丸子，小火炖两小时，入口即化，汤清味厚，一点不油。",
        "tip": "一份通常四只，两人点一份配青菜足够；想吃蟹味重一点可以选蟹粉加量的版本。",
    },
    {
        "food_name": "芦蒿炒香干", "category": "时令硬菜", "image": "food_16.jpg",
        "flavor": "清香脆嫩", "price": "30—50 元/份", "area": "城南土菜馆",
        "shops": "马祥兴；南京大牌档", "best_time": "春", "nearest_station": "新街口",
        "tags": "时令,春季限定,本地野菜", "sort": 16,
        "description": "南京人春天必吃的野菜之一。芦蒿掐头去叶只留嫩茎，和香干丝热油快炒，脆生生的清苦里带一点甜，过了清明就老得咬不动。",
        "tip": "三四月最当时，叶子多的说明偏老；点单时可以说「清炒」少放酱油，炒出来颜色更绿。",
    },
    {
        "food_name": "菊花脑蛋汤", "category": "时令硬菜", "image": "food_17.jpg",
        "flavor": "清苦回甘", "price": "25—40 元/份", "area": "城南土菜馆",
        "shops": "南京大牌档；马祥兴", "best_time": "春", "nearest_station": "新街口",
        "tags": "时令,清火,家常汤", "sort": 17,
        "description": "菊花脑是南京特有的野菜，叶子形似菊花，煮汤有一股独特的清苦香气。打个蛋花进去，夏天喝最解暑，也是南京人家的日常家常汤。",
        "tip": "春季到初夏最嫩，叶小的更香；怕苦可以让厨房少放盐、加一点豆腐同煮。",
    },
    {
        "food_name": "雨花茶", "category": "茶饮", "image": "food_18.jpg",
        "flavor": "清鲜回甘", "price": "100—300 元/50g", "area": "雨花台 · 中山陵茶场",
        "shops": "雨花茶专卖店；中山陵茶场", "best_time": "全天", "nearest_station": "雨花门",
        "tags": "南京特产,绿茶,伴手礼", "sort": 18,
        "description": "南京的本地名茶，条索紧直如松针，冲泡后汤色清亮、栗香明显，回甘快。中山陵一带的茶园品质最好，清明前的头采最贵。",
        "tip": "当伴手礼买明前或雨花春最合适；冲泡水温 85℃ 左右，太烫会把嫩芽烫熟发苦。",
    },
    {
        "food_name": "松鼠桂鱼", "category": "时令硬菜", "image": "food_19.jpg",
        "flavor": "酸甜酥香、外脆里嫩", "price": "88—168 元/份", "area": "新街口 · 太平南路",
        "shops": "江苏酒家；马祥兴；金陵饭店", "best_time": "午 / 晚", "nearest_station": "新街口",
        "tags": "金陵头牌,刀工菜,宴客必点", "sort": 19,
        "description": "京苏大菜的头牌。桂鱼去骨改花刀，裹粉炸到鱼身卷起、尾翘如松鼠，趁热浇上番茄糖醋汁，吱吱作响。外壳酥、鱼肉嫩，酸甜里带着鱼本身的鲜。",
        "tip": "一定点现炸的，浇汁到上桌不超过一分钟最好；四人以内点一份足够，配一道清口素菜解甜。",
    },
    {
        "food_name": "美人肝", "category": "鸭味经典", "image": "food_20.jpg",
        "flavor": "鲜嫩爽滑、卤汁紧裹", "price": "80—150 元/份", "area": "鼓楼 · 湖南路",
        "shops": "马祥兴", "best_time": "午 / 晚", "nearest_station": "鼓楼",
        "tags": "马祥兴四大名菜,鸭胰白,稀有", "sort": 20,
        "description": "名字里有肝，其实不是肝，而是鸭胰白——一只鸭子只有一小块，四五十块才炒得出一盘。鸭油爆炒后色白如玉、嫩得几乎不用嚼，是南京最传奇的一道鸭馔。",
        "tip": "这道菜要靠运气，很多店一天只做几份，去之前先打电话问有没有；务必现炒现吃，回锅就老了。",
    },
    {
        "food_name": "炖生敲", "category": "时令硬菜", "image": "food_21.jpg",
        "flavor": "酥烂醇厚、汤汁浓稠", "price": "70—120 元/份", "area": "新街口 · 太平南路",
        "shops": "江苏酒家；金陵饭店；马祥兴", "best_time": "午 / 晚", "nearest_station": "新街口",
        "tags": "京苏大菜,鳝鱼,三百年老菜", "sort": 21,
        "description": "《随园食单》里就有记载的老菜。活鳝去骨后用木棒敲松肉质，炸到起花再和五花肉、蒜瓣一起小火慢炖，端上桌时鳝段酥烂、汤汁浓得挂勺。",
        "tip": "要挑鳝段粗壮的，太细的炖完就散了；配一碗白米饭拌汤汁是本地吃法，凉了会腥要趁热。",
    },
    {
        "food_name": "状元豆", "category": "面点小吃", "image": "food_22.jpg",
        "flavor": "咸甜入味、越嚼越香", "price": "5—10 元/小袋", "area": "夫子庙",
        "shops": "夫子庙炒货摊；绿柳居", "best_time": "全天", "nearest_station": "夫子庙",
        "tags": "秦淮八绝,可带走,讨彩头", "sort": 22,
        "description": "其实就是五香黄豆，加红曲米、红枣、八角慢煮到紫檀色，粒粒油亮。传说清代秦大士靠母亲煮的这碗豆子苦读中了状元，从此成了夫子庙的吉祥小吃。",
        "tip": "「吃了状元豆，好中状元郎」，考试前买一袋讨彩头；真空小包装最方便带走，散装的要挑干爽不发黏的。",
    },
    {
        "food_name": "如意回卤干", "category": "面点小吃", "image": "food_23.jpg",
        "flavor": "汤鲜豆香、软绵吸汁", "price": "8—15 元/碗", "area": "夫子庙 · 老门东",
        "shops": "奇芳阁；蒋有记", "best_time": "早 / 午", "nearest_station": "夫子庙",
        "tags": "秦淮八绝,鸡汤打底,素菜荤做", "sort": 23,
        "description": "油豆腐果放进鸡汤里和黄豆芽同煮，煮到豆腐果吸饱汤汁、一咬就爆汁。豆芽形似玉如意，名字就从这儿来，是秦淮八绝里最朴素的一味。",
        "tip": "汤要滚烫上桌才好喝，先咬个小口放气再吸汤；配一块鸭油酥烧饼，就是一套完整的夫子庙早点。",
    },
    {
        "food_name": "五香蛋", "category": "面点小吃", "image": "food_24.jpg",
        "flavor": "卤香厚实、蛋黄绵密", "price": "2—5 元/个", "area": "老门东",
        "shops": "老门东卤味摊；芳婆糕团店", "best_time": "早 / 全天", "nearest_station": "夫子庙",
        "tags": "秦淮八绝,老卤,边走边吃", "sort": 24,
        "description": "南京街头的常驻小吃。鸡蛋煮熟敲裂，丢进八角、桂皮、陈皮、茶叶调的老卤里文火浸煮几个小时，蛋白染成深褐色，卤香一直透到蛋黄。",
        "tip": "挑壳裂得多的更入味，锅底那几颗最咸香；当早点配豆浆，或者当零嘴边走边吃都合适。",
    },
]


def main():
    with app.app_context():
        db.create_all()
        added, updated = 0, 0
        for item in FOODS:
            row = FoodSpecialty.query.filter_by(food_name=item["food_name"]).first()
            if row:
                for k, v in item.items():
                    setattr(row, k, v)
                updated += 1
            else:
                db.session.add(FoodSpecialty(**item))
                added += 1
        db.session.commit()
        total = FoodSpecialty.query.count()
        print(f"新增 {added} 条，更新 {updated} 条，当前共 {total} 条")


if __name__ == "__main__":
    main()
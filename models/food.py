# models/food.py
from . import db


class FoodSpecialty(db.Model):
    """城市特色美食：收录菜品、口味、价位、推荐店铺与就近站点。"""

    __tablename__ = "food_specialty"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    city_code = db.Column(db.String(20), nullable=False, default="nanjing", index=True, comment="所属城市编码")
    city = db.Column(db.String(50), default="南京", nullable=False)
    food_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(30), comment="分类：鸭味经典 / 面点小吃 / 甜品糕团 / 时令硬菜 / 茶饮")
    image = db.Column(db.String(200), comment="主配图文件名，存于 static/images")
    images = db.Column(db.String(500), comment="图集文件名，逗号分隔")
    flavor = db.Column(db.String(100), comment="口味关键词")
    price = db.Column(db.String(50), comment="参考价位")
    area = db.Column(db.String(120), comment="推荐觅食区域")
    shops = db.Column(db.String(300), comment="推荐店铺，分号分隔")
    best_time = db.Column(db.String(50), comment="建议时段：早/午/晚/全天")
    description = db.Column(db.Text, comment="菜品介绍")
    tip = db.Column(db.Text, comment="吃法建议 / 避坑提示")
    tags = db.Column(db.String(200), comment="标签，逗号分隔")
    nearest_station = db.Column(db.String(50), comment="最近地铁站，用于与出行板块联动")
    sort = db.Column(db.Integer, default=0, comment="同分类内排序")

    def to_dict(self):
        return {
            "id": self.id,
            "city": self.city,
            "food_name": self.food_name,
            "category": self.category,
            "image": self.image,
            "images": self.images,
            "flavor": self.flavor,
            "price": self.price,
            "area": self.area,
            "shops": self.shops,
            "best_time": self.best_time,
            "description": self.description,
            "tip": self.tip,
            "tags": self.tags,
            "nearest_station": self.nearest_station,
        }
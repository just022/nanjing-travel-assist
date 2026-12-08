# models/interaction.py
# 用户行为与互动数据结构：为推荐模块的"反馈闭环"和"社区讨论"预留扩展能力。
# 现阶段只建表、记录数据，页面暂不展示评论。
from . import db


class RecEvent(db.Model):
    """推荐行为埋点：记录一次推荐展示及其后续反馈，用于日后统计式个性化。"""

    __tablename__ = "rec_event"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    # 允许为空：未登录用户也能产生曝光，登录后统计按 user_id 分组
    # 用户注销时置空而非删除，保留历史埋点用于整体统计
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="SET NULL"),
                        nullable=True, comment="触发用户，未登录为空")
    module = db.Column(db.String(20), nullable=False, comment="所属模块：outfit 穿搭 / makeup 妆容")
    gender = db.Column(db.String(10), comment="性别")
    temp_bucket = db.Column(db.String(20), comment="温度档：summer/spring/autumn/winter")
    temperature = db.Column(db.Float, comment="实际温度，便于日后做更细的分析")
    weather_code = db.Column(db.Integer, comment="天气代码")
    weather_text = db.Column(db.String(20), comment="天气现象文本")
    scene = db.Column(db.String(30), comment="穿搭/妆容场景")
    style = db.Column(db.String(20), comment="风格偏好")
    skin_type = db.Column(db.String(20), comment="肤质")
    skin_color = db.Column(db.String(20), comment="肤色")
    action = db.Column(db.String(20), nullable=False,
                       comment="行为：view 展示 / adopt 采纳 / swap 换一套 / favorite 收藏")
    created_at = db.Column(db.DateTime, default=db.func.now(), server_default=db.func.now(),
                           comment="记录时间")

    __table_args__ = (
        db.Index("idx_rec_user_module", "user_id", "module", "temp_bucket"),
        db.Index("idx_rec_created", "created_at"),
        {"comment": "推荐行为埋点，用于偏好统计与冷启动分析"},
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "module": self.module,
            "gender": self.gender,
            "temp_bucket": self.temp_bucket,
            "temperature": self.temperature,
            "weather_code": self.weather_code,
            "weather_text": self.weather_text,
            "scene": self.scene,
            "style": self.style,
            "skin_type": self.skin_type,
            "skin_color": self.skin_color,
            "action": self.action,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


class Comment(db.Model):
    """多态评论表：target_type + target_id 指向任意可评论对象，避免按板块重复建表。"""

    __tablename__ = "comment"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"),
                        nullable=False, comment="评论用户")
    target_type = db.Column(db.String(20), nullable=False,
                            comment="评论对象类型：outfit / makeup / spot / route")
    target_id = db.Column(db.Integer, nullable=False, comment="评论对象主键")
    content = db.Column(db.Text, nullable=False, comment="评论正文")
    parent_id = db.Column(db.Integer, db.ForeignKey("comment.id", ondelete="CASCADE"), nullable=True,
                          comment="父评论 id，为空表示一级评论")
    status = db.Column(db.String(20), nullable=False, default="published", server_default="published",
                       comment="状态：pending 待审 / published 已发布 / hidden 已隐藏")
    like_count = db.Column(db.Integer, nullable=False, default=0, server_default="0", comment="点赞数")
    created_at = db.Column(db.DateTime, default=db.func.now(), server_default=db.func.now(),
                           comment="创建时间")

    replies = db.relationship("Comment", backref=db.backref("parent", remote_side=[id]), lazy=True)

    __table_args__ = (
        db.Index("idx_comment_target", "target_type", "target_id", "status"),
        db.Index("idx_comment_user", "user_id"),
        {"comment": "多态评论表，为社区讨论与知识库沉淀预留"},
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "content": self.content,
            "parent_id": self.parent_id,
            "status": self.status,
            "like_count": self.like_count,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }
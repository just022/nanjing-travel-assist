-- =============================================================
-- 推荐反馈与社区讨论：预留表结构
-- 数据库：nanjing_travel  字符集：utf8mb4
-- 说明：本期只建表、不做页面。表结构由 models/interaction.py 定义，
--       实际建表请运行 sql/create_interaction_tables.py（幂等）；
--       本文件为其等价 DDL，供论文数据库设计章节与 ER 图引用。
-- =============================================================

-- ---------- 推荐行为埋点：支撑日后统计式个性化与冷启动分析 ----------
CREATE TABLE IF NOT EXISTS `rec_event` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int DEFAULT NULL COMMENT '触发用户，未登录为空；注销时置空以保留埋点',
  `module` varchar(20) NOT NULL COMMENT '所属模块：outfit 穿搭 / makeup 妆容',
  `gender` varchar(10) DEFAULT NULL COMMENT '性别',
  `temp_bucket` varchar(20) DEFAULT NULL COMMENT '温度档：summer/spring/autumn/winter',
  `temperature` float DEFAULT NULL COMMENT '实际温度，便于日后做更细的分析',
  `weather_code` int DEFAULT NULL COMMENT '天气代码',
  `weather_text` varchar(20) DEFAULT NULL COMMENT '天气现象文本',
  `scene` varchar(30) DEFAULT NULL COMMENT '穿搭/妆容场景',
  `style` varchar(20) DEFAULT NULL COMMENT '风格偏好',
  `skin_type` varchar(20) DEFAULT NULL COMMENT '肤质',
  `skin_color` varchar(20) DEFAULT NULL COMMENT '肤色',
  `action` varchar(20) NOT NULL COMMENT '行为：view 展示 / adopt 采纳 / swap 换一套 / favorite 收藏',
  `created_at` datetime DEFAULT (now()) COMMENT '记录时间',
  PRIMARY KEY (`id`),
  KEY `idx_rec_user_module` (`user_id`,`module`,`temp_bucket`),
  KEY `idx_rec_created` (`created_at`),
  CONSTRAINT `rec_event_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='推荐行为埋点，用于偏好统计与冷启动分析';

-- ---------- 多态评论表：一张表覆盖全站可评论对象 ----------
-- target_type + target_id 指向 outfit / makeup / spot / route，新增板块无需再建表
CREATE TABLE IF NOT EXISTS `comment` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL COMMENT '评论用户',
  `target_type` varchar(20) NOT NULL COMMENT '评论对象类型：outfit / makeup / spot / route',
  `target_id` int NOT NULL COMMENT '评论对象主键',
  `content` text NOT NULL COMMENT '评论正文',
  `parent_id` int DEFAULT NULL COMMENT '父评论 id，为空表示一级评论',
  `status` varchar(20) NOT NULL DEFAULT 'published' COMMENT '状态：pending 待审 / published 已发布 / hidden 已隐藏',
  `like_count` int NOT NULL DEFAULT '0' COMMENT '点赞数',
  `created_at` datetime DEFAULT (now()) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_comment_target` (`target_type`,`target_id`,`status`),
  KEY `idx_comment_user` (`user_id`),
  KEY `parent_id` (`parent_id`),
  CONSTRAINT `comment_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `comment_ibfk_2` FOREIGN KEY (`parent_id`) REFERENCES `comment` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='多态评论表，为社区讨论与知识库沉淀预留';
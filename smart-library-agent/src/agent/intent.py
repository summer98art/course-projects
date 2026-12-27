# -*- coding: utf-8 -*-
"""意图识别与槽位抽取（离线规则版）。

原理：基于关键词规则匹配用户自然语言问题，映射到 SQL 模板库中的意图，
      并抽取数量、阈值、图书关键词等槽位参数。无需外部大模型或 API Key。
"""
import re

from .sql_templates import TEMPLATES

# 意图识别规则：(意图, 关键词列表, 优先级)
# 优先级大的先匹配，避免"借阅""馆藏"等交叉误判
RULES = [
    ("low_stock",         ["馆藏紧张", "可借册数少", "可借册数最少", "可借册数很少", "可借最少",
                           "可借副本", "可借副本最少", "副本很少", "副本最少", "副本少",
                           "借不到", "库存紧张", "库存少", "没有可借"], 10),
    ("book_search",       ["图书信息", "查书", "找书", "有没有这本书", "作者", "出版社"], 10),
    ("book_rating",       ["评分", "口碑", "评价最高", "好评", "评价"], 9),
    ("overdue",           ["逾期", "超期", "未还", "欠费", "罚款", "罚金"], 9),
    # 学院维度优先于"借得最多"，避免"哪个学院借得最多"误判为借阅之星
    ("dept_borrow",       ["哪个学院", "哪些学院", "学院借得最多", "学院借阅", "各学院借阅", "各学院"], 9),
    ("reader_top",        ["借阅最多的读者", "哪位读者", "哪个读者", "谁借得最多", "借阅之星", "借得最多", "借阅排行", "爱读书", "借书最多"], 8),
    ("reader_type",       ["读者类型", "本科生", "研究生", "教师", "读者构成"], 8),
    ("dept_borrow",       ["学院", "院系", "专业"], 7),
    ("category_collection", ["分类", "类别", "各类", "分类馆藏", "哪类书"], 6),
    ("top_books",         ["热门", "借阅最多", "借阅量", "最受欢迎", "排行", "排名", "top", "畅销书"], 6),
    ("borrow_trend",      ["趋势", "每月", "每个月", "逐月", "月度", "月份", "走势", "按月",
                           "借书量怎么变", "借阅量变化", "借阅量怎么变"], 6),
    ("collection_total",  ["馆藏", "多少本书", "图书总数", "总册数", "藏书", "多少种书"], 1),
    # 通用动词放最低优先级兜底
    ("book_search",       ["查", "找", "搜", "搜索"], 2),
]

CN_NUM = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10, "百": 100}

# 常见书名/作者关键词，用于搜索槽位兜底
KNOWN_BOOKS = ["红楼梦", "百年孤独", "围城", "平凡的世界", "三体", "Python", "算法导论",
               "机器学习", "深度学习", "数据结构", "高等数学", "线性代数", "大学物理",
               "概率论", "经济学原理", "管理学", "会计学", "新概念英语", "标准日本语", "史记"]


def extract_limit(text, default=5):
    """抽取"前N个/TopN"中的 N。"""
    m = re.search(r"(?:前|top|前\s*)(\d+|[一二两三四五六七八九十]+)", text, re.I)
    if m:
        v = m.group(1)
        return int(v) if v.isdigit() else CN_NUM.get(v, default)
    return default


def extract_threshold(text, default=2):
    """抽取馆藏紧张阈值，如"可借低于3"。"""
    m = re.search(r"(?:低于|小于|不足|少于|不超过)\s*(\d+)", text)
    return int(m.group(1)) if m else default


def extract_keyword(text):
    """抽取图书关键词。"""
    m = re.search(r"(?:搜索|查找|查一下|查|找|搜|有没有|关于)\s*([\u4e00-\u9fa5A-Za-z0-9]{2,12})", text)
    if m:
        kw = m.group(1)
        for prefix in ("一下", "索", "找"):
            if kw.startswith(prefix) and len(kw) > len(prefix) + 1:
                kw = kw[len(prefix):]
        for suffix in ("的信息", "图书", "这本书", "情况", "详情", "吗", "呢"):
            kw = kw.replace(suffix, "")
        if kw:
            return kw
    for kw in KNOWN_BOOKS:
        if kw.lower() in text.lower():
            return kw
    return ""


def recognize(question):
    """返回 (intent, slots)；无法识别时 intent=None。"""
    q = question.strip()
    scored = []
    for intent, keywords, priority in RULES:
        hit = sum(1 for k in keywords if k in q)
        if hit:
            scored.append((priority * 10 + hit, intent))
    if not scored:
        return None, {}
    scored.sort(reverse=True)
    intent = scored[0][1]

    slots = {}
    if intent in ("top_books", "reader_top", "book_rating", "overdue"):
        slots["limit"] = extract_limit(q, 8 if intent == "overdue" else 5)
    if intent == "low_stock":
        slots["threshold"] = extract_threshold(q, 2)
    if intent == "book_search":
        slots["keyword"] = extract_keyword(q)
    return intent, slots


def intent_description(intent):
    return TEMPLATES[intent]["name"] if intent in TEMPLATES else "未知意图"

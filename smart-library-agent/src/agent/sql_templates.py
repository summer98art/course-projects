# -*- coding: utf-8 -*-
"""SQL 模板库：每个模板对应一个业务意图，并标注所调用的数据表。

设计思想：
    智能体不直接拼接任意 SQL（安全、可控），而是先把用户问题识别为某个"意图"，
    再从本模板库取出参数化 SQL 执行。这正是"知识（表结构 + 业务规则）驱动"的体现。
"""
from datetime import date

# 意图 -> 元信息（名称、涉及的表、SQL 模板、结果说明）
TEMPLATES = {
    "collection_total": {
        "name": "馆藏资源统计",
        "tables": ["books"],
        "sql": "SELECT COUNT(*) AS 图书种类, SUM(total_copies) AS 馆藏总册数, "
               "SUM(available) AS 当前可借册数 FROM books",
        "params": lambda slots: (),
    },
    "borrow_trend": {
        "name": "月度借阅趋势",
        "tables": ["borrows"],
        "sql": "SELECT substr(borrow_date,1,7) AS 月份, COUNT(*) AS 借阅次数 "
               "FROM borrows GROUP BY substr(borrow_date,1,7) ORDER BY 月份",
        "params": lambda slots: (),
    },
    "top_books": {
        "name": "热门图书排行",
        "tables": ["books", "borrows", "categories"],
        "sql": "SELECT b.title AS 书名, c.category_name AS 分类, "
               "COUNT(bk.borrow_id) AS 借阅次数 FROM borrows bk "
               "JOIN books b ON bk.book_id=b.book_id "
               "JOIN categories c ON b.category_id=c.category_id "
               "GROUP BY b.book_id ORDER BY 借阅次数 DESC LIMIT ?",
        "params": lambda slots: (slots.get("limit", 5),),
    },
    "category_collection": {
        "name": "分类馆藏分析",
        "tables": ["categories", "books"],
        "sql": "SELECT c.category_name AS 分类, COUNT(b.book_id) AS 图书种类, "
               "SUM(b.total_copies) AS 总册数, SUM(b.available) AS 可借册数 "
               "FROM books b JOIN categories c ON b.category_id=c.category_id "
               "GROUP BY c.category_id ORDER BY 总册数 DESC",
        "params": lambda slots: (),
    },
    "reader_top": {
        "name": "借阅之星排行",
        "tables": ["readers", "borrows"],
        "sql": "SELECT r.name AS 读者, r.dept AS 学院, r.reader_type AS 类型, "
               "COUNT(b.borrow_id) AS 借阅次数 FROM borrows b "
               "JOIN readers r ON b.reader_id=r.reader_id "
               "GROUP BY r.reader_id ORDER BY 借阅次数 DESC LIMIT ?",
        "params": lambda slots: (slots.get("limit", 5),),
    },
    "dept_borrow": {
        "name": "学院借阅分布",
        "tables": ["readers", "borrows"],
        "sql": "SELECT r.dept AS 学院, COUNT(*) AS 借阅次数, "
               "COUNT(DISTINCT b.reader_id) AS 读者数 FROM borrows b "
               "JOIN readers r ON b.reader_id=r.reader_id "
               "GROUP BY r.dept ORDER BY 借阅次数 DESC",
        "params": lambda slots: (),
    },
    "overdue": {
        "name": "逾期未还查询",
        "tables": ["borrows", "books", "readers", "fines"],
        "sql": "SELECT r.name AS 读者, b.title AS 书名, bk.due_date AS 应还日期, "
               "COALESCE(f.amount,0) AS 罚金 FROM borrows bk "
               "JOIN books b ON bk.book_id=b.book_id "
               "JOIN readers r ON bk.reader_id=r.reader_id "
               "LEFT JOIN fines f ON bk.borrow_id=f.borrow_id "
               "WHERE bk.status='逾期' ORDER BY f.amount DESC LIMIT ?",
        "params": lambda slots: (slots.get("limit", 8),),
    },
    "book_search": {
        "name": "图书信息查询",
        "tables": ["books", "categories"],
        "sql": "SELECT b.book_id AS 编号, b.title AS 书名, b.author AS 作者, "
               "c.category_name AS 分类, b.publisher AS 出版社, "
               "b.available AS 可借册数 FROM books b "
               "JOIN categories c ON b.category_id=c.category_id "
               "WHERE b.title LIKE ? OR b.author LIKE ?",
        "params": lambda slots: ("%" + slots.get("keyword", "") + "%",
                                 "%" + slots.get("keyword", "") + "%"),
    },
    "low_stock": {
        "name": "馆藏紧张预警",
        "tables": ["books", "categories"],
        "sql": "SELECT b.title AS 书名, c.category_name AS 分类, "
               "b.available AS 可借册数, b.total_copies AS 馆藏册数 FROM books b "
               "JOIN categories c ON b.category_id=c.category_id "
               "WHERE b.available <= ? ORDER BY b.available ASC",
        "params": lambda slots: (slots.get("threshold", 2),),
    },
    "book_rating": {
        "name": "图书口碑评分",
        "tables": ["reviews", "books"],
        "sql": "SELECT b.title AS 书名, ROUND(AVG(v.rating),2) AS 平均评分, "
               "COUNT(*) AS 评价数 FROM reviews v JOIN books b ON v.book_id=b.book_id "
               "GROUP BY b.book_id HAVING COUNT(*)>=? ORDER BY 平均评分 DESC LIMIT ?",
        "params": lambda slots: (3, slots.get("limit", 5)),
    },
    "reader_type": {
        "name": "读者类型分布",
        "tables": ["readers"],
        "sql": "SELECT reader_type AS 读者类型, COUNT(*) AS 人数 FROM readers "
               "GROUP BY reader_type ORDER BY 人数 DESC",
        "params": lambda slots: (),
    },
}

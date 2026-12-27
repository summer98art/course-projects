# -*- coding: utf-8 -*-
"""生成模拟图书馆数据并写入 SQLite 数据库。

运行：python src/database/seed.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

from db import connect, init_db, DB_PATH

random.seed(42)

CATEGORIES = [
    (1, "文学", "中外文学、小说散文"),
    (2, "计算机", "编程、算法、人工智能"),
    (3, "理工", "数学、物理、工程技术"),
    (4, "经管", "经济、管理、财会"),
    (5, "外语", "英语、日语等语言学习"),
    (6, "历史哲学", "历史、哲学、社会科学"),
]

# (book_id, title, author, category_id, publisher, publish_year, price, total_copies)
BOOKS = [
    (1001, "红楼梦", "曹雪芹", 1, "人民文学出版社", 1996, 59.0, 8),
    (1002, "百年孤独", "马尔克斯", 1, "南海出版公司", 2011, 39.8, 6),
    (1003, "围城", "钱钟书", 1, "人民文学出版社", 1991, 29.0, 10),
    (1004, "平凡的世界", "路遥", 1, "北京十月文艺出版社", 2012, 68.0, 5),
    (1005, "三体", "刘慈欣", 1, "重庆出版社", 2008, 23.0, 12),
    (2001, "Python编程：从入门到实践", "Eric Matthes", 2, "人民邮电出版社", 2020, 89.0, 15),
    (2002, "算法导论", "Thomas Cormen", 2, "机械工业出版社", 2013, 128.0, 6),
    (2003, "机器学习", "周志华", 2, "清华大学出版社", 2016, 88.0, 9),
    (2004, "深度学习", "Ian Goodfellow", 2, "人民邮电出版社", 2017, 108.0, 5),
    (2005, "数据结构与算法分析", "Weiss", 2, "机械工业出版社", 2019, 76.0, 7),
    (3001, "高等数学", "同济大学", 3, "高等教育出版社", 2019, 45.0, 20),
    (3002, "线性代数", "同济大学", 3, "高等教育出版社", 2018, 28.0, 18),
    (3003, "大学物理", "张三慧", 3, "清华大学出版社", 2015, 52.0, 10),
    (3004, "概率论与数理统计", "盛骤", 3, "高等教育出版社", 2017, 38.0, 12),
    (4001, "经济学原理", "曼昆", 4, "北京大学出版社", 2015, 98.0, 8),
    (4002, "管理学", "周三多", 4, "复旦大学出版社", 2018, 49.0, 11),
    (4003, "会计学基础", "刘峰", 4, "中国人民大学出版社", 2016, 42.0, 7),
    (5001, "新概念英语", "亚历山大", 5, "外语教学与研究出版社", 2018, 35.0, 16),
    (5002, "标准日本语", "人民教育出版社", 5, "人民教育出版社", 2017, 48.0, 9),
    (6001, "史记", "司马迁", 6, "中华书局", 2013, 72.0, 6),
    (6002, "中国哲学史", "冯友兰", 6, "华东师范大学出版社", 2011, 56.0, 5),
]

DEPTS = ["计算机学院", "经济管理学院", "文学院", "理学院", "外国语学院", "机械学院", "土木学院"]
READER_TYPES = ["本科生"] * 6 + ["研究生"] * 3 + ["教师"]

COMMENTS = ["内容详实，很有收获", "推荐阅读，值得借阅", "讲解清晰，适合入门",
            "一般，内容偏旧", "经典名著，百读不厌", "适合期末复习参考"]


def main():
    # 重建数据库，避免重复运行时旧数据残留
    if Path(DB_PATH).exists():
        Path(DB_PATH).unlink()
    init_db()
    conn = connect()
    cur = conn.cursor()

    # 分类
    cur.executemany("INSERT OR REPLACE INTO categories VALUES (?,?,?)", CATEGORIES)

    # 图书（available 先等于 total_copies，生成借阅后再扣减）
    book_rows = [(b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[7]) for b in BOOKS]
    cur.executemany("INSERT OR REPLACE INTO books VALUES (?,?,?,?,?,?,?,?,?)", book_rows)

    # 读者 250 名
    surnames = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾"
    given = "伟芳娜敏静秀英丽强磊军洋勇艳杰娟涛明超霞平刚桂兰宇轩浩然子涵欣怡"
    readers = []
    for i in range(1, 251):
        name = random.choice(surnames) + random.choice(given)
        readers.append((
            i, name, random.choice(["男", "女"]), random.choice(DEPTS),
            random.choice(READER_TYPES),
            f"138{random.randint(10000000, 99999999)}",
            str(date(2021, 1, 1) + timedelta(days=random.randint(0, 1500))),
        ))
    cur.executemany("INSERT OR REPLACE INTO readers VALUES (?,?,?,?,?,?,?)", readers)

    # 借阅记录：覆盖近两年，状态分 在借/已还/逾期
    borrow_id = 1
    borrows = []
    book_ids = [b[0] for b in BOOKS]
    start = date(2024, 1, 1)
    for day in range(0, 700, 1):
        d = start + timedelta(days=day)
        for _ in range(random.randint(0, 3)):
            rid = random.randint(1, 250)
            bid = random.choice(book_ids)
            borrow_date = d
            due_date = borrow_date + timedelta(days=30)
            # 大部分已还；少部分在借（未到期）；少部分逾期（未还且已过期）
            # 控制在借比例，使可借副本数保持在合理水平
            r = random.random()
            if r < 0.88:
                return_date = str(borrow_date + timedelta(days=random.randint(1, 45)))
                status = "已还"
            elif r < 0.95:
                return_date = None
                status = "在借"
            else:
                return_date = None
                status = "逾期"
            borrows.append((borrow_id, rid, bid, str(borrow_date), str(due_date), return_date, status))
            borrow_id += 1
    cur.executemany("INSERT OR REPLACE INTO borrows VALUES (?,?,?,?,?,?,?)", borrows)

    # 根据在借/逾期记录扣减可借副本数
    on_loan = {}
    for b in borrows:
        if b[6] in ("在借", "逾期"):
            on_loan[b[2]] = on_loan.get(b[2], 0) + 1
    for bid, total in [(b[0], b[7]) for b in BOOKS]:
        # 至少保留 1 册可借，避免出现大面积"可借 0"的不合理情况
        loaned = min(on_loan.get(bid, 0), total - 1)
        cur.execute("UPDATE books SET available=? WHERE book_id=?", (total - loaned, bid))

    # 罚金：针对逾期借阅记录
    fines = []
    fid = 1
    for b in borrows:
        if b[6] == "逾期":
            # 罚金按逾期天数计，单日 0.5 元，上限 30 元（相当于封顶 60 天）
            overdue_days = (date(2026, 12, 13) - date.fromisoformat(b[4])).days
            amount = round(min(max(1, overdue_days) * 0.5, 30.0), 2)
            fines.append((fid, b[0], b[1], amount, random.choice([0, 0, 1]), str(b[3])))
            fid += 1
    cur.executemany("INSERT OR REPLACE INTO fines VALUES (?,?,?,?,?,?)", fines)

    # 图书评价
    reviews = []
    rid_rev = 1
    for _ in range(600):
        reviews.append((
            rid_rev, random.choice(book_ids), random.randint(1, 250),
            random.randint(1, 5), random.choice(COMMENTS),
            str(date(2024, 1, 1) + timedelta(days=random.randint(0, 699))),
        ))
        rid_rev += 1
    cur.executemany("INSERT OR REPLACE INTO reviews VALUES (?,?,?,?,?,?)", reviews)

    conn.commit()
    conn.close()
    print("数据库生成完成：src/data/library.db")
    print(f"借阅记录: {borrow_id-1}, 罚金记录: {fid-1}, 评价数: {rid_rev-1}")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""数据库连接与查询封装模块。

作者：数据库课程设计
说明：所有智能体的数据访问都通过本模块完成，是"代码调用数据库表"的统一入口。
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "library.db"


def connect():
    """建立数据库连接，返回 Row 工厂的 connection。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """根据 schema.sql 初始化数据库（建表 + 索引）。"""
    conn = connect()
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema)
    conn.commit()
    conn.close()


def query(sql, params=()):
    """执行 SELECT 查询，返回字典列表。"""
    conn = connect()
    cur = conn.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def execute(sql, params=()):
    """执行 INSERT/UPDATE/DELETE，返回影响行数。"""
    conn = connect()
    cur = conn.execute(sql, params)
    conn.commit()
    n = cur.rowcount
    conn.close()
    return n


def table_stats():
    """返回各数据表的行数统计，供项目介绍页展示。"""
    tables = ["categories", "books", "readers", "borrows", "fines", "reviews"]
    return {t: query(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in tables}

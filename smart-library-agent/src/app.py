# -*- coding: utf-8 -*-
"""图书馆智能助手 —— Flask 后端服务。

提供 RESTful API 供前端调用：
    GET  /                     首页（前端页面）
    GET  /api/health           健康检查
    GET  /api/capabilities     能力清单（11 类意图）
    POST /api/ask              智能问答（核心接口）
    GET  /api/tables           数据库表结构信息
    GET  /api/stats            数据库各表行数统计

启动：
    python app.py              默认 http://127.0.0.1:5000
"""
import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

# 保证能导入 agent / database 包
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from agent.agent import agent
from agent.intent import intent_description
from database import db

app = Flask(__name__, static_folder="static", static_url_path="/static")


@app.after_request
def add_cors(resp):
    """允许跨域，便于前后端分离部署。"""
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


@app.route("/")
def index():
    """返回前端单页应用。"""
    return send_from_directory(str(BASE / "static"), "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "图书馆智能助手", "version": "1.0"})


@app.route("/api/capabilities")
def capabilities():
    caps = [
        {"intent": "collection_total", "name": "馆藏资源统计", "example": "馆藏有多少本书？"},
        {"intent": "borrow_trend", "name": "月度借阅趋势", "example": "月度借阅趋势"},
        {"intent": "top_books", "name": "热门图书排行", "example": "借阅量前5的图书"},
        {"intent": "category_collection", "name": "分类馆藏分析", "example": "各分类馆藏情况"},
        {"intent": "reader_top", "name": "借阅之星排行", "example": "借阅最多的读者是谁？"},
        {"intent": "dept_borrow", "name": "学院借阅分布", "example": "各学院借阅分布"},
        {"intent": "overdue", "name": "逾期未还查询", "example": "哪些图书逾期未还？"},
        {"intent": "book_search", "name": "图书信息查询", "example": "查三体这本书"},
        {"intent": "low_stock", "name": "馆藏紧张预警", "example": "哪些书可借副本少？"},
        {"intent": "book_rating", "name": "图书口碑评分", "example": "评分最高的书"},
        {"intent": "reader_type", "name": "读者类型分布", "example": "读者类型分布"},
    ]
    return jsonify({"total": len(caps), "capabilities": caps})


@app.route("/api/ask", methods=["POST", "OPTIONS"])
def ask():
    """核心问答接口。请求体 {"question": "..."}。"""
    if request.method == "OPTIONS":
        return jsonify({})
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    if not question:
        return jsonify({"ok": False, "error": "问题不能为空"}), 400

    result = agent.answer(question)
    return jsonify({
        "ok": result["ok"],
        "question": result["question"],
        "intent": result["intent"],
        "intent_name": result["intent_name"],
        "slots": result["slots"],
        "sql": result["sql"],
        "tables": result["tables"],
        "rows": result["rows"],
        "answer": result["answer"],
        "row_count": len(result["rows"]),
    })


@app.route("/api/tables")
def tables():
    schema = [
        {"table": "categories", "comment": "图书分类", "columns": "category_id, category_name"},
        {"table": "books", "comment": "图书信息", "columns": "book_id, title, author, publisher, category_id, total_copies, available"},
        {"table": "readers", "comment": "读者信息", "columns": "reader_id, name, reader_type, college, phone"},
        {"table": "borrows", "comment": "借阅记录", "columns": "borrow_id, book_id, reader_id, borrow_date, due_date, return_date, status"},
        {"table": "fines", "comment": "罚金记录", "columns": "fine_id, borrow_id, reader_id, amount, paid"},
        {"table": "reviews", "comment": "图书评价", "columns": "review_id, book_id, reader_id, rating, comment"},
    ]
    return jsonify({"total": len(schema), "tables": schema})


@app.route("/api/stats")
def stats():
    return jsonify(db.table_stats())


if __name__ == "__main__":
    print("=" * 60)
    print("  图书馆智能助手 Web 服务已启动")
    print("  请访问: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=False)

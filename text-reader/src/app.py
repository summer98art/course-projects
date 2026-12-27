# -*- coding: utf-8 -*-
"""文本阅读器 —— Flask 后端服务。

RESTful API：
    GET    /                                  前端首页
    GET    /api/health                        健康检查
    GET    /api/stats                         统计信息
    GET    /api/books                         书架列表
    POST   /api/upload                        上传 TXT / Markdown / PDF
    POST   /api/samples                       导入示例文档
    GET    /api/books/<id>                    读取文档内容、大纲、书签、笔记
    DELETE /api/books/<id>                    删除文档
    POST   /api/books/<id>/progress           保存阅读进度
    POST   /api/books/<id>/settings           保存阅读设置
    GET    /api/books/<id>/bookmarks          书签列表
    POST   /api/books/<id>/bookmarks          新建书签
    DELETE /api/books/<id>/bookmarks/<bid>    删除书签
    GET    /api/books/<id>/notes              笔记列表
    POST   /api/books/<id>/notes              新建笔记
    PUT    /api/books/<id>/notes/<nid>        修改笔记
    DELETE /api/books/<id>/notes/<nid>        删除笔记
    GET    /api/search?book_id=&q=            全文搜索

启动：
    python app.py              默认 http://127.0.0.1:5000
"""
import re
import sys
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from reader import parser, storage
from reader.parser import MAX_FILE_SIZE, detect_format, parse_document

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE
BOOKS_DIR = BASE / "data" / "books"
SAMPLES_DIR = BASE / "samples"


@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


@app.route("/")
def index():
    return send_from_directory(str(BASE / "static"), "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "文本阅读器", "version": "1.0"})


@app.route("/api/stats")
def api_stats():
    return jsonify(storage.stats())


@app.route("/api/books", methods=["GET"])
def list_books():
    return jsonify({"total": len(storage.list_books()), "books": storage.list_books()})


def _import_file(path, display_name=None):
    """解析并导入一个文件到书架，返回书籍记录。"""
    display_name = display_name or path.name
    fmt = detect_format(display_name)
    if not fmt:
        raise ValueError("不支持的格式：%s（仅支持 TXT / Markdown / PDF）" % display_name)
    parsed = parse_document(path, display_name)
    title = Path(display_name).stem
    target = BOOKS_DIR / ("book_%s%s" % (uuid.uuid4().hex[:10], Path(display_name).suffix.lower()))
    target.write_bytes(path.read_bytes())
    book_id = storage.add_book(
        title=title,
        filename=display_name,
        fmt=fmt,
        file_path=target,
        size=target.stat().st_size,
        page_count=parsed["page_count"],
        word_count=parsed["word_count"],
    )
    return storage.get_book(book_id)


@app.route("/api/upload", methods=["POST", "OPTIONS"])
def upload():
    if request.method == "OPTIONS":
        return jsonify({})
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "未选择文件"}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"ok": False, "error": "文件名为空"}), 400
    fmt = detect_format(f.filename)
    if not fmt:
        return jsonify({"ok": False, "error": "仅支持 .txt / .md / .markdown / .pdf"}), 400
    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    tmp = BOOKS_DIR / ("_tmp_%d%s" % (len(list(BOOKS_DIR.glob("_tmp_*"))) + 1, Path(f.filename).suffix))
    f.save(str(tmp))
    try:
        book = _import_file(tmp, f.filename)
    except Exception as e:
        tmp.unlink(missing_ok=True)
        return jsonify({"ok": False, "error": str(e)}), 400
    finally:
        tmp.unlink(missing_ok=True)
    return jsonify({"ok": True, "book": book})


@app.route("/api/samples", methods=["POST"])
def import_samples():
    """导入示例文档（已存在的同名文件不会重复导入）。"""
    if not SAMPLES_DIR.exists():
        return jsonify({"ok": True, "imported": 0, "books": storage.list_books()})
    existing = {b["filename"] for b in storage.list_books()}
    imported = []
    for p in sorted(SAMPLES_DIR.iterdir()):
        if not p.is_file() or detect_format(p.name) is None or p.name in existing:
            continue
        try:
            imported.append(_import_file(p))
        except Exception as e:
            print("[sample skip]", p.name, e)
    return jsonify({"ok": True, "imported": len(imported), "books": storage.list_books()})


@app.route("/api/books/<int:book_id>", methods=["GET", "DELETE"])
def book_detail(book_id):
    book = storage.get_book(book_id)
    if not book:
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    if request.method == "DELETE":
        Path(book["file_path"]).unlink(missing_ok=True)
        storage.delete_book(book_id)
        return jsonify({"ok": True})
    parsed = parse_document(book["file_path"], book["filename"])
    return jsonify({
        "ok": True,
        "book": book,
        "format": parsed["format"],
        "content_html": parsed["content_html"],
        "pages": parsed["pages"],
        "outline": parsed["outline"],
        "page_count": parsed["page_count"],
        "word_count": parsed["word_count"],
        "bookmarks": storage.list_bookmarks(book_id),
        "notes": storage.list_notes(book_id),
    })


@app.route("/api/books/<int:book_id>/progress", methods=["POST"])
def save_progress(book_id):
    if not storage.get_book(book_id):
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    d = request.get_json(silent=True) or {}
    storage.update_progress(
        book_id,
        max(0.0, min(100.0, float(d.get("progress", 0)))),
        int(d.get("last_position", 0)),
        int(d.get("last_page", 1)),
    )
    return jsonify({"ok": True})


@app.route("/api/books/<int:book_id>/settings", methods=["POST"])
def save_settings(book_id):
    if not storage.get_book(book_id):
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    settings = request.get_json(silent=True) or {}
    storage.update_settings(book_id, settings)
    return jsonify({"ok": True})


@app.route("/api/books/<int:book_id>/bookmarks", methods=["GET", "POST"])
def bookmarks(book_id):
    if not storage.get_book(book_id):
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    if request.method == "GET":
        return jsonify({"bookmarks": storage.list_bookmarks(book_id)})
    d = request.get_json(silent=True) or {}
    bid = storage.add_bookmark(
        book_id,
        d.get("label") or "书签",
        int(d.get("position", 0)),
        int(d.get("page", 1)),
    )
    return jsonify({"ok": True, "id": bid, "bookmarks": storage.list_bookmarks(book_id)})


@app.route("/api/books/<int:book_id>/bookmarks/<int:bm_id>", methods=["DELETE"])
def delete_bookmark(book_id, bm_id):
    ok = storage.delete_bookmark(book_id, bm_id)
    return jsonify({"ok": ok, "bookmarks": storage.list_bookmarks(book_id)})


@app.route("/api/books/<int:book_id>/notes", methods=["GET", "POST"])
def notes(book_id):
    if not storage.get_book(book_id):
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    if request.method == "GET":
        return jsonify({"notes": storage.list_notes(book_id)})
    d = request.get_json(silent=True) or {}
    content = str(d.get("content", "")).strip()
    if not content:
        return jsonify({"ok": False, "error": "笔记内容不能为空"}), 400
    nid = storage.add_note(book_id, content, int(d.get("position", 0)), int(d.get("page", 1)))
    return jsonify({"ok": True, "id": nid, "notes": storage.list_notes(book_id)})


@app.route("/api/books/<int:book_id>/notes/<int:note_id>", methods=["PUT", "DELETE"])
def note_detail(book_id, note_id):
    if request.method == "DELETE":
        ok = storage.delete_note(book_id, note_id)
        return jsonify({"ok": ok, "notes": storage.list_notes(book_id)})
    d = request.get_json(silent=True) or {}
    content = str(d.get("content", "")).strip()
    if not content:
        return jsonify({"ok": False, "error": "笔记内容不能为空"}), 400
    ok = storage.update_note(book_id, note_id, content)
    return jsonify({"ok": ok, "notes": storage.list_notes(book_id)})


@app.route("/api/search")
def search():
    """全文搜索：返回匹配位置与上下文片段（最多 100 条）。"""
    book_id = request.args.get("book_id", type=int)
    q = (request.args.get("q") or "").strip()
    if not book_id or not q:
        return jsonify({"ok": True, "total": 0, "matches": []})
    book = storage.get_book(book_id)
    if not book:
        return jsonify({"ok": False, "error": "文档不存在"}), 404
    parsed = parse_document(book["file_path"], book["filename"])
    matches = []
    if parsed["format"] == "pdf":
        for pno, text in enumerate(parsed["pages"], start=1):
            start = 0
            while len(matches) < 100:
                idx = text.lower().find(q.lower(), start)
                if idx < 0:
                    break
                snippet = text[max(0, idx - 28):idx + len(q) + 42].replace("\n", " ")
                matches.append({"page": pno, "position": idx, "snippet": snippet})
                start = idx + max(1, len(q))
    else:
        text = parsed["text"]
        start = 0
        while len(matches) < 100:
            idx = text.lower().find(q.lower(), start)
            if idx < 0:
                break
            snippet = text[max(0, idx - 28):idx + len(q) + 42].replace("\n", " ")
            matches.append({"page": 1, "position": idx, "snippet": snippet})
            start = idx + max(1, len(q))
    return jsonify({"ok": True, "total": len(matches), "matches": matches})


if __name__ == "__main__":
    storage.init_db()
    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    # 首次启动自动导入示例文档，打开即可体验
    if not storage.list_books() and SAMPLES_DIR.exists():
        for p in sorted(SAMPLES_DIR.iterdir()):
            if p.is_file() and detect_format(p.name):
                try:
                    _import_file(p)
                except Exception as e:
                    print("[sample skip]", p.name, e)
    print("=" * 60)
    print("  文本阅读器 Web 服务已启动")
    print("  请访问: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=False)

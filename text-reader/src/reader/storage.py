# -*- coding: utf-8 -*-
"""本地持久化：SQLite 管理书架、阅读进度、书签与笔记。"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "reader.db"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """建表与索引（幂等）。"""
    with _connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS books (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                title           TEXT NOT NULL,
                filename        TEXT NOT NULL,
                format          TEXT NOT NULL,
                file_path       TEXT NOT NULL,
                size            INTEGER NOT NULL DEFAULT 0,
                page_count      INTEGER NOT NULL DEFAULT 1,
                word_count      INTEGER NOT NULL DEFAULT 0,
                added_at        TEXT NOT NULL,
                progress        REAL NOT NULL DEFAULT 0,
                last_position   INTEGER NOT NULL DEFAULT 0,
                last_page       INTEGER NOT NULL DEFAULT 1,
                reading_settings TEXT NOT NULL DEFAULT '{}'
            );
            CREATE TABLE IF NOT EXISTS bookmarks (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                label      TEXT NOT NULL,
                position   INTEGER NOT NULL DEFAULT 0,
                page       INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS notes (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                position   INTEGER NOT NULL DEFAULT 0,
                page       INTEGER NOT NULL DEFAULT 1,
                content    TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_bookmarks_book ON bookmarks(book_id);
            CREATE INDEX IF NOT EXISTS idx_notes_book ON notes(book_id);
        """)


def _row(r):
    return dict(r) if r is not None else None


def add_book(title, filename, fmt, file_path, size, page_count, word_count):
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO books
               (title, filename, format, file_path, size, page_count, word_count, added_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (title, filename, fmt, str(file_path), size, page_count, word_count, now()),
        )
        return cur.lastrowid


def list_books():
    with _connect() as conn:
        rows = conn.execute(
            """SELECT b.*,
                      (SELECT COUNT(*) FROM bookmarks m WHERE m.book_id = b.id) AS bookmark_count,
                      (SELECT COUNT(*) FROM notes n WHERE n.book_id = b.id) AS note_count
               FROM books b ORDER BY b.id DESC"""
        ).fetchall()
    result = []
    for r in rows:
        d = _row(r)
        d["reading_settings"] = json.loads(d.get("reading_settings") or "{}")
        result.append(d)
    return result


def get_book(book_id):
    with _connect() as conn:
        r = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if r is None:
        return None
    d = _row(r)
    d["reading_settings"] = json.loads(d.get("reading_settings") or "{}")
    return d


def delete_book(book_id):
    with _connect() as conn:
        cur = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        return cur.rowcount > 0


def update_progress(book_id, progress, last_position=0, last_page=1):
    with _connect() as conn:
        conn.execute(
            "UPDATE books SET progress = ?, last_position = ?, last_page = ? WHERE id = ?",
            (float(progress), int(last_position), int(last_page), book_id),
        )


def update_settings(book_id, settings):
    with _connect() as conn:
        conn.execute(
            "UPDATE books SET reading_settings = ? WHERE id = ?",
            (json.dumps(settings, ensure_ascii=False), book_id),
        )


def add_bookmark(book_id, label, position=0, page=1):
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO bookmarks (book_id, label, position, page, created_at) VALUES (?, ?, ?, ?, ?)",
            (book_id, label.strip() or "书签", int(position), int(page), now()),
        )
        return cur.lastrowid


def list_bookmarks(book_id):
    with _connect() as conn:
        return [_row(r) for r in conn.execute(
            "SELECT * FROM bookmarks WHERE book_id = ? ORDER BY position, id", (book_id,)
        ).fetchall()]


def delete_bookmark(book_id, bookmark_id):
    with _connect() as conn:
        cur = conn.execute(
            "DELETE FROM bookmarks WHERE id = ? AND book_id = ?", (bookmark_id, book_id)
        )
        return cur.rowcount > 0


def add_note(book_id, content, position=0, page=1):
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO notes (book_id, position, page, content, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (book_id, int(position), int(page), content.strip(), now(), now()),
        )
        return cur.lastrowid


def list_notes(book_id):
    with _connect() as conn:
        return [_row(r) for r in conn.execute(
            "SELECT * FROM notes WHERE book_id = ? ORDER BY id DESC", (book_id,)
        ).fetchall()]


def update_note(book_id, note_id, content):
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE notes SET content = ?, updated_at = ? WHERE id = ? AND book_id = ?",
            (content.strip(), now(), note_id, book_id),
        )
        return cur.rowcount > 0


def delete_note(book_id, note_id):
    with _connect() as conn:
        cur = conn.execute(
            "DELETE FROM notes WHERE id = ? AND book_id = ?", (note_id, book_id)
        )
        return cur.rowcount > 0


def stats():
    with _connect() as conn:
        return {
            "books": conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            "bookmarks": conn.execute("SELECT COUNT(*) FROM bookmarks").fetchone()[0],
            "notes": conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
        }

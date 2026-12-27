-- ============================================================
-- 图书馆智能助手 - 数据库表结构 (SQLite)
-- 数据库文件: src/data/library.db
-- ============================================================

-- 1. 图书分类表
CREATE TABLE IF NOT EXISTS categories (
    category_id   INTEGER PRIMARY KEY,
    category_name TEXT    NOT NULL UNIQUE,
    description   TEXT
);

-- 2. 图书表
CREATE TABLE IF NOT EXISTS books (
    book_id       INTEGER PRIMARY KEY,
    title         TEXT    NOT NULL,
    author        TEXT,
    category_id   INTEGER NOT NULL,
    publisher     TEXT,
    publish_year  INTEGER,
    price         REAL    NOT NULL CHECK(price > 0),
    total_copies  INTEGER NOT NULL DEFAULT 0,
    available     INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);

-- 3. 读者表
CREATE TABLE IF NOT EXISTS readers (
    reader_id     INTEGER PRIMARY KEY,
    name          TEXT    NOT NULL,
    gender        TEXT    CHECK(gender IN ('男','女')),
    dept          TEXT,
    reader_type   TEXT    CHECK(reader_type IN ('本科生','研究生','教师')),
    phone         TEXT,
    register_date TEXT
);

-- 4. 借阅记录表
CREATE TABLE IF NOT EXISTS borrows (
    borrow_id     INTEGER PRIMARY KEY,
    reader_id     INTEGER NOT NULL,
    book_id       INTEGER NOT NULL,
    borrow_date   TEXT    NOT NULL,
    due_date      TEXT    NOT NULL,
    return_date   TEXT,
    status        TEXT    CHECK(status IN ('在借','已还','逾期')),
    FOREIGN KEY (reader_id) REFERENCES readers(reader_id),
    FOREIGN KEY (book_id)   REFERENCES books(book_id)
);

-- 5. 罚金记录表
CREATE TABLE IF NOT EXISTS fines (
    fine_id       INTEGER PRIMARY KEY,
    borrow_id     INTEGER NOT NULL,
    reader_id     INTEGER NOT NULL,
    amount        REAL    NOT NULL,
    paid          INTEGER NOT NULL DEFAULT 0,
    fine_date     TEXT,
    FOREIGN KEY (borrow_id) REFERENCES borrows(borrow_id),
    FOREIGN KEY (reader_id) REFERENCES readers(reader_id)
);

-- 6. 图书评价表
CREATE TABLE IF NOT EXISTS reviews (
    review_id     INTEGER PRIMARY KEY,
    book_id       INTEGER NOT NULL,
    reader_id     INTEGER NOT NULL,
    rating        INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    comment       TEXT,
    review_date   TEXT,
    FOREIGN KEY (book_id)   REFERENCES books(book_id),
    FOREIGN KEY (reader_id) REFERENCES readers(reader_id)
);

-- 常用查询索引
CREATE INDEX IF NOT EXISTS idx_borrows_reader ON borrows(reader_id);
CREATE INDEX IF NOT EXISTS idx_borrows_book   ON borrows(book_id);
CREATE INDEX IF NOT EXISTS idx_borrows_date   ON borrows(borrow_date);
CREATE INDEX IF NOT EXISTS idx_borrows_status ON borrows(status);
CREATE INDEX IF NOT EXISTS idx_books_cat      ON books(category_id);
CREATE INDEX IF NOT EXISTS idx_fines_reader   ON fines(reader_id);

# -*- coding: utf-8 -*-
"""文档解析模块：统一解析 TXT / Markdown / PDF，输出正文、大纲与元数据。

设计目标：
- 不依赖外部大模型或网络服务；
- TXT 自动识别常见中文编码（UTF-8 / GB18030 / GBK）；
- Markdown 自带轻量 HTML 渲染，离线可用且对原始文本做 HTML 转义；
- PDF 使用 pypdf 逐页提取文本，保留页码，便于分页阅读。
"""
import html
import re
from pathlib import Path

SUPPORTED_FORMATS = {".txt", ".md", ".markdown", ".pdf"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


def detect_format(filename):
    """由文件名推断格式，返回 txt / md / pdf，不支持则返回 None。"""
    ext = Path(filename).suffix.lower()
    if ext == ".txt":
        return "txt"
    if ext in (".md", ".markdown"):
        return "md"
    if ext == ".pdf":
        return "pdf"
    return None


def decode_text(raw):
    """按常见编码依次尝试解码字节流。"""
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "big5", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def count_words(text):
    """统计字数：中文按字计，英文按词计。"""
    cn = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cn + en


# ---------------------------------------------------------------------------
# Markdown 轻量渲染（离线、无第三方依赖、转义防注入）
# ---------------------------------------------------------------------------

def _inline(text):
    """行内格式：代码、粗体、斜体、删除线、链接。先转义再替换。"""
    s = html.escape(text, quote=False)
    # 行内代码优先，避免内部符号被后续规则处理
    placeholders = []

    def _hold_code(m):
        placeholders.append("<code>" + m.group(1) + "</code>")
        return "\x00CODE%d\x00" % (len(placeholders) - 1)

    s = re.sub(r"`([^`]+)`", _hold_code, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", s)

    def _link(m):
        label, url = m.group(1), m.group(2).strip()
        if re.match(r"^(javascript|data|vbscript):", url, re.I):
            return label
        return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (
            html.escape(url, quote=True), label)

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)
    for i, code_html in enumerate(placeholders):
        s = s.replace("\x00CODE%d\x00" % i, code_html)
    return s


def _is_table_sep(line):
    return bool(re.match(r"^\s*\|?[\s:|-]+\|?\s*$", line)) and "-" in line


def _split_table_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def render_markdown(text):
    """返回 (html_str, outline)；outline 项形如 {'title','level','anchor'}。"""
    lines = text.splitlines()
    out = []
    outline = []
    i = 0
    n = len(lines)
    sec_no = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # 空行
        if not stripped:
            i += 1
            continue

        # 围栏代码块
        m = re.match(r"^```\s*([\w+-]*)\s*$", stripped)
        if m:
            lang = m.group(1)
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = ' class="lang-%s"' % html.escape(lang, quote=True) if lang else ""
            out.append("<pre><code%s>%s</code></pre>" % (cls, html.escape("\n".join(buf))))
            continue

        # 标题
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2)
            sec_no += 1
            anchor = "sec-%d" % sec_no
            outline.append({"title": title, "level": level, "anchor": anchor})
            out.append('<h%d id="%s">%s</h%d>' % (level, anchor, _inline(title), level))
            i += 1
            continue

        # 分割线
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr>")
            i += 1
            continue

        # 表格
        if "|" in stripped and i + 1 < n and _is_table_sep(lines[i + 1]):
            headers = _split_table_row(stripped)
            i += 2  # 跳过表头与分隔行
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(_split_table_row(lines[i]))
                i += 1
            thead = "<thead><tr>" + "".join("<th>%s</th>" % _inline(c) for c in headers) + "</tr></thead>"
            tbody = "<tbody>" + "".join(
                "<tr>" + "".join("<td>%s</td>" % _inline(c) for c in r) + "</tr>" for r in rows
            ) + "</tbody>"
            out.append("<table>" + thead + tbody + "</table>")
            continue

        # 引用块
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + "".join("<p>%s</p>" % _inline(b) for b in buf if b.strip()) + "</blockquote>")
            continue

        # 无序列表
        if re.match(r"^\s*[-*+]\s+", line):
            items = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append("<li>%s</li>" % _inline(re.sub(r"^\s*[-*+]\s+", "", lines[i])))
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # 有序列表
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append("<li>%s</li>" % _inline(re.sub(r"^\s*\d+\.\s+", "", lines[i])))
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # 普通段落（合并连续非空行）
        buf = []
        while i < n and lines[i].strip() and not re.match(
            r"^(#{1,6}\s|```|>\s?|\s*[-*+]\s+|\s*\d+\.\s+)", lines[i]
        ):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>%s</p>" % _inline(" ".join(buf)))

    return "\n".join(out), outline


# ---------------------------------------------------------------------------
# TXT 章节大纲识别
# ---------------------------------------------------------------------------

TXT_HEADING_PATTERNS = [
    re.compile(r"^\s*第[一二三四五六七八九十百零\d]+[章节回卷篇部]\b.*$"),
    re.compile(r"^\s*第[一二三四五六七八九十百零\d]+[章节回卷篇部][:：、.\s].*$"),
    re.compile(r"^\s*[一二三四五六七八九十]+[、.．]\s*\S.{0,40}$"),
    re.compile(r"^\s*\d+(\.\d+)*[、.．\s]\s*\S.{0,40}$"),
    re.compile(r"^\s*(Chapter|CHAPTER|Section|Part)\s+\d+.*$"),
]


def txt_outline(text):
    """从纯文本中识别章节标题，返回带字符偏移的大纲。"""
    outline = []
    offset = 0
    for line in text.splitlines(keepends=True):
        clean = line.strip()
        if 2 <= len(clean) <= 60 and any(p.match(line) for p in TXT_HEADING_PATTERNS):
            outline.append({"title": clean, "level": 1, "offset": offset})
        offset += len(line)
    return outline[:200]


def render_txt(text):
    """将纯文本按段落渲染为带 data-offset 的 HTML，便于目录跳转。"""
    paragraphs = []
    offset = 0
    buf = []
    buf_offset = 0
    for line in text.splitlines(keepends=True):
        if not line.strip():
            if buf:
                paragraphs.append((buf_offset, "".join(buf).strip()))
                buf = []
            offset += len(line)
            continue
        if not buf:
            buf_offset = offset
        buf.append(line)
        offset += len(line)
    if buf:
        paragraphs.append((buf_offset, "".join(buf).strip()))
    return "\n".join(
        '<p data-offset="%d">%s</p>' % (pos, html.escape(content).replace("\n", "<br>"))
        for pos, content in paragraphs
    )


# ---------------------------------------------------------------------------
# PDF 解析
# ---------------------------------------------------------------------------

def parse_pdf(path):
    """使用 pypdf 逐页提取文本，返回 pages 与按页大纲。"""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    outline = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        text = text.replace("\r\n", "\n").strip()
        pages.append(text)
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        title = first_line[:60] if first_line else "第 %d 页" % idx
        outline.append({"title": "P%d · %s" % (idx, title), "level": 1, "page": idx})
    return pages, outline


# ---------------------------------------------------------------------------
# 统一入口
# ---------------------------------------------------------------------------

def parse_document(path, filename=None):
    """解析文档并返回统一结构。

    返回字段：
        format, text, content_html, pages, outline, page_count, word_count
    """
    path = Path(path)
    filename = filename or path.name
    fmt = detect_format(filename)
    if not fmt:
        raise ValueError("不支持的文件格式，仅支持 TXT / Markdown / PDF")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("文件超过 20 MB 上限")

    if fmt == "pdf":
        pages, outline = parse_pdf(path)
        text = "\n\n".join(pages)
        return {
            "format": "pdf",
            "text": text,
            "content_html": "",
            "pages": pages,
            "outline": outline,
            "page_count": len(pages),
            "word_count": count_words(text),
        }

    text = decode_text(path.read_bytes())
    if fmt == "md":
        content_html, outline = render_markdown(text)
        return {
            "format": "md",
            "text": text,
            "content_html": content_html,
            "pages": [],
            "outline": outline,
            "page_count": 1,
            "word_count": count_words(text),
        }

    return {
        "format": "txt",
        "text": text,
        "content_html": render_txt(text),
        "pages": [],
        "outline": txt_outline(text),
        "page_count": 1,
        "word_count": count_words(text),
    }

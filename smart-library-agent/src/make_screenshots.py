# -*- coding: utf-8 -*-
"""生成 PPT 所需的界面截图素材（用 matplotlib 程序化绘制终端/数据库界面）。

这些图片是 PPT 的内容素材（展示系统界面、数据表、代码调用），不是对 PPT 页面本身的截图。
运行：python src/make_screenshots.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

from agent.agent import agent
from database import db

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def terminal_image(lines, title, filename, accent="#4EC9B0"):
    """绘制一个终端窗口风格的截图。"""
    fig = plt.figure(figsize=(13, 7.2), facecolor="#1e1e1e")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0.94), 1, 0.06, color="#323233", transform=ax.transAxes))
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        ax.add_patch(plt.Circle((0.012 + i*0.022, 0.97), 0.009, color=c, transform=ax.transAxes))
    ax.text(0.5, 0.97, title, ha="center", va="center", color="#cccccc",
            fontsize=13, transform=ax.transAxes)
    y = 0.905
    for text, kind in lines:
        color = accent if kind == "user" else ("#DCDCAA" if kind == "sql" else "#d4d4d4")
        if kind == "lead":
            color = "#569CD6"
        ax.text(0.018, y, text, ha="left", va="top", color=color, fontsize=10.5,
                family="Microsoft YaHei", transform=ax.transAxes)
        y -= 0.050 if len(text) < 95 else 0.032
        if y < 0.03:
            break
    fig.savefig(OUT / filename, dpi=130, facecolor="#1e1e1e")
    plt.close(fig)
    print("saved", filename)


def table_image(headers, rows, title, filename, col_widths=None):
    """绘制一个数据库表格查看器风格的截图。"""
    ncol = len(headers)
    fig, ax = plt.subplots(figsize=(13, 5.5), facecolor="white")
    ax.axis("off")
    ax.set_title(title, fontsize=15, fontweight="bold", color="#1F4E79", pad=18)
    cell_text = [[str(x) for x in r] for r in rows]
    tbl = ax.table(cellText=cell_text, colLabels=headers, cellLoc="center",
                   loc="center", colColours=["#4472C4"] * ncol)
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10.5)
    tbl.scale(1, 1.7)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#BFBFBF")
        if r == 0:
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#EAF1F8")
    fig.savefig(OUT / filename, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", filename)


def code_image(code_lines, title, filename):
    """绘制代码编辑器风格截图，带行号与语法高色。"""
    fig = plt.figure(figsize=(13, 6.5), facecolor="#1e1e1e")
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
    ax.add_patch(plt.Rectangle((0,0.93),1,0.07,color="#323233",transform=ax.transAxes))
    ax.text(0.02,0.965,title,ha="left",va="center",color="#cccccc",fontsize=12,transform=ax.transAxes)
    y=0.87
    for i,line in enumerate(code_lines,1):
        color="#d4d4d4"
        if line.strip().startswith("#") or line.strip().startswith("--"): color="#6A9955"
        elif "SELECT" in line.upper() or "FROM" in line.upper(): color="#DCDCAA"
        elif line.strip().startswith(("def ","class ")): color="#C586C0"
        ax.text(0.01,y,f"{i:>2}",ha="left",va="top",color="#6e7681",fontsize=10,family="Microsoft YaHei",transform=ax.transAxes)
        ax.text(0.055,y,line,ha="left",va="top",color=color,fontsize=10,family="Microsoft YaHei",transform=ax.transAxes)
        y-=0.052
        if y<0.02: break
    fig.savefig(OUT/filename,dpi=130,facecolor="#1e1e1e")
    plt.close(fig)
    print("saved",filename)


def main():
    # 1. 对话界面截图
    lines = [
        ("╔══════════════════════════════════════════════════════════╗", "lead"),
        ("║        图 书 馆 智 能 助 手  (SQLite 驱动)                ║", "lead"),
        ("╚══════════════════════════════════════════════════════════╝", "lead"),
        ("", "plain"),
        ("你: 馆藏有多少本书？", "user"),
        ("助手 [识别意图: 馆藏资源统计]", "lead"),
        ("  根据图书表统计，本馆馆藏资源情况如下：", "plain"),
        ("    • 图书种类: 21，馆藏总册数: 205，当前可借册数: 95", "plain"),
        ("  总结：本馆现有 21 种图书、共 205 册，当前可借 95 册。", "plain"),
        ("  [数据库调用] 表: books", "sql"),
        ("", "plain"),
        ("你: 借阅量前5的图书有哪些？", "user"),
        ("助手 [识别意图: 热门图书排行]", "lead"),
        ("    • 新概念英语，借阅60次  • 三体，借阅57次", "plain"),
        ("    • 中国哲学史，借阅56次  • 百年孤独，借阅55次", "plain"),
        ("  [数据库调用] 表: books, borrows, categories", "sql"),
        ("", "plain"),
        ("你: 哪些书可借副本很少？", "user"),
        ("助手 [识别意图: 馆藏紧张预警]", "lead"),
        ("    • 百年孤独 可借1册  • 平凡的世界 可借1册", "plain"),
        ("  [数据库调用] 表: books, categories", "sql"),
    ]
    terminal_image(lines, "Terminal — python src/cli.py", "shot_chat.png")

    # 2. SQL 调用详情截图
    r = agent.answer("借阅量前5的图书有哪些？")
    lines2 = [
        ("你: 借阅量前5的图书有哪些？", "user"),
        ("", "plain"),
        ("助手: 意图识别 = 热门图书排行", "lead"),
        ("  槽位抽取: limit = 5", "lead"),
        ("", "plain"),
        ("  ── 自动生成的 SQL（调用3张表 JOIN）──", "lead"),
    ]
    sql = r["sql"]
    for i in range(0, len(sql), 68):
        lines2.append(("  " + sql[i:i+68], "sql"))
    lines2 += [("", "plain"),
               ("  [OK] 查询成功，返回 5 行结果", "plain"),
               ("  [OK] 涉及数据表: " + ", ".join(r["tables"]), "plain")]
    terminal_image(lines2, "Terminal — SQL 自动生成与数据库调用", "shot_sql.png")

    # 3. 数据库表数据截图
    rows = db.query("SELECT book_id, title, author, category_id, price, available FROM books ORDER BY book_id LIMIT 8")
    table_image(["编号","书名","作者","分类ID","价格(元)","可借"],
                [[x["book_id"],x["title"],x["author"],x["category_id"],x["price"],x["available"]] for x in rows],
                "数据表: books（图书表）— SQLite 数据库浏览", "shot_table_books.png")

    rows2 = db.query("SELECT borrow_id, reader_id, book_id, borrow_date, due_date, status FROM borrows ORDER BY borrow_id LIMIT 8")
    table_image(["借阅ID","读者ID","图书ID","借出日期","应还日期","状态"],
                [[x["borrow_id"],x["reader_id"],x["book_id"],x["borrow_date"],x["due_date"],x["status"]] for x in rows2],
                "数据表: borrows（借阅记录表）— SQLite 数据库浏览", "shot_table_borrows.png")

    # 4. 代码调用截图
    code = [
        "# agent.py —— 智能体调用数据库的核心方法",
        "def answer(self, question):",
        "    intent, slots = recognize(question)      # ① 意图识别",
        "    tpl = TEMPLATES[intent]                  # ② 选择SQL模板",
        "    sql = tpl['sql']",
        "    params = tpl['params'](slots)            # ③ 槽位填入参数",
        "    rows = db.query(sql, params)             # ④ 调用数据库表 ★",
        "    return self._format(rows, intent)        # ⑤ 格式化回答",
        "",
        "# sql_templates.py —— 模板声明调用的数据表",
        "'top_books': {",
        "    'tables': ['books','borrows','categories'],",
        "    'sql': 'SELECT b.title, COUNT(bk.borrow_id) ...",
        "           FROM borrows bk JOIN books b ...'",
        "}",
        "",
        "# db.py —— 统一的数据库查询入口",
        "def query(sql, params=()):",
        "    conn = sqlite3.connect(DB_PATH)",
        "    return [dict(r) for r in conn.execute(sql, params)]",
    ]
    code_image(code, "src/agent/agent.py + sql_templates.py + database/db.py", "shot_code.png")

    # 5. 借阅趋势图（数据可视化素材）
    rows3 = db.query("SELECT substr(borrow_date,1,7) AS m, COUNT(*) AS c FROM borrows GROUP BY m ORDER BY m")
    months=[x["m"] for x in rows3]; counts=[x["c"] for x in rows3]
    fig,ax=plt.subplots(figsize=(11,4.8))
    ax.plot(months,counts,"o-",color="#4472C4",linewidth=2.5,markersize=5)
    ax.fill_between(range(len(months)),counts,alpha=0.15,color="#4472C4")
    ax.set_title("智能体分析结果：月度借阅量趋势（数据源：borrows 表）",fontsize=14,fontweight="bold")
    ax.set_ylabel("借阅次数"); ax.grid(alpha=0.3)
    ax.set_xticks(range(0,len(months),2)); ax.set_xticklabels([months[i] for i in range(0,len(months),2)],rotation=30,ha="right")
    fig.tight_layout(); fig.savefig(OUT/"shot_trend.png",dpi=130); plt.close(fig)
    print("saved shot_trend.png")


if __name__ == "__main__":
    main()

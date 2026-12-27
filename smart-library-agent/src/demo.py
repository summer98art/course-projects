# -*- coding: utf-8 -*-
"""自动化演示：依次展示智能体对多个问题的回答、SQL调用与表数据。

运行：python src/demo.py
输出会同时打印到终端并保存为 screenshots/demo_output.txt（PPT 截图素材来源）。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.agent import agent
from database import db

QUESTIONS = [
    "馆藏有多少本书？",
    "借阅量前5的图书有哪些？",
    "各分类的馆藏情况怎么样？",
    "哪些书可借副本很少？",
    "借阅最多的是哪位读者？",
    "哪些图书逾期未还？",
]

SEP = "=" * 64


def main():
    out = []
    def emit(s=""):
        print(s)
        out.append(s)

    emit(SEP)
    emit("        图书馆智能助手 · 功能演示".center(50))
    emit(SEP)

    emit("\n【数据库概览】各表数据量：")
    for t, n in db.table_stats().items():
        emit(f"    {t:<14} {n:>6} 行")

    for q in QUESTIONS:
        emit("\n" + SEP)
        emit(f"🧑 用户: {q}")
        res = agent.answer(q)
        emit(f"🤖 助手 [识别意图: {res['intent_name']}]")
        emit(res["answer"])
        emit("\n   ── 数据库调用详情 ──")
        emit(f"   调用数据表: {', '.join(res['tables'])}")
        emit(f"   执行SQL: {res['sql']}")

    emit("\n" + SEP)
    emit("演示结束")
    emit(SEP)

    # 保存文本素材
    sp = ROOT / "screenshots" / "demo_output.txt"
    sp.write_text("\n".join(out), encoding="utf-8")
    print(f"\n[已保存演示文本] {sp}")


if __name__ == "__main__":
    main()

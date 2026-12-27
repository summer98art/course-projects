# -*- coding: utf-8 -*-
"""图书馆智能助手 —— 命令行交互入口。

运行：python src/cli.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.agent import agent

BANNER = r"""
╔══════════════════════════════════════════════════════════╗
║        图 书 馆 智 能 助 手  (SQLite 驱动)               ║
║            Intelligent Library Assistant                ║
╚══════════════════════════════════════════════════════════╝
"""


def main():
    print(BANNER)
    print("输入问题开始对话，输入 help 查看能力，输入 sql 显示最近一次SQL，输入 quit 退出。\n")
    last = None
    while True:
        try:
            q = input("🧑 你: ").strip()
        except EOFError:
            break
        if not q:
            continue
        if q.lower() in ("quit", "exit", "q"):
            print("🤖 助手: 再见！")
            break
        if q.lower() == "help":
            agent.show_capabilities()
            continue
        if q.lower() == "sql":
            if last and last.get("sql"):
                print("🤖 助手: 最近一次调用的SQL：")
                print("   " + last["sql"])
                print(f"   调用表: {', '.join(last['tables'])}")
            else:
                print("🤖 助手: 还没有执行过查询。")
            continue
        res = agent.answer(q)
        print(f"\n🤖 助手（意图: {res['intent_name']}）:")
        print(res["answer"])
        if res.get("sql"):
            print(f"\n   [数据库调用] 表: {', '.join(res['tables'])}")
        print("-" * 60)
        last = res


if __name__ == "__main__":
    main()

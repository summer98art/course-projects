# -*- coding: utf-8 -*-
"""图书馆智能助手 —— 智能体主类。

工作流程（ tools 调用链 ）：
    用户问题 → 意图识别(intent) → 槽位抽取 → 选择SQL模板 → 调用数据库(db.query) → 结果格式化
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.intent import recognize, intent_description
from agent.sql_templates import TEMPLATES
from database import db

# 每个意图对应的中文回答引导语
ANSWER_LEADS = {
    "collection_total": "根据图书表统计，本馆馆藏资源情况如下：",
    "borrow_trend": "按月汇总借阅记录，借阅趋势如下：",
    "top_books": "综合借阅记录、图书表与分类表，热门图书排行如下：",
    "category_collection": "按图书分类汇总馆藏，结果如下：",
    "reader_top": "关联读者表与借阅记录，借阅次数最多的读者为：",
    "dept_borrow": "按读者所属学院统计，借阅分布如下：",
    "overdue": "以下读者存在逾期未还图书，请及时催还：",
    "book_search": "查询到以下图书信息：",
    "low_stock": "以下图书可借副本较少，建议增购：",
    "book_rating": "综合图书评价，口碑最好的图书为：",
    "reader_type": "读者类型构成如下：",
}


class LibraryAgent:
    def __init__(self):
        self.name = "图书馆智能助手"
        self.intents = list(TEMPLATES.keys())

    def answer(self, question, verbose=False):
        """回答用户问题，返回结果字典。"""
        intent, slots = recognize(question)
        result = {
            "question": question,
            "intent": intent,
            "intent_name": intent_description(intent),
            "slots": slots,
            "sql": None,
            "tables": [],
            "rows": [],
            "answer": "",
            "ok": False,
        }
        if intent is None:
            result["answer"] = (
                "抱歉，这个问题我暂时无法回答。我可以帮您查询：馆藏统计、月度借阅趋势、热门图书、"
                "分类馆藏、借阅之星、学院借阅分布、逾期查询、图书搜索、馆藏紧张预警、图书评分、读者类型等。\n"
                "例如：‘馆藏有多少本书？’‘借阅量前5的图书’‘查询三体这本书’。"
            )
            return result

        tpl = TEMPLATES[intent]
        sql = tpl["sql"]
        params = tpl["params"](slots)
        try:
            rows = db.query(sql, params)
        except Exception as e:
            result["answer"] = f"查询数据库时出错：{e}"
            return result

        result.update({
            "sql": sql,
            "tables": tpl["tables"],
            "rows": rows,
            "ok": True,
            "answer": self._format(rows, intent, slots),
        })
        return result

    def _format(self, rows, intent, slots):
        """将 SQL 查询结果格式化为自然语言回答。"""
        if not rows:
            if intent == "book_search":
                return "没有找到相关图书，换个关键词试试。"
            return "没有查询到符合条件的数据。"
        lead = ANSWER_LEADS.get(intent, "查询结果如下：")
        lines = [lead]
        for r in rows:
            parts = [f"{k}: {v}" for k, v in r.items()]
            lines.append("  • " + "，".join(parts))
        if intent == "collection_total":
            r = rows[0]
            lines.append(
                f"\n总结：本馆现有 {r['图书种类']} 种图书、共 {r['馆藏总册数']} 册，"
                f"当前可借 {r['当前可借册数']} 册。"
            )
        return "\n".join(lines)

    def show_capabilities(self):
        caps = [
            ("馆藏资源统计（种类/总册数）", "collection_total"),
            ("月度借阅趋势", "borrow_trend"),
            ("热门图书排行（如前5名）", "top_books"),
            ("分类馆藏分析", "category_collection"),
            ("借阅之星排行", "reader_top"),
            ("学院借阅分布", "dept_borrow"),
            ("逾期未还与罚金查询", "overdue"),
            ("图书信息查询（如查三体）", "book_search"),
            ("图书口碑评分", "book_rating"),
            ("馆藏紧张预警", "low_stock"),
            ("读者类型分布", "reader_type"),
        ]
        print(f"\n{self.name} —— 我可以回答以下问题：")
        for desc, _ in caps:
            print(f"  • {desc}")
        print()


# 单例
agent = LibraryAgent()

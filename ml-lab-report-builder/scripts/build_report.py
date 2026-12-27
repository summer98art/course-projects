#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据驱动的机器学习/数据分析课程实验报告生成器。

用法：
    python build_report.py --config report_config.json
    python build_report.py --results results.json --figures figures --code src/*.py \
        --author "计算机1班 张三 202300000001" --output "实验报告.docx"
    python build_report.py --config report_config.json --verify

依赖：python-docx（pip install python-docx）。
报告中所有指标、样本数、特征维度均来自真实实验输出，不编造数值。
"""

import argparse
import html
import json
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

DOCX_BACKEND = "python-docx"

METRIC_LABELS = {
    "accuracy": "准确率 Accuracy",
    "precision": "精确率 Precision",
    "recall": "召回率 Recall",
    "f1": "F1 值",
    "roc_auc": "ROC-AUC",
    "auc": "AUC",
    "mse": "均方误差 MSE",
    "rmse": "均方根误差 RMSE",
    "mae": "平均绝对误差 MAE",
    "r2": "决定系数 R²",
    "train_seconds": "训练耗时 (s)",
}

FIGURE_TITLES = {
    "performance_bar": "各模型性能指标对比",
    "learning_curves": "模型学习曲线（训练集与验证集）",
    "training_dynamics": "模型训练动态过程",
    "roc_curves": "各模型 ROC 曲线对比",
    "confusion_matrices": "各模型混淆矩阵",
    "feature_importance": "特征重要性排序",
    "loss_curve": "训练损失变化曲线",
}


# ---------------------------------------------------------------------------
# 样式工具
# ---------------------------------------------------------------------------
def set_font(run, name="宋体", size=12, bold=False, italic=False, color=None):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")


def shade_cell(cell, hex_color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def set_table_borders(table, color="B8C4D4"):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblpr.append(borders)


def set_cell_text(cell, text, bold=False, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(str(text))
    set_font(run, "宋体", size, bold=bold)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("第 ")
    set_font(r1, "宋体", 9)
    run = p.add_run()
    set_font(run, "宋体", 9)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    r2 = p.add_run(" 页")
    set_font(r2, "宋体", 9)


def insert_toc_field(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    hint = OxmlElement("w:t")
    hint.text = "（在 Word 中右键此处选择“更新域”以生成目录页码）"
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    for el in (fld1, instr, fld2, hint, fld3):
        run._r.append(el)
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)


# ---------------------------------------------------------------------------
# 文档构件
# ---------------------------------------------------------------------------
class ReportBuilder:
    def __init__(self, cfg, base_dir):
        self.cfg = cfg
        self.base = base_dir
        self.doc = Document()
        self.fig_no = 0
        self.table_no = 0
        self.code_count = 0
        self._init_styles()

    def _init_styles(self):
        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(12)
        normal.paragraph_format.line_spacing = 1.5
        rpr = normal.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        rfonts.set(qn("w:eastAsia"), "宋体")
        for sec in self.doc.sections:
            sec.top_margin = Cm(2.5)
            sec.bottom_margin = Cm(2.5)
            sec.left_margin = Cm(2.8)
            sec.right_margin = Cm(2.8)
            add_page_number_footer(sec)

    def heading(self, text, level=1):
        h = self.doc.add_heading(text, level=level)
        for r in h.runs:
            set_font(r, "黑体" if level <= 2 else "宋体", 16 if level == 1 else (14 if level == 2 else 12), bold=True)
        return h

    def body(self, text, indent=True, size=12):
        p = self.doc.add_paragraph(text)
        if indent:
            p.paragraph_format.first_line_indent = Pt(size * 2)
        for r in p.runs:
            set_font(r, "宋体", size)
        return p

    def bullet(self, text, size=11.5):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(24)
        p.paragraph_format.first_line_indent = Pt(-12)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run("• " + text)
        set_font(r, "宋体", size)
        return p

    def caption(self, text, kind="图"):
        if kind == "图":
            self.fig_no += 1
            label = "图 %d  %s" % (self.fig_no, text)
        else:
            self.table_no += 1
            label = "表 %d  %s" % (self.table_no, text)
        p = self.doc.add_paragraph(label)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(8)
        for r in p.runs:
            set_font(r, "宋体", 10.5, italic=True)
        return p

    def formula(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        set_font(r, "Consolas", 11)
        return p

    def table(self, headers, rows, caption_text):
        self.caption(caption_text, "表")
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(t)
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            set_cell_text(c, h, bold=True, size=10)
            shade_cell(c, "DCE6F1")
        for row in rows:
            cells = t.add_row().cells
            for i, val in enumerate(row):
                set_cell_text(cells[i], val, size=10)
        self.doc.add_paragraph()
        return t

    def picture(self, path, caption_text):
        if not path.exists():
            return False
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=Cm(14.5))
        self.caption(caption_text, "图")
        return True

    def code_block(self, file_path, title):
        self.heading(title, 2)
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in lines:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            lead = len(line) - len(line.lstrip(" "))
            esc = html.escape(line[lead:])
            run = p.add_run(" " * lead + (esc or " "))
            set_font(run, "Consolas", 8)
        self.code_count += 1


# ---------------------------------------------------------------------------
# 配置与路径解析
# ---------------------------------------------------------------------------
def resolve(path_str, base_dir):
    if not path_str:
        return None
    p = Path(path_str)
    return p if p.is_absolute() else (base_dir / p)


def parse_author(author):
    """把 '班级 姓名 学号' 解析为 (姓名, 学号, 班级)。

    先识别班级（含「班/专业/学院」），再识别学号（纯数字或字母数字串且长度 >= 6），
    避免「计算机1班」这类含数字的班级名被误判为学号。
    """
    import re
    parts = [x for x in str(author).replace("，", " ").replace(",", " ").split() if x]
    cls = next((x for x in parts if any(k in x for k in ("班", "专业", "学院"))), "")
    sid = next((x for x in parts if x != cls and re.fullmatch(r"[A-Za-z0-9_-]{6,}", x)), "")
    name = ""
    for x in parts:
        if x != sid and x != cls and not any(ch.isdigit() for ch in x):
            name = x
            break
    return name or "姓名", sid or "学号", cls or ""


def auto_detect(cfg, base_dir):
    """为缺省字段探测同级目录下的常见材料。"""
    if not cfg.get("results"):
        for cand in ("results/results.json", "results.json", "results/metrics.json"):
            if (base_dir / cand).exists():
                cfg["results"] = cand
                break
    if not cfg.get("stats"):
        for cand in ("results/preprocess_stats.json", "preprocess_stats.json", "results/stats.json"):
            if (base_dir / cand).exists():
                cfg["stats"] = cand
                break
    if not cfg.get("figures"):
        fig_dir = next((base_dir / c for c in ("figures", "results/figures") if (base_dir / c).is_dir()), None)
        if fig_dir:
            cfg["figures"] = [str(p) for p in sorted(fig_dir.glob("*.png"))]


def fmt_metric(key, val):
    if isinstance(val, str):
        return val
    if not isinstance(val, (int, float)):
        return str(val)
    if "seconds" in key or "time" in key:
        return "%.2f" % val
    return "%.4f" % val


def metric_label(key):
    return METRIC_LABELS.get(key.lower(), key)


# ---------------------------------------------------------------------------
# 正文生成
# ---------------------------------------------------------------------------
def build_cover(b, cfg):
    for _ in range(4):
        b.doc.add_paragraph()
    p = b.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(cfg.get("course", "机器学习课程实验"))
    set_font(r, "黑体", 18, bold=True)
    p = b.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run(cfg.get("title", "机器学习大作业实验报告"))
    set_font(r, "黑体", 24, bold=True)
    if cfg.get("subtitle"):
        p = b.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(cfg["subtitle"])
        set_font(r, "宋体", 14)
    for _ in range(6):
        b.doc.add_paragraph()
    name, sid, cls = parse_author(cfg.get("author", "计算机1班 张三 202300000001"))
    info = [x for x in ("班级：" + cls if cls else "", "姓名：" + name, "学号：" + sid,
                        "提交日期：" + cfg.get("date", date.today().strftime("%Y年%m月%d日"))) if x]
    for line in info:
        p = b.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line)
        set_font(r, "宋体", 14)
    b.doc.add_page_break()


def build_toc(b):
    p = b.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("目  录")
    set_font(r, "黑体", 16, bold=True)
    insert_toc_field(b.doc)
    b.doc.add_page_break()


def build_intro(b, cfg, results):
    b.heading("一、实验目的与要求", 1)
    for para in cfg.get("purpose", [
        "理解监督学习与无监督学习的基本思想，掌握常见分类/聚类模型的建模流程与适用条件。",
        "完成数据清洗、特征编码、标准化、训练集/验证集/测试集划分等完整预处理环节，分析预处理对模型性能的影响。",
        "在统一数据集上实现多种算法并做横向对比，熟练使用准确率、精确率、召回率、F1 值、ROC-AUC 等评价指标。",
        "通过绘制学习曲线、ROC 曲线与混淆矩阵，从过拟合、类别不平衡与判别能力等角度解释实验结果。",
    ]):
        b.body(para)
    b.heading("实验任务", 2)
    b.body("本实验在统一的数据划分与评价口径下训练 %d 个模型，记录测试集指标与训练耗时，"
           "绘制性能对比图与诊断图表，并给出结论分析。" % len(results))


def build_env_data(b, cfg, stats):
    b.heading("二、实验环境与数据集", 1)
    b.heading("实验环境", 2)
    for line in cfg.get("environment", [
        "操作系统：Windows；编程语言：Python 3；核心依赖：NumPy、Pandas、scikit-learn、Matplotlib、SciPy。",
        "开发工具：VS Code / Jupyter Notebook；报告排版：Word（python-docx）。",
    ]):
        b.bullet(line)
    b.heading("数据集与预处理", 2)
    b.body(cfg.get("dataset_desc", "实验使用公开数据集，先处理缺失值与异常标记，再对类别特征做独热编码、对数值特征做标准化，并按分层抽样划分训练集、验证集与测试集。"))
    if stats:
        rows = []
        for k, v in stats.items():
            if isinstance(v, dict):
                text = "；".join("%s=%s" % (kk, vv) for kk, vv in list(v.items())[:6])
                if len(v) > 6:
                    text += " 等"
            elif isinstance(v, list):
                text = ", ".join(str(x) for x in v[:8])
            else:
                text = str(v)
            rows.append([k, text])
        b.table(["统计项", "数值 / 说明"], rows, "数据预处理与数据集统计")


def build_principles(b, cfg, results):
    b.heading("三、算法原理", 1)
    notes = cfg.get("algorithm_notes", {})
    defaults = {
        "svm": "支持向量机（SVM）通过在特征空间寻找最大间隔超平面完成分类，配合 RBF 核可拟合非线性边界；正则化参数 C 与核宽度 gamma 控制间隔与复杂度的权衡。",
        "mlp": "多层感知机（MLP）由输入层、隐藏层与输出层组成，经反向传播与梯度下降优化交叉熵损失，能够学习复杂的非线性特征组合。",
        "随机森林": "随机森林通过自助采样构建多棵决策树并投票集成，随机特征选择降低树间相关性，具备抗过拟合与特征重要性评估能力。",
        "em": "EM（期望最大化）算法在含隐变量的概率模型中交替执行 E 步（估计后验责任）与 M 步（最大化对数似然）；高斯混合模型（GMM）以多个高斯分布混合刻画数据，需将聚类标签按多数投票映射回类别。",
        "逻辑回归": "逻辑回归以 Sigmoid 函数将线性组合映射为概率，通过最大似然估计参数，形式简单、可解释性强。",
        "决策树": "决策树按信息增益或基尼指数递归划分特征空间，路径对应分类规则。",
        "knn": "K 近邻依据测试样本在特征空间中最近的 K 个训练样本多数投票决定类别。",
        "朴素贝叶斯": "朴素贝叶斯基于特征条件独立假设，用贝叶斯公式计算后验概率。",
        "xgboost": "XGBoost 以梯度提升框架串行训练弱学习器，目标函数加入正则项以控制复杂度。",
    }
    for name in results:
        key = name.lower()
        note = notes.get(name) or next((v for k, v in defaults.items() if k in key), None)
        if not note:
            note = "%s 是本实验参与对比的模型之一，按对应算法在训练集上拟合参数，并在验证集上调参后于测试集评估。" % name
        b.heading(name, 2)
        b.body(note)
    if cfg.get("formulas"):
        b.heading("关键公式", 2)
        for f in cfg["formulas"]:
            b.formula(f)


def build_design(b, cfg, results):
    b.heading("四、实验设计与实现", 1)
    b.heading("整体流程", 2)
    for i, step in enumerate(cfg.get("steps", [
        "读取原始数据，处理缺失值、异常标记与重复样本；",
        "对类别变量独热编码、对连续变量标准化，形成统一特征矩阵；",
        "按固定随机种子分层划分训练集、验证集与测试集；",
        "在各模型上训练并在验证集调参，记录训练时间与学习曲线；",
        "在测试集上统一计算评价指标，输出对比表与可视化图表。",
    ]), 1):
        b.bullet("%d. %s" % (i, step))
    b.heading("模型配置", 2)
    rows = []
    for name, info in results.items():
        rows.append([name,
                     str(info.get("params", "按默认或验证集调优参数")),
                     "%.2f s" % info["train_seconds"] if isinstance(info.get("train_seconds"), (int, float)) else "—"])
    b.table(["模型", "主要参数 / 说明", "训练耗时"], rows, "各模型训练配置与耗时")


def build_results(b, cfg, results, figure_paths, figure_captions):
    b.heading("五、实验结果与分析", 1)
    b.heading("评价指标定义", 2)
    b.formula("Accuracy = (TP + TN) / (TP + TN + FP + FN)")
    b.formula("Precision = TP / (TP + FP),   Recall = TP / (TP + FN)")
    b.formula("F1 = 2 * Precision * Recall / (Precision + Recall)")
    b.body("ROC 曲线以假正例率（FPR）为横轴、真正例率（TPR）为纵轴，其下面积 AUC 反映模型在不同阈值下的整体判别能力；AUC 越接近 1 越好，0.5 表示随机猜测。")

    metric_keys = []
    for info in results.values():
        for k in info.get("metrics", {}):
            if k not in metric_keys:
                metric_keys.append(k)
    headers = ["模型"] + [metric_label(k) for k in metric_keys]
    rows = []
    for name, info in results.items():
        m = info.get("metrics", {})
        rows.append([name] + [fmt_metric(k, m.get(k, "—")) for k in metric_keys])
    b.table(headers, rows, "各模型测试集性能对比")

    if metric_keys and "accuracy" in metric_keys:
        best_acc = max(results, key=lambda k: results[k]["metrics"].get("accuracy", -1))
        best_line = "按准确率排序，最优模型为「%s」（Accuracy = %s）" % (
            best_acc, fmt_metric("accuracy", results[best_acc]["metrics"]["accuracy"]))
        if "roc_auc" in metric_keys:
            best_auc = max(results, key=lambda k: results[k]["metrics"].get("roc_auc", -1))
            best_line += "；按 ROC-AUC 排序，最优模型为「%s」（AUC = %s）" % (
                best_auc, fmt_metric("roc_auc", results[best_auc]["metrics"]["roc_auc"]))
        b.body(best_line + "。")

    b.heading("各模型结果解读", 2)
    acc_rank = sorted(results, key=lambda k: results[k]["metrics"].get("accuracy", -1), reverse=True)
    has_auc = any("roc_auc" in v.get("metrics", {}) or "auc" in v.get("metrics", {}) for v in results.values())
    auc_rank = (sorted(results,
                       key=lambda k: results[k]["metrics"].get("roc_auc", results[k]["metrics"].get("auc", -1)),
                       reverse=True) if has_auc else [])
    times = {k: v["train_seconds"] for k, v in results.items()
             if isinstance(v.get("train_seconds"), (int, float))}
    fastest = min(times, key=times.get) if times else None
    best_acc_val = results[acc_rank[0]]["metrics"].get("accuracy", 0) if acc_rank else 0
    model_notes = cfg.get("model_notes", {})

    for name, info in results.items():
        m = info.get("metrics", {})
        acc = fmt_metric("accuracy", m.get("accuracy", "—"))
        auc = fmt_metric("roc_auc", m.get("roc_auc", m.get("auc", "—")))
        f1 = fmt_metric("f1", m.get("f1", "—"))
        rank_a = acc_rank.index(name) + 1
        parts = ["「%s」取得 Accuracy = %s（第 %d/%d 名）、F1 = %s" % (name, acc, rank_a, len(results), f1)]
        if has_auc:
            parts.append("ROC-AUC = %s（第 %d/%d 名）" % (auc, auc_rank.index(name) + 1, len(results)))
        if name == acc_rank[0]:
            parts.append("综合准确率在本组实验中表现最优")
        elif isinstance(m.get("accuracy"), (int, float)):
            parts.append("较最优模型低 %.4f" % (best_acc_val - m["accuracy"]))
        if fastest:
            if name == fastest:
                parts.append("训练耗时 %.2f s，为最快" % times[name])
            elif name in times:
                parts.append("训练耗时 %.2f s，约为最快模型的 %.1f 倍" % (times[name], times[name] / max(times[fastest], 1e-6)))
        text = "，".join(parts) + "。"
        text += model_notes.get(name, "结合类别分布与混淆矩阵，当正负样本不均衡时，单纯追求准确率容易偏向多数类，应综合 F1 与 ROC-AUC 判断模型实用性。")
        b.body(text)

    if figure_paths:
        b.heading("可视化分析", 2)
        for fp in figure_paths:
            stem = fp.stem
            title = figure_captions.get(fp.name) or figure_captions.get(stem) or FIGURE_TITLES.get(stem, stem.replace("_", " "))
            b.picture(fp, title)
            if "learning" in stem or "dynamic" in stem:
                b.body("由学习曲线可观察训练集与验证集指标的差距：差距较小说明泛化良好；"
                       "若训练指标高而验证指标低，则存在过拟合，需加强正则化或扩充数据。")
            elif "roc" in stem:
                b.body("ROC 曲线越靠近左上角、AUC 越大，说明模型对正负样本的排序判别能力越强。")
            elif "confusion" in stem:
                b.body("混淆矩阵展示了各类样本的真实标签与预测标签分布，可直接读出 TP、FP、FN、TN，"
                       "用于定位模型更倾向于漏报还是误报。")
            elif "performance" in stem or "bar" in stem:
                b.body("柱状图直观对比各模型在不同指标上的表现，可快速识别综合性能最优的方案。")

    for sec in cfg.get("extra_sections", []):
        b.heading(sec.get("title", "补充分析"), int(sec.get("level", 2)))
        for para in sec.get("paragraphs", []):
            b.body(para)
        for item in sec.get("bullets", []):
            b.bullet(item)


def build_conclusion(b, cfg, results):
    b.heading("六、结论与心得", 1)
    conclusion = cfg.get("conclusion")
    if conclusion:
        for para in conclusion if isinstance(conclusion, list) else [conclusion]:
            b.body(para)
        return
    if not results:
        b.body("本实验完成了既定流程，后续可继续扩充数据与模型。")
        return
    best = max(results, key=lambda k: results[k]["metrics"].get("accuracy", 0))
    b.body("本实验在统一的数据预处理与划分口径下完成了 %d 种模型的训练与对比，"
           "其中「%s」在准确率指标上表现最好。实验表明，特征编码与标准化保证了各模型输入的一致性，"
           "分层划分降低了类别比例漂移带来的偏差；在不同算法之间，线性/核方法与集成模型的表现差异"
           "主要来自对非线性边界与特征交互的刻画能力。" % (len(results), best))
    b.body("通过本次实验，进一步熟悉了从数据清洗、模型训练、调参到指标评估与可视化的完整闭环，"
           "也认识到单一准确率不足以评价不平衡分类问题，需结合精确率、召回率、F1 与 ROC-AUC 综合判断，"
           "并通过学习曲线诊断过拟合与欠拟合。")


def build_appendix(b, cfg, code_files, base_dir):
    if not code_files:
        return
    b.doc.add_page_break()
    b.heading("附录 A  源代码", 1)
    b.body("以下为本次实验的核心实现代码，按模块顺序列出，可直接复现实验流程。")
    for idx, item in enumerate(code_files, 1):
        if isinstance(item, dict):
            title = item.get("title", "程序 %d" % idx)
            rel = item.get("path", "")
        elif "|" in str(item):
            title, rel = str(item).split("|", 1)
        else:
            rel = str(item)
            title = "模块 %s" % Path(rel).name
        fp = resolve(rel.strip(), base_dir)
        if not fp or not fp.exists():
            print("[WARN] 源码文件不存在，已跳过:", rel)
            continue
        b.code_block(fp, "A.%d  %s" % (idx, title.strip()))


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def load_config(args):
    if args.config:
        cfg_path = resolve(args.config, Path.cwd())
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        base = cfg_path.parent
    else:
        cfg = {}
        base = Path.cwd()
    for key in ("results", "stats", "output", "title", "author", "course", "subtitle"):
        val = getattr(args, key, None)
        if val:
            cfg[key] = val
    if args.figures:
        cfg["figures"] = args.figures
    if args.code:
        cfg["code_files"] = args.code
    auto_detect(cfg, base)
    return cfg, base


def generate(cfg, base):
    results_path = resolve(cfg.get("results"), base)
    results = {}
    if results_path and results_path.exists():
        results = json.loads(results_path.read_text(encoding="utf-8"))
    else:
        print("[WARN] 未找到 results.json，报告中的指标分析将为空，请补充真实实验输出。")

    stats_path = resolve(cfg.get("stats"), base)
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path and stats_path.exists() else {}

    figure_paths = []
    for item in cfg.get("figures", []):
        fp = resolve(item, base)
        if fp and fp.is_dir():
            figure_paths.extend(sorted(fp.glob("*.png")))
        elif fp and fp.exists():
            figure_paths.append(fp)
    figure_captions = cfg.get("figure_captions", {})

    code_files = cfg.get("code_files", [])
    if not code_files and cfg.get("code_dir"):
        code_dir = resolve(cfg["code_dir"], base)
        if code_dir and code_dir.is_dir():
            code_files = sorted(str(p) for p in code_dir.glob("*.py"))

    b = ReportBuilder(cfg, base)
    build_cover(b, cfg)
    build_toc(b)
    build_intro(b, cfg, results)
    build_env_data(b, cfg, stats)
    build_principles(b, cfg, results)
    build_design(b, cfg, results)
    build_results(b, cfg, results, figure_paths, figure_captions)
    build_conclusion(b, cfg, results)
    build_appendix(b, cfg, code_files, base)

    out = resolve(cfg.get("output", "实验报告.docx"), base)
    out.parent.mkdir(parents=True, exist_ok=True)
    b.doc.save(str(out))
    return out, results, figure_paths, b


def verify(docx_path, results):
    d = Document(str(docx_path))
    text = "\n".join(p.text for p in d.paragraphs)
    all_text = text + "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    images = len(d.inline_shapes)
    print("[VERIFY] 文件:", docx_path)
    print("[VERIFY] 段落数:", len(d.paragraphs), "| 表格数:", len(d.tables), "| 图片数:", images)
    missing = []
    for model, info in results.items():
        if model not in all_text:
            missing.append("模型名:" + model)
        for k, v in info.get("metrics", {}).items():
            if isinstance(v, (int, float)) and fmt_metric(k, v) not in all_text:
                missing.append("%s.%s=%s" % (model, k, fmt_metric(k, v)))
    if missing:
        print("[VERIFY] 发现未出现在报告中的指标:", ", ".join(missing[:10]))
        return False
    print("[VERIFY] PASS 所有模型与指标数值均与 results.json 一致")
    return True


def main():
    ap = argparse.ArgumentParser(description="数据驱动生成机器学习课程实验报告")
    ap.add_argument("--config", help="配置文件路径 (JSON)")
    ap.add_argument("--results", help="results.json 路径")
    ap.add_argument("--stats", help="预处理统计 JSON 路径")
    ap.add_argument("--figures", nargs="*", help="图片文件或目录列表")
    ap.add_argument("--code", nargs="*", help="附录源码文件，支持 '标题|路径'")
    ap.add_argument("--author", help="署名，如 '计算机1班 张三 202300000001'")
    ap.add_argument("--title", help="报告标题")
    ap.add_argument("--course", help="课程名称")
    ap.add_argument("--subtitle", help="副标题")
    ap.add_argument("--output", help="输出 .docx 路径")
    ap.add_argument("--verify", action="store_true", help="生成后校验指标一致性")
    args = ap.parse_args()

    cfg, base = load_config(args)
    out, results, figs, builder = generate(cfg, base)
    print("[OK] backend=%s | 输出=%s | 模型=%d | 图=%d | 表=%d | 附录源码=%d" % (
        DOCX_BACKEND, out, len(results), len(figs), builder.table_no, builder.code_count))
    if args.verify:
        sys.exit(0 if verify(out, results) else 1)


if __name__ == "__main__":
    main()

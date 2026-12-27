# -*- coding: utf-8 -*-
"""生成三种格式的示例文档，便于首次启动即可体验阅读器全部功能。

运行：python make_samples.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "samples"
OUT.mkdir(parents=True, exist_ok=True)

TXT_SAMPLE = """第一章 走进数字阅读

数字阅读已经深刻改变了人们获取知识的方式。相比纸质书，电子文本便于检索、复制、批注与跨设备同步，尤其适合长篇资料、技术文档与学术文献的阅读。本阅读器围绕「专注、轻快、可追溯」三个目标设计，尽量把界面干扰降到最低，把注意力还给文字本身。

本章介绍阅读器的基本定位：它是一个完全本地运行的 Web 应用，所有文档与阅读数据都保存在本机，不上传云端，也不依赖外部大模型或网络接口。你可以放心地打开课程讲义、论文草稿或私人笔记。

第二章 核心功能

全文检索是长文阅读中最常用的能力。输入关键词后，系统会扫描整篇文档，列出所有命中位置及上下文片段；点击任意结果即可跳转到对应章节或 PDF 页码，并在正文中高亮显示当前匹配项。

目录大纲自动从文档结构中抽取：Markdown 依据标题层级生成，纯文本识别「第X章」「一、」「1.」等常见编号，PDF 则以页码与页首行生成导航。配合书签与笔记，可以形成一套完整的个人阅读索引。

第三章 阅读习惯与排版

长时间阅读需要舒适的排版。阅读器提供字号、行距、字体与三套配色主题（纸白、护眼、夜间），设置会按文档自动保存，下次打开时延续上次的状态。阅读进度、最后一次滚动位置与 PDF 页码同样持久化到本地 SQLite 数据库。

第四章 格式支持说明

纯文本 TXT 会自动识别 UTF-8、GB18030、GBK 等常见中文编码，避免打开旧文件时出现乱码。Markdown 文件支持标题、列表、引用、代码块、表格与行内格式，离线渲染且对原始文本做转义处理。PDF 文件按页提取文本，支持逐页翻阅与跨页搜索，适合论文与报告阅读。

第五章 小结

好的阅读工具不该喧宾夺主。打开一本书，调好字号与主题，随手记下想法，把进度留在原处——这就是「阅笺」希望提供的体验。
"""

MD_SAMPLE = """# Markdown 写作规范示例

这是一份用于演示 **阅笺** Markdown 渲染能力的示例文档。它支持常见的行内与块级语法，且所有内容均在本地离线渲染。

## 一、行内格式

可以使用 **加粗**、*斜体*、~~删除线~~ 以及 `行内代码` 来强调重点。也可以插入[外部链接](https://example.com)，链接会在新标签页打开。

## 二、标题层级

### 三级标题

用于细分小节。左侧「目录」面板会自动收集所有标题，点击即可平滑跳转。

#### 四级标题

更细粒度的说明，适合技术文档中的参数解释。

## 三、代码块

```python
def read_book(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()
```

代码块保留原始缩进与换行，适合粘贴程序片段或配置内容。

## 四、列表与引用

- 第一项：支持无序列表
- 第二项：支持 **粗体** 与 `代码`
- 第三项：条目之间自动排版

1. 有序列表第一项
2. 有序列表第二项

> 引用块适合收录原文摘录、重要提示或旁注。
> 多行引用会被合并为同一个块。

## 五、表格

| 格式 | 目录来源 | 分页方式 |
| --- | --- | --- |
| TXT | 章节编号识别 | 连续滚动 |
| Markdown | 标题层级 | 连续滚动 |
| PDF | 页码与页首行 | 逐页翻阅 |

## 六、分隔线

---

以上即为常用 Markdown 语法演示。你可以在左侧「笔记」面板为任意位置添加批注，或用「加书签」快速回溯。
"""

PDF_PAGES = [
    (
        "示例 PDF：数字图书馆建设刍议（第一页）",
        "摘要：随着馆藏资源数字化进程加快，图书馆服务正由借阅管理向知识发现转型。"
        "本文围绕文本资源的组织、检索与阅读体验三个方面展开讨论，并提出面向教学场景的轻量化实现思路。"
        "关键词：数字图书馆；全文检索；阅读器；本地化",
    ),
    (
        "一、资源组织与元数据",
        "数字资源的核心在于可检索性。对纯文本、Markdown 与 PDF 等常见格式建立统一解析入口，"
        "能够在不改动原始文件的前提下提取标题、页码与正文，从而形成目录大纲与全文索引。"
        "元数据层面应记录文件名称、格式、字数、页数与阅读进度，为后续个性化推荐与学习分析提供基础。",
    ),
    (
        "二、阅读体验与本地持久化",
        "阅读行为具有连续性。保存上次阅读位置、书签与笔记，可以显著降低重新进入的成本。"
        "将阅读数据保存在本地 SQLite 数据库中，既满足课程实验对数据库设计的要求，"
        "也避免了隐私外泄与网络依赖。实验表明，轻量化本地方案在响应速度和部署便捷性上优势明显。",
    ),
]


def make_pdf(path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    title_style = ParagraphStyle(
        "cn_title", fontName="STSong-Light", fontSize=17, leading=26, spaceAfter=14
    )
    body_style = ParagraphStyle(
        "cn_body", fontName="STSong-Light", fontSize=11.5, leading=22, firstLineIndent=23
    )
    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=24 * mm, rightMargin=24 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
    )
    story = []
    for i, (title, body) in enumerate(PDF_PAGES):
        if i:
            story.append(PageBreak())
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 8))
        story.append(Paragraph(body, body_style))
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            "说明：本页为自动生成的示例文本，用于验证 PDF 逐页提取、分页导航与跨页全文搜索功能。",
            body_style,
        ))
    doc.build(story)


def main():
    (OUT / "示例-数字阅读指南.txt").write_text(TXT_SAMPLE, encoding="utf-8")
    (OUT / "示例-Markdown写作规范.md").write_text(MD_SAMPLE, encoding="utf-8")
    make_pdf(OUT / "示例-PDF论文摘录.pdf")
    for p in sorted(OUT.iterdir()):
        print("生成:", p.name, p.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

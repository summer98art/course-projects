---
name: ml-lab-report-builder
description: Generates detailed Chinese Word (.docx) laboratory reports for machine learning and data analysis coursework from real experiment outputs (metrics JSON, preprocessing stats, figures, source code), with cover, table of contents, formatted tables, figure captions, metric analysis, and a source-code appendix. This skill should be used when the user asks to write, expand, format, regenerate, or add source code to a 课程实验报告 / 机器学习大作业 / 实验报告 / 数据分析报告, especially when results.json, figures, or experiment source files already exist on disk.
agent_created: true
---

# 课程实验报告生成器（机器学习 / 数据分析）

## Overview

将已跑完的机器学习或数据分析实验材料，转化为一份结构完整、数据真实、排版规范的中文 Word 实验报告。核心脚本 `scripts/build_report.py` 以实验输出为唯一数据来源，自动生成封面、目录、章节正文、指标对比表、图表与图题、源码附录，避免手工拼接导致的数字错漏与排版不一致。

## When to Use

- 用户要求「完成实验报告」「把报告写详细一些」「给报告附上源代码」「按真实姓名学号重生成报告」。
- 目录里已有 `results.json`、`preprocess_stats.json`、`figures/*.png` 和 `src/*.py`，需要产出 `.docx`。
- 用户要新写一份机器学习/数据分析类课程实验报告，需要先按规范组织章节与图表。

## Workflow

### Step 1: 盘点真实实验材料

先检查工作目录，确认以下输入是否齐备，不要凭空编造指标或图：

| 材料 | 典型路径 | 用途 |
|---|---|---|
| 指标结果 | `results/results.json` | 模型对比表、最优模型、结果分析 |
| 预处理统计 | `results/preprocess_stats.json` | 数据集规模、特征维度、缺失值处理 |
| 图表 | `figures/*.png` | 性能柱状图、学习曲线、ROC、混淆矩阵 |
| 源代码 | `src/*.py` | 附录 A 源代码 |
| 署名 | 用户提供 | 封面「姓名 / 学号 / 班级」 |

若 `results.json` 缺失或字段不符，先运行或补充实验脚本产出真实结果；若用户未提供署名，使用 `assets/report_config.example.json` 中的默认署名并在回复中说明，待用户给出真实信息后重生成。

**数据驱动铁律**：报告中出现的每一个准确率、AUC、训练耗时、样本数、特征维度，都必须来自 JSON 或实际日志。禁止手写估算值。

### Step 2: 准备配置文件

复制 `assets/report_config.example.json` 为 `report_config.json`，按实际路径填好 `title`、`author`、`results`、`stats`、`figures`、`code_files`、`output`。字段说明见 `references/config_schema.md`。

最小可用配置只需 `results` 和 `output`，其余会自动探测同级目录的常见路径。

### Step 3: 生成 Word 报告

```bash
python <skill_dir>/scripts/build_report.py --config report_config.json
```

也可不用配置文件，直接命令行指定：

```bash
python <skill_dir>/scripts/build_report.py \
  --results results/results.json \
  --stats results/preprocess_stats.json \
  --figures figures \
  --code src/preprocess.py src/train_models.py \
  --author "计算机1班 张三 202300000001" \
  --title "机器学习大作业" \
  --output "张三+202300000001+机器学习大作业.docx"
```

脚本依赖 `python-docx`（首次使用执行 `pip install python-docx`）。

### Step 4: 补充深度分析（按需）

脚本会基于真实指标自动生成「最优准确率模型」「最优 AUC 模型」「各模型逐项分析」「指标定义」等段落。若课程要求更高（如算法推导、超参数敏感性、统计显著性、误差样本分析），在生成后按 `references/report_structure.md` 的章节要点追加正文，或把补充段落写入配置的 `extra_sections` 中一并生成。

### Step 5: 验收交付

按 `references/formatting_checklist.md` 逐项核对：封面信息、目录、图表编号与引用、指标与 JSON 一致性、源码附录完整性、中文字体与行距、页码。用脚本校验生成结果：

```bash
python <skill_dir>/scripts/build_report.py --config report_config.json --verify
```

`--verify` 会重新读取输出 `.docx`，打印段落数、表格数、图片数、附录代码文件数，并核对表格中的关键指标是否与 `results.json` 一致。

最后用 `present_files` 交付 `.docx`（如用户要完整提交包，同时打包源码、数据、图表与报告）。

## 常见定制

- **扩充或替换源码附录**：修改 `code_files` 列表，按 `标题|相对路径` 形式指定，脚本会按 A.1、A.2… 自动编号。
- **修改署名**：命令行 `--author "班级 姓名 学号"` 或配置文件 `author`，脚本自动拆分姓名/学号/班级填入封面与文件名建议。
- **仅更新已有报告**：重新运行脚本覆盖 `--output` 指定文件即可，全部内容由数据重新生成，不残留旧内容。

## Resources

### scripts/
- `build_report.py` — 数据驱动的 Word 报告生成与验收脚本，支持配置文件与命令行两种模式。

### references/
- `report_structure.md` — 机器学习实验报告的标准章节、写作要点、篇幅分配与常见扣分点。
- `formatting_checklist.md` — 排版规范（字体、行距、图表编号、代码块、页眉页脚）与生成后验收清单。
- `config_schema.md` — 配置文件字段说明与完整示例。

### assets/
- `report_config.example.json` — 可直接复制修改的配置模板（以 UCI Adult 四模型对比为例）。

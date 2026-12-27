# ml-lab-report-builder · 课程实验报告生成器

适用于机器学习 / 数据分析课程实验的 WorkBuddy Skill：从真实实验输出（`results.json`、预处理统计、图表、源代码）自动生成结构完整、排版规范的中文 Word 报告，并校验报告中的指标数值与实验结果一致。

## 功能

- 数据驱动：所有准确率、F1、AUC、样本数等均来自 `results.json`，自动校验一致性
- 自动生成：封面、可更新页码的目录域、算法原理、指标对比表、训练耗时表、图表与图题、各模型排名与差距解读、结论、附录 A 源代码
- 支持配置文件与命令行两种用法，支持自定义署名、章节、图题与模型说明

## 安装为 WorkBuddy Skill

将整个 `ml-lab-report-builder/` 目录复制到以下任一位置：

- 用户级（所有项目可用）：`~/.workbuddy/skills/ml-lab-report-builder/`
- 项目级（随仓库共享）：`<项目根目录>/.workbuddy/skills/ml-lab-report-builder/`

重启 WorkBuddy 会话后，即可通过 `/ml-lab-report-builder` 或直接描述任务触发。

## 独立运行脚本

不依赖 WorkBuddy 也可直接生成报告：

```bash
pip install python-docx
python scripts/build_report.py --config report_config.json --verify
```

或用命令行参数：

```bash
python scripts/build_report.py \
  --results results/results.json \
  --stats results/preprocess_stats.json \
  --figures figures \
  --code "数据预处理|src/preprocess.py" "模型训练|src/train_models.py" \
  --author "计算机1班 张三 202300000001" \
  --title "机器学习大作业实验报告" \
  --output "实验报告.docx" \
  --verify
```

配置模板见 `assets/report_config.example.json`，字段说明见 `references/config_schema.md`。

## 目录结构

```
ml-lab-report-builder/
├── SKILL.md                       # Skill 元数据与工作流
├── scripts/build_report.py        # 报告生成与指标校验脚本
├── references/
│   ├── report_structure.md        # 章节写作规范
│   ├── formatting_checklist.md    # 排版规范与验收清单
│   └── config_schema.md           # 配置字段说明
└── assets/report_config.example.json
```

## 约定

`results.json` 以模型名为键，值为包含 `metrics` 字典的对象：

```json
{
  "SVM": {
    "metrics": {"accuracy": 0.8495, "precision": 0.7402, "recall": 0.5593, "f1": 0.6371, "roc_auc": 0.8886},
    "train_seconds": 12.34
  }
}
```

## License

MIT

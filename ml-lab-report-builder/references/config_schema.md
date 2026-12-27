# 配置文件字段说明

配置文件为 UTF-8 JSON，相对路径以**配置文件所在目录**为基准解析。

## 字段总览

| 字段 | 类型 | 说明 | 缺省行为 |
|---|---|---|---|
| `title` | string | 报告标题 | 「机器学习大作业实验报告」 |
| `course` | string | 课程名称 | 「机器学习课程实验」 |
| `subtitle` | string | 副标题 | 不显示 |
| `author` | string | 「班级 姓名 学号」，自动拆入封面 | 默认示例署名（务必替换） |
| `date` | string | 提交日期 | 当天日期 |
| `results` | string | `results.json` 路径，格式见下 | 自动探测 |
| `stats` | string | 预处理统计 JSON 路径 | 自动探测 |
| `figures` | array | 图片文件或目录列表 | 自动探测 `figures/` |
| `figure_captions` | object | 文件名 → 自定义图题 | 按内置映射或文件名生成 |
| `code_files` | array | 源码路径，支持 `"标题|路径"` 或对象 `{"title":..., "path":...}` | 若设 `code_dir` 则扫描该目录 |
| `code_dir` | string | 源码目录（备选） | 无 |
| `output` | string | 输出 `.docx` 路径 | `实验报告.docx` |
| `purpose` | array | 覆盖默认实验目的段落 | 内置通用 4 条 |
| `environment` | array | 覆盖默认实验环境条目 | 内置通用 2 条 |
| `dataset_desc` | string | 数据集与预处理描述 | 内置通用描述 |
| `algorithm_notes` | object | 模型名 → 自定义算法原理段落 | 内置常见算法说明 |
| `formulas` | array | 居中显示的公式字符串 | 无 |
| `steps` | array | 实验流程步骤 | 内置通用 5 步 |
| `extra_sections` | array | 追加章节，见下 | 无 |
| `conclusion` | string / array | 覆盖默认结论 | 自动生成 |

## `results.json` 约定格式

键为模型名称，值为指标字典；`train_seconds` 可选，其他字段会被保留在配置表中但可忽略：

```json
{
  "SVM": {
    "metrics": {
      "accuracy": 0.8495,
      "precision": 0.7402,
      "recall": 0.5593,
      "f1": 0.6371,
      "roc_auc": 0.8886
    },
    "train_seconds": 12.34
  },
  "随机森林": {
    "metrics": {
      "accuracy": 0.8626,
      "precision": 0.7623,
      "recall": 0.6079,
      "f1": 0.6764,
      "roc_auc": 0.9144
    },
    "train_seconds": 5.67
  }
}
```

指标键支持 `accuracy`、`precision`、`recall`、`f1`、`roc_auc`、`auc`、`mse`、`rmse`、`mae`、`r2`、`train_seconds`，未知键会按原名显示。

## `extra_sections` 示例

```json
"extra_sections": [
  {
    "title": "超参数敏感性分析",
    "level": 2,
    "paragraphs": ["在验证集上比较不同 C 与 gamma 组合……"],
    "bullets": ["C 增大时训练准确率上升，但验证集在 C=10 后出现下降。"]
  }
]
```

## 完整示例

见 `assets/report_config.example.json`。

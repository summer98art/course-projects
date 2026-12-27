# 课程项目集合

本仓库收录了 3 个完整项目，按子目录独立组织，每个目录都可单独运行。

| 目录 | 项目 | 技术栈 | 说明 |
|---|---|---|---|
| `smart-library-agent/` | 图书馆 Web 智能助手 | Flask + SQLite + 原生前端 | 数据库课程设计主项目：6 张表、11 类意图、7 个 API、聊天界面展示 SQL 与结果，含 VS Code 调试配置 |
| `text-reader/` | 阅笺 · 文本阅读器 | Flask + SQLite + 原生前端 + pypdf | 支持 TXT / Markdown / PDF，目录、全文搜索高亮、书签、笔记、进度记忆、多主题 |
| `ml-lab-report-builder/` | 课程实验报告生成器 Skill | WorkBuddy Skill + python-docx | 从真实实验结果自动生成中文 Word 报告并校验指标一致性 |

## 运行方式

各子目录均附带 `README.md` 与必要的依赖/调试配置：

```bash
cd <子目录>
pip install -r requirements.txt
python src/app.py          # Web 项目，浏览器打开 http://127.0.0.1:5000
```

## 说明

- 仓库为公开分享版本，示例署名已统一脱敏为占位信息，不含课程 PPT 与 Word 报告。
- SQLite 数据库文件已附带种子数据，可直接运行体验。

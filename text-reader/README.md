# 阅笺 · 文本阅读器（Web 前后端项目）

一个本地运行的 Web 文本阅读器，支持 **TXT / Markdown / PDF** 三种格式，提供目录导航、全文搜索高亮、书签、笔记、阅读进度记忆与多主题排版。所有文档与数据保存在本机，不依赖网络或外部大模型。

- 技术栈：前端 HTML + CSS + 原生 JS｜后端 Flask（RESTful API）｜存储 SQLite｜PDF 解析 pypdf
- 默认地址：http://127.0.0.1:5000

## 一、快速运行

### 方式 A：VS Code（推荐）

1. 用 VS Code 打开项目根目录 `text_reader`（含 `src/` 与 `README.md` 这一层）；
2. 集成终端执行 `pip install -r requirements.txt`；
3. 按 **F5** 启动（已配好 `.vscode/launch.json`，自动定位 `src/app.py`）；
4. 浏览器打开 **http://127.0.0.1:5000**。

### 方式 B：命令行

```bash
cd text_reader/src
pip install -r ../requirements.txt
python app.py
```

首次启动会自动导入 `samples/` 下的三份示例文档，打开即可体验全部功能。

## 二、功能一览

| 功能 | 说明 |
|---|---|
| 三格式解析 | TXT 自动识别 UTF-8 / GB18030 / GBK；Markdown 离线渲染；PDF 逐页提取文本 |
| 目录大纲 | TXT 识别章节编号、Markdown 提取标题层级、PDF 按页生成导航，点击跳转 |
| 全文搜索 | 后端扫描全文返回命中片段，前端高亮并支持上/下一条与结果跳转 |
| 阅读排版 | 字号、行距、无衬线/衬线字体、纸白/护眼/夜间三主题，按文档保存 |
| 进度记忆 | 滚动或翻页自动保存进度、滚动位置与 PDF 页码 |
| 书签与笔记 | 关联当前阅读位置，支持跳转与删除 |
| 文件导入 | 支持上传 `.txt` / `.md` / `.markdown` / `.pdf`，单文件上限 20 MB |
| 快捷键 | `Ctrl+F` 搜索、`Enter` 下一条、`Esc` 关闭、PDF 下 `←`/`→` 翻页 |

URL 参数：`?book=文档ID` 直接打开指定文档，`?theme=dark` 指定主题（如 `?book=2&theme=dark`）。

## 三、前后端架构

```
浏览器（index.html / style.css / app.js）
    │  fetch HTTP/JSON
    ▼
Flask 后端（app.py）── RESTful API
    │
    ├── reader/parser.py   ── TXT / Markdown / PDF 统一解析
    └── reader/storage.py  ── SQLite 持久化（书架/进度/书签/笔记）
```

### 后端 API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 前端首页 |
| GET | `/api/health` · `/api/stats` | 健康检查、统计 |
| GET | `/api/books` | 书架列表（含进度、书签数、笔记数） |
| POST | `/api/upload` | 上传文档 |
| POST | `/api/samples` | 导入示例文档 |
| GET / DELETE | `/api/books/<id>` | 读取文档内容/大纲/书签/笔记、删除文档 |
| POST | `/api/books/<id>/progress` | 保存阅读进度与位置 |
| POST | `/api/books/<id>/settings` | 保存阅读排版设置 |
| GET / POST | `/api/books/<id>/bookmarks` | 书签列表、新增 |
| DELETE | `/api/books/<id>/bookmarks/<bid>` | 删除书签 |
| GET / POST | `/api/books/<id>/notes` | 笔记列表、新增 |
| PUT / DELETE | `/api/books/<id>/notes/<nid>` | 修改、删除笔记 |
| GET | `/api/search?book_id=&q=` | 全文搜索（返回最多 100 条匹配） |

所有接口均开启 CORS。

## 四、数据库设计（SQLite：`src/data/reader.db`）

| 表 | 说明 | 关键字段 |
|---|---|---|
| `books` | 书架 | `id`, `title`, `filename`, `format`, `file_path`, `size`, `page_count`, `word_count`, `progress`, `last_position`, `last_page`, `reading_settings` |
| `bookmarks` | 书签 | `id`, `book_id`(FK), `label`, `position`, `page`, `created_at` |
| `notes` | 笔记 | `id`, `book_id`(FK), `position`, `page`, `content`, `created_at`, `updated_at` |

`bookmarks` 与 `notes` 通过 `book_id` 外键关联 `books`，并开启 `ON DELETE CASCADE` 级联删除；建立索引加速查询。SQL 均使用 `?` 占位符参数化传值。

## 五、目录结构

```
text_reader/
├── README.md                 本说明
├── requirements.txt          依赖清单
├── .vscode/                  VS Code 运行与调试配置
├── screenshots/              界面截图（浅色 TXT / 护眼 MD / 夜间 PDF）
└── src/
    ├── app.py                ★ Flask 后端入口
    ├── make_samples.py       示例文档生成脚本
    ├── reader/
    │   ├── parser.py         TXT / Markdown / PDF 解析与大纲提取
    │   └── storage.py        SQLite 持久化封装
    ├── static/
    │   ├── index.html        页面结构
    │   ├── style.css         三主题样式与排版
    │   └── app.js            交互逻辑与 fetch 调用
    ├── data/
    │   ├── books/            导入的文档文件
    │   └── reader.db         SQLite 数据库
    └── samples/              三格式示例文档
```

## 六、验收结果

端到端验证全部通过：基础路由 5/5、三格式解析与大纲 3/3、全文搜索 3/3、进度/书签/笔记持久化 7/7、文件上传 1/1，三种主题与 PDF 分页界面渲染正常。

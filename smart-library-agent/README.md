# 图书馆智能助手（数据库课程设计 · Web 前后端版）

一个**有前端、有后端**的完整 Web 项目：用户在浏览器用中文提问，前端通过 HTTP 请求后端 API，后端识别意图、生成参数化 SQL、查询 SQLite 数据库，再把结果以 JSON 返回前端渲染成可读回答。

- 汇报人：张三（202300000001）· 计算机1班
- 技术栈：前端 HTML + CSS + 原生 JS｜后端 Flask（RESTful API）｜数据库 SQLite

## 一、快速运行

### 方式 A：在 VS Code 中运行（推荐）

1. 用 VS Code 打开项目根目录 `smart_library_agent`（即包含 `src/` 和 `README.md` 的这一层）；
2. 选择 Python 解释器：按 `Ctrl+Shift+P` → 输入 `Python: Select Interpreter` → 选一个 Python 3 环境；
3. 打开集成终端（`Ctrl+~`），安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
4. **启动服务（二选一）**：
   - 按 `F5` 调试运行（已配好 `.vscode/launch.json`，会自动定位到 `src/app.py`）；
   - 或在终端手动执行：
     ```bash
     cd src
     python app.py
     ```
5. 浏览器打开 **http://127.0.0.1:5000** 即可使用聊天界面。

> 说明：数据库 `src/data/library.db` 已附带，无需重建。若想重建，在 `src` 目录执行 `python database/seed.py`。

### 方式 B：命令行直接运行

```bash
cd smart_library_agent/src
pip install -r ../requirements.txt   # 后端依赖（首次）
python app.py                        # 启动后端服务
```

然后浏览器打开 **http://127.0.0.1:5000** 即可使用聊天界面。

> 其余脚本：`python demo.py` 自动演示、`python cli.py` 命令行交互（备用入口）。

## 二、前后端架构

```
浏览器 ──HTTP/JSON──> Flask 后端 ──调用──> 智能体 ──SQL──> SQLite
 前端                   app.py          agent/           library.db
```

四层解耦：
- **表现层（前端）**：`static/index.html` + `style.css` + `app.js`，聊天界面，fetch 异步请求，渲染回答/SQL/数据表格；
- **接口层（后端）**：`app.py`，Flask 提供 RESTful API，`/api/ask` 接收问题返回 JSON，支持 CORS 跨域；
- **业务层（智能体）**：`agent/`，意图识别 → 槽位抽取 → SQL 模板 → 编排调用；
- **数据层**：`database/` + `data/library.db`，连接封装与 6 张数据表。

### 后端 API 一览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 前端首页 |
| GET | `/api/health` | 健康检查 |
| GET | `/api/capabilities` | 11 类能力清单 |
| POST | `/api/ask` | **核心问答**：`{"question": "..."}` → 意图/SQL/表格/回答 |
| GET | `/api/tables` | 数据库表结构 |
| GET | `/api/stats` | 各表行数统计 |

## 三、目录结构

```
smart_library_agent/
├── README.md                     本说明
├── screenshots/                  演示截图（含 Web 界面截图）
│   ├── web_home.png              浏览器首页
│   ├── web_ask_books.png         Web 问答：馆藏统计
│   ├── web_ask_top.png           Web 问答：热门图书（含 SQL 与表格）
│   ├── web_ask_overdue.png       Web 问答：逾期查询
│   ├── shot_code.png             代码调用截图
│   ├── shot_table_books.png      图书表截图
│   ├── shot_table_borrows.png    借阅表截图
│   └── shot_trend.png            借阅趋势图
└── src/
    ├── app.py                    ★ Flask 后端入口（Web 服务）
    ├── static/                   ★ 前端资源
    │   ├── index.html            页面结构
    │   ├── style.css             界面样式
    │   └── app.js                交互逻辑（fetch 调用后端）
    ├── database/
    │   ├── schema.sql            6 张表 + 索引 的建表语句
    │   ├── db.py                 连接/查询封装（统一数据库入口）
    │   ├── seed.py               模拟数据生成
    │   └── __init__.py
    ├── agent/
    │   ├── intent.py             意图识别 + 槽位抽取（11 类意图）
    │   ├── sql_templates.py      参数化 SQL 模板 + 表声明
    │   ├── agent.py              智能体主类（编排调用）
    │   └── __init__.py
    ├── data/
    │   └── library.db            SQLite 数据库文件
    ├── cli.py                    命令行交互入口（备用）
    ├── demo.py                   自动演示脚本
    └── make_screenshots.py       截图素材生成脚本
```

## 四、数据库表设计（6 张）

| 表名 | 中文含义 | 关键字段 | 外键关联 | 行数 |
|------|---------|---------|---------|------|
| categories | 图书分类 | category_id, category_name | — | 6 |
| books | 图书 | book_id, title, price, available | → categories | 21 |
| readers | 读者 | reader_id, dept, reader_type | — | 250 |
| borrows | 借阅记录 | borrow_id, due_date, status | → readers, books | 1075 |
| fines | 罚金记录 | fine_id, amount, paid | → borrows, readers | 45 |
| reviews | 图书评价 | rating, comment, review_date | → books, readers | 600 |

`borrows` 是核心事实表；表间通过主键/外键形成关联，并建立 6 个索引加速多表 JOIN 与分组查询。

## 五、11 类智能意图

| 意图 | 示例问题 | 调用的表 |
|------|---------|---------|
| 馆藏资源统计 | 馆藏有多少本书？ | books |
| 月度借阅趋势 | 月度借阅趋势 | borrows |
| 热门图书排行 | 借阅量前5的图书 | books, borrows, categories |
| 分类馆藏分析 | 各分类馆藏情况 | categories, books |
| 借阅之星排行 | 借阅最多的读者 | readers, borrows |
| 学院借阅分布 | 各学院借阅分布 | readers, borrows |
| 逾期未还查询 | 哪些图书逾期未还？ | borrows, books, readers, fines |
| 图书信息查询 | 查三体 | books, categories |
| 馆藏紧张预警 | 哪些书可借副本很少？ | books, categories |
| 图书口碑评分 | 评分最高的书 | reviews, books |
| 读者类型分布 | 读者类型分布 | readers |

## 六、代码中何处调用数据库表

完整调用链（含前端与后端）：

```
前端 app.js fetch('/api/ask') → app.py 的 /api/ask → agent.answer()
   → intent.py 意图识别 → sql_templates.py 选模板填参数 → db.query(sql, params) → SQLite
```

关键调用点：
1. **`static/app.js`**：`fetch('/api/ask')` —— 前端发起 HTTP 请求；
2. **`app.py`**：`/api/ask` 路由调用 `agent.answer()`，将结果 JSON 化返回；
3. **`agent/agent.py`**：`db.query(sql, params)` —— 真正触发数据库查询的地方；
4. **`agent/sql_templates.py`**：每个模板用 `tables` 字段声明所调用的表；
5. **`database/db.py`**：`query()` 是执行 SQL 的统一入口。

## 七、数据库语言（SQL）

项目使用标准 SQL + SQLite，覆盖课程核心语法：

- `CREATE TABLE` / `PRIMARY KEY` / `FOREIGN KEY` / `CREATE INDEX`：建表与约束
- `SELECT ... FROM`、多表 `JOIN`、`GROUP BY` 分组聚合、`ORDER BY` / `LIMIT` 排序取前 N
- `WHERE` / `HAVING`、`LIKE` 模糊匹配、`COALESCE` 空值处理
- `?` 占位符参数化传值：防止 SQL 注入，让同一模板支持多种问法

所有 SQL 都预先写在模板中，运行时只把抽取出的参数传入，兼顾语法覆盖与安全规范。

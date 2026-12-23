# 经销商数据 Agent · 学习与开发指南

> 新手请先选下面的课程。每一课都有自己的完整代码、架构图、启动命令、逐轮变量、断点、实验和检查方法。这一页在课程索引之后讲解原来的综合应用，以项目根目录为工作目录。

| 顺序 | 最小阅读范围 | 关键变化 |
|---|---|---|
| [从零开始的学习地图](../learning/README.md) | 按版本打开 VS Code | 每课独立依赖、独立入口 |
| [V1](../learning/v1_basic_agent/README.md) | main → agent → tools → store | 消息 → 决策 → 条件 → JSON |
| [V2](../learning/v2_mysql_agent/README.md) | 重点比较 store.find | 数据来源换成独立 MySQL，保留口径 |
| [V3](../learning/v3_text_to_sql_agent/README.md) | route → analysis_sql | 参数工具或受限 SQL 分析 |
| [V4](../learning/v4_rag_agent/README.md) | after_data → rag | 结构化数量与文档解释合并 |

## 学完后如何读综合版

| 教学版的位置 | 根目录 app 的对应实现 |
|---|---|
| main.py 中的 chat 与 memory.py | main.py 的 chat 和 memory.py |
| agent.py 的 State、build_graph 和各节点 | agent/state.py、agent/graph.py、agent/nodes.py |
| planner/demo.py 与 planner/context.py | agent/demo_planner.py、agent/context.py |
| planner/model.py、planner/prompts.py | llm/client.py、llm/prompts.py |
| tools.py、store.py | tools/dealer_query.py、database/ 下的数据仓库 |
| lab/ | scripts/mysql_instance.py、scripts/init_demo_db.py 和 database/ |
| analysis_sql/ | text_to_sql/ 与 tools/sql_query.py |
| rag/ | rag/、llm/embedding.py 与 tools/knowledge_query.py |
| web/index.html | static/index.html、app.js、style.css 与图表库 |

以下示例端口 8010、33317 和命令只对应综合版。各教学项目请使用相应课程的 README。

---

## Dealer Atlas 综合版 · 50 节技术参考

适用于 Python 基础较好、第一次做完整 AI 应用的读者。用同一套合成数据追踪一条问题从浏览器进入 Python、访问 MySQL、检索文档再返回页面的全过程。

**第一小时**　先按第 4、5 节启动。做第 6 节的断点实验，再运行示例 03 和 05。等你能解释为什么“那法国呢”保留品牌、清除城市，再继续读图和数据库。

[入门与安装](#start) · [模型](#llm) · [工作流](#agent) · [数据与分析](#sql) · [知识库](#rag) · [前端与测试](#web) · [迁移清单](#move)

<a id="start"></a>

## 第一部分　从能运行到能跟踪

### 01　项目背景

采集程序负责把经销商整理成快照，本项目只消费快照。用户对着聊天框查网点，程序从有结构的数据计算数量，再从业务文档解释口径。这里没有实时采集任务，也没有生产连接配置。库内所有名称、地址和数量均为教学样本。

### 02　能力与边界

| 试问 | 你应该看到 | 可以对照的代码 |
|---|---|---|
| 德国比亚迪多少家？ | 2 家，原始服务记录为 3 条 | `tools/dealer_query.py` |
| 只看柏林呢？ | 1 家 | `agent/context.py` |
| 那法国呢？ | 1 家，城市为空 | `memory.py` |
| 法国里昂比亚迪有多少家？ | 0 家，已知市场下无匹配 | `coverage_issue` |
| 德国丰田有多少家？ | 数据未覆盖，不能回答数量 | `agent/nodes.py` |
| 德国比亚迪售后占比 | 50%，需要 MySQL | `text_to_sql/schema.py` |
| 德国哪些城市同时拥有比亚迪和名爵？ | 柏林 | `tools/sql_query.py` |
| 未覆盖和零匹配有什么区别？ | 返回业务段落和出处 | `tools/knowledge_query.py` |
| 德国比亚迪多少家？统计口径是什么？ | 数量和可核对的说明 | `agent/graph.py` |

支持单个国家的当前快照。历史、销量、价格、市占率、跨国联表及预测超出范围。离线规则只识别一组常见问法，陌生条件可能触发澄清。结果页上的数字不可用作真实市场结论。

### 03　目录与架构

```mermaid
flowchart TD
  UI[浏览器 app/static] --> API[FastAPI chat]
  API --> S[Sessions 取上一轮参数]
  S --> U[understand 规划]
  U --> V[validate 合并条件并校验]
  V -->|条件不足或超出范围| E[返回答复]
  V -->|参数或分析| D[query_data]
  D --> T[Python 工具或受限 SQL]
  T --> DB[(教学 MySQL 或 V1 JSON)]
  DB -->|数据即可回答| E
  DB -->|还需解释| K[knowledge]
  V -->|纯知识| K
  K --> Q[(Qdrant)]
  Q --> A[摘录原文或模型归纳]
  A --> E
  E --> M[按需更新条件]
  M --> UI
```

进入项目后重点看 `app/`。API 和会话在根层，`agent/` 编排，`llm/` 对外发请求，`tools/` 执行业务，`database/` 读快照，`text_to_sql/` 约束分析，`rag/` 处理文档和检索，`static/` 渲染答复。外部的 `knowledge/` 放原文，`data/` 放合成 JSON 与题集，`scripts/` 管理教学环境。索引与实例凭证不进源代码目录。

### 04　Windows 安装

推荐 Windows x64、Python 3.11、MySQL Community Server 8.0。以下命令在 PowerShell 中执行。VS Code 直接打开包含 pyproject.toml 的文件夹，用 Python 扩展选择 `.venv\Scripts\python.exe`。PyCharm 也可选择该解释器。命令使用 `python -m` 让解释器从项目根目录导入 app，避免直接执行子文件导致找不到包。

1. 在终端检查 `uv --version` 和 `Get-Command mysqld`。若没有 uv，可按 [uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/) 安装，或使用 `winget install --id=astral-sh.uv -e`，安装后重开终端。
2. 若找不到 mysqld，下载 [MySQL Community Server 8.0](https://dev.mysql.com/downloads/mysql/8.0.html) 的 Windows x64 ZIP，解压到自己选择的路径。例如目录下有 D:\tools\mysql8\bin\mysqld.exe，则执行下面的 PATH 设置。仅安装 Workbench 或 mysql.exe 客户端不足以创建实例。缺少运行库时安装微软的 Visual C++ x64 Redistributable。
3. MySQL 程序目录可复用。项目实例使用专属端口和数据目录，参阅 [MySQL Windows 多实例说明](https://dev.mysql.com/doc/refman/8.0/en/multiple-windows-servers.html)。无需注册服务、修改系统 my.ini 或启动 Docker。

```powershell
# 仅当新电脑找不到 mysqld 时，按真实解压目录调整
$env:Path = "D:\tools\mysql8\bin;$env:Path"
mysqld --no-defaults --version

# 改成你存放项目的实际路径
Set-Location D:\pycharmproject\dealer_data_agent
uv python install 3.11
uv sync --locked --python 3.11
```

uv 管理 Python、.venv 和依赖。pyproject.toml 写直接依赖，uv.lock 锁住解析出的版本。首次安装需要下载包。公司网络若使用内部证书，先确认 Windows 已信任相应证书，再尝试 `uv sync --system-certs --locked --python 3.11`。不关闭 TLS 验证。

### 05　第一次启动与日常启停

```powershell
uv run --locked python -m scripts.mysql_instance start
uv run --locked python -m scripts.init_demo_db
uv run --locked python -m scripts.build_index
uv run --locked python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

进入 [聊天页](http://127.0.0.1:8010/) 或 [Swagger UI](http://127.0.0.1:8010/docs)。检查 [配置状态](http://127.0.0.1:8010/api/status)，默认应看到 mysql、demo、hash。Web 服务启动时会自动建立缺失的索引。命令行建索引需要在 Web 服务关闭时进行。

| 命令末尾 | 实际操作 |
|---|---|
| `scripts.mysql_instance config --port 33318` | 可选，仅初次配置时选择其他空闲端口，写入随机凭据 |
| `scripts.mysql_instance start` | 默认 33317，绑定 127.0.0.1，仅用项目数据目录 |
| `scripts.mysql_instance status` | 连接后验证 @@datadir、@@pid_file，只检查当前项目实例 |
| `scripts.init_demo_db` | 创建学习与测试表，刷新教学视图，已有快照跳过数据插入 |
| `scripts.mysql_instance stop` | 验证目录后请求正常关闭教学实例 |

上表各命令前加 `uv run --locked python -m`。每天启动先看 status；已运行则略过 start。关闭先对 Uvicorn 终端按 Ctrl+C，再运行 stop。用单个进程运行服务，避免同时打开同一 Qdrant 文件目录。

`.local/instance.json` 保存本机随机口令；`.local/mysql/` 放数据文件；`.local/mysql.log` 是日志；`.local/mysql.pid` 是进程标识。首启 bootstrap.sql 只短暂存在，准备好账号后移除。不要上传或发给他人。管理命令才使用管理员，Web 数据读取使用 dealer_reader。不要把 `.local` 指向其他目录。

只学 V1 时，可在新终端先设置 `$env:DATA_SOURCE="json"` 再启动 Web，不依赖 MySQL。新终端没有此设置时恢复默认。JSON 包含德法西三地，MySQL 还增加了意大利样本。

### 06　源码阅读顺序与断点

在 VS Code 选择项目虚拟环境。先停掉现有 Web 服务，在“运行和调试”中用 Python Debugger 运行模块 uvicorn，参数 `app.main:app --host 127.0.0.1 --port 8010`。也可直接调试 examples 中的独立模块。

1. [main.py](../app/main.py) 从 chat 开始。在 `ainvoke` 前看 inputs，首轮 previous 为空。
2. [graph.py](../app/agent/graph.py) 通读 build_agent，看四个节点和两条条件边。
3. [nodes.py](../app/agent/nodes.py) 在 understand、validate 停下，看 decision 和 plan 的差异。
4. [dealer_query.py](../app/tools/dealer_query.py) 在 count_dealers 观察同一键下存了两条服务记录。
5. 回到 chat，观察写入 sessions.queries 的内容。追问“只看柏林呢”，单步进入 [merge_context](../app/agent/context.py)。
6. 最后看 [app.js](../app/static/app.js) 的 ask 和 render。浏览器 F12 → Network → Fetch/XHR → chat，可以看到实际往返的 JSON。

<a id="llm"></a>

## 第二部分　从一次 HTTP 调用到工具参数

### 07　LLM、Token 与上下文

LLM 根据已有内容预测后续 token。token 是分词器的单位，可以是一个词的一部分或多个字符。上下文窗口容纳系统指令、工具描述、用户问题、检索资料和输出。把整张经销商表塞给模型会占用大量上下文，且难以保证计算准确。这个项目传递结构化条件，由程序执行聚合。

### 08　API Key、Base URL、模型名

在项目根目录初次创建 .env。已有配置时手动编辑需要的键，保留其他内容。

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

```dotenv
DATA_SOURCE=mysql
AGENT_MODE=qwen
QWEN_API_URL=https://your-gateway.example/v1
QWEN_API_KEY=填入个人授权密钥
QWEN_DEFAULT_MODEL=aiyy-dashscope/qwen-plus
QWEN_PLAN_FORMAT=tool
EMBEDDING_MODE=hash
LEARNING_MODE=true
```

域名为示例，用自己的授权网关替换。Base URL 指定服务入口，Key 用于请求认证，模型名是网关用来选择模型的标识。程序在基础地址后追加 /chat/completions，是否需要 /v1 取决于网关。不要重复填写完整接口。密钥仅放在本机，优先使用 HTTPS。环境变量优先于 .env，修改后重启。

### 09　兼容协议与 HTTPX

[client.py](../app/llm/client.py) 通过 HTTPX AsyncClient 复用连接。请求设置 Authorization 请求头和 JSON 体，取 choices 数组中第一条 message。兼容协议描述报文格式，具体推理服务由网关配置决定。运行 `uv run --locked python -m examples.01_call_llm`，默认使用 MockTransport 拦截请求，在本机模拟响应。启用 qwen 后会实际发送问题，可能产生费用。

### 10　消息角色

system 指定任务和约束。user 包含当前问题与上一轮的参数。assistant 是模型返回的文字或工具调用请求。通用工具循环常把执行结果作为 tool 消息再次发回模型。本项目的数据查询工具执行完可直接展示确定性结果，因此没有把原始网点表再次发回模型。

### 11　Prompt Engineering

阅读 [prompts.py](../app/llm/prompts.py)，按角色、可用动作、参数、追问规则和能力边界拆成五段。比如“那法国呢”应返回 refine 加 country_code=FR。如果让模型把全部参数都填上，缺省值就可能意外覆盖旧城市或服务类型。练习时先写一个预期 Decision，再看模拟或真实响应中哪里不一致。

### 12　采样参数与预算

temperature 调低有助于减少格式变化，但不能保证同一输入永远产生相同输出。max_tokens 限制输出长度。这个项目对结构化任务使用 0 和 900。若报文被截断，先看网关返回格式和长度限制。模型输出仍须经过校验。

### 13　Pydantic 与 JSON Schema

[schemas.py](../app/schemas.py) 定义外部请求、规划结果、执行计划和返回值。Pydantic 把字典或 JSON 校验成带类型的对象。model_json_schema 描述允许的字段和取值，model_validate_json 负责在本地实际验证。QueryPatch 可以不完整，Plan 必须有 action，国家和品牌等业务前提由 missing_condition 检查。

```json
{"intent":"new","changes":{"action":"count","country_code":"DE","brands":["BYD"]}}
```

运行示例 02。试着把 count 改成不存在的动作，观察校验器如何指出具体字段。

### 14　Function Calling

看示例 03。请求里 tools 描述 submit_query_plan 的参数，tool_choice 限定规划器要调用的函数名。模型返回 tool_calls，其中 arguments 通常仍是 JSON 字符串。parse_reply 检查调用个数、名称和参数，随后由程序路由到实际工具。规划器没有获得数据库连接。网关若只支持聊天文本，可设置 QWEN_PLAN_FORMAT=json，两种格式都走同一数据校验。

<a id="agent"></a>

## 第三部分　理解 Agent 的控制流

### 15　什么是 Agent

可以把一次数据任务拆成观察问题、选择动作、执行工具、根据结果继续或结束。模型只在需要语言理解或生成时参与。离线模式用 Python 规则代替模型决策，便于断点观察。线上模式用 Qwen 进行结构化规划。两种模式共用同一组工具和工作流。

### 16　Agent 与 Workflow

Workflow 是预先定义好的执行路径，Agent 可以在约束下动态选择动作。当前实现是带模型决策的有限工作流，哪些工具可选、什么时候结束、最多尝试几次都由程序控制。查询数据的任务边界明确，适合用这种方式学习。

### 17　ReAct 的思想

ReAct 把决定动作、调用工具、观察结果串成循环。例如生成分析语句，校验器发现字段不合规，把提示交给生成器，再次验证。这里在 SQL 生成器中使用了有限反馈，没有实现一个可以任意尝试工具的通用 ReAct 循环。调试面板记录实际动作与反馈，不依赖模型内部的推理文本。

### 18　LangChain、LangGraph 和模型接口

LangChain 提供模型、工具与 Agent 相关抽象。LangGraph 提供有状态的图执行。本项目直接用 HTTPX 对接兼容网关，使用 LangGraph 负责流程。阅读代码时先在 [graph.py](../app/agent/graph.py) 找到图的入口，再进入各节点。无需启动 LangGraph Studio、LangSmith 或另外申请观测服务密钥。

### 19　State、Node、Edge

运行示例 04。State 是节点之间共享的字段集合，例如 message、decision、plan、reply。Node 就是读取状态、返回部分更新的 Python 函数。普通 Edge 表示固定顺序。Conditional Edge 读取状态决定下一站。START 与 END 是起止标记，compile 产生可执行图。示例用 stream 看更新，接口用 ainvoke 等最终结果。

### 20　逐节点跟踪一条混合任务

输入“德国比亚迪有多少家？统计口径是什么？”。

| 节点 | 实际变化 |
|---|---|
| understand | 得到 new，action=count，knowledge=true |
| validate | 归一化 DE、BYD，确认覆盖，route=hybrid |
| query_data | 读取三条服务记录，去重得到两家，写入 reply 和 next_context |
| after_query | 数据成功，因混合需求转入 knowledge |
| knowledge | 检索统计口径，将证据和说明加入同一 reply |
| chat | 写入会话，保留数量、引用及本轮耗时 |

在浏览器点引用展开原文。再问“那法国呢”，本轮只改变国家，上一轮的知识请求不会被永久继承。

### 21　谁做路由

模型或 demo_planner 识别语义，决定 action 和是否要解释。程序检查缺失条件与覆盖，再由 [router.py](../app/agent/router.py) 选路径。count、list、compare、coverage 使用参数工具；top、both、gap、rate 使用受限分析；纯规则问题走 knowledge；数据加解释标为 hybrid。缺少条件用 clarification，数据空白用 uncovered，范围外用 unsupported。业务边界不交给模型随意扩大。

### 22　会话与上下文工程

[Sessions](../app/memory.py) 在服务进程内用有序字典保存最近 256 个会话。浏览器只保存当前 session_id。应用退出、页面刷新、新建对话或旧会话被淘汰，都可能让用户开始新会话。它不是持久化聊天历史，也没有登录鉴权。不要暴露给公共网络。上下文工程要解决每轮究竟传哪些信息。这里传前一轮查询参数，避免把所有聊天和网点明细发给模型。

### 23　追问、覆盖和清空

运行示例 05。重点观察 `model_dump(exclude_unset=True)`，它能区分根本没传 city 与明确传入 city=null。

| 问题 | 本轮变化 | 合并后 |
|---|---|---|
| 德国比亚迪多少家 | count、DE、BYD | 德国比亚迪全市场 |
| 只看柏林呢 | city=柏林 | 德国柏林的比亚迪 |
| 那法国呢 | country_code=FR | 法国比亚迪，旧城市清除 |
| 只看巴黎 | city=巴黎 | 法国巴黎的比亚迪 |
| 不限城市 | city=null | 法国比亚迪全市场 |

追问的核心是保存、取回、合并。单独调用一次模型通常不会自动得到历史查询条件。澄清时可以保存不完整的 QueryPatch，纯知识问题不会覆盖上一轮数据条件。

### 24　Harness 与 Deep Agents

Harness 可理解为模型周围的运行机制，包括工具注册、上下文、状态、权限、执行预算与错误反馈。这里能看到以上机制的基础实现。create_agent 提供通用的模型与工具调用循环，create_deep_agent 进一步提供任务规划、文件操作及子任务等能力。Middleware 是在模型或工具调用前后插入处理逻辑的扩展点，SubAgent 可以带独立上下文处理子任务。当前代码没有调用这两种工厂。学习扩展时先尝试给每次工具调用增加耗时统计，再评估是否需要更复杂的框架。

<a id="sql"></a>

## 第四部分　从 JSON 走到 MySQL

### 25　数据模型与迁移思路

[models.py](../app/database/models.py) 定义三张表。data_snapshots 标记版本与日期，data_coverage 记录该批次实际覆盖的国家品牌，dealer_outlets 一行代表一个网点的一种服务。dealer_outlets_view 按物理网点聚合，has_service 与 has_sales 表示该店是否有相应服务。查询永远限定已加载快照。

[init_demo_db.py](../scripts/init_demo_db.py) 先读取 demo_dealers.json，保留德国、法国、西班牙边界样本，再用固定种子 2026 为意大利生成 180 家门店。当前两个独立库各 238 行服务记录，对应 192 家物理网点。新电脑用锁定的 Python 3.11 和相同脚本重建，不要复制数据库引擎文件。

### 26　SQLAlchemy、Engine、连接与 Session

PyMySQL 实现 MySQL 通信。SQLAlchemy 的 Engine 管理连接与连接池。项目选 Core，用 Table、select、where 生成表达式，在 `with engine.connect()` 中借出连接，退出时归还。写入样本使用 engine.begin 管理事务。ORM Session 适合跟踪映射对象的变更，本项目没有这层。聊天 Session 是另一件事，指连续对话所需的临时状态。

[instance.py](../app/database/instance.py) 固定 127.0.0.1，并验证数据目录、PID 文件和教学库名。应用没有自由填写任意生产 DSN 的入口。MySQL 是本地运行的另一个进程，API 启动不等于 MySQL 启动。

### 27　参数查询

运行示例 06。SQL 仓库通过受控列和参数筛选记录，程序使用 (country_code, brand, outlet_id) 作为键分组。DE-BYD-001 同时出现 sales 与 service，DE-BYD-002 只有 sales。全部类型为两家，服务网点为一家。count 返回总数，list 仅展示前 50 家。小样本用 Python 聚合更容易与 JSON 比较；规模扩大后可把聚合和分页下推到数据库。

### 28　受限 Text-to-SQL

运行示例 07。demo 直接渲染模板。qwen 先提交结构化动作，再生成候选 SQL。程序对比允许的语法结构，通过后执行重新构造的标准语句。该版本演示从自然语言到 SQL 的受限链路，任意即席分析不在开放范围。

| 动作 | 聚合思路 | 注意事项 |
|---|---|---|
| top | 按 city 分组，COUNT 后降序 | 限 1 至 50，平局按城市排序 |
| both | 按城市分组，HAVING COUNT(DISTINCT brand)=2 | 必须给出两个不同品牌 |
| gap | 分别 SUM 两个品牌的标记后相减 | 顺序改变时差值反号 |
| rate | AVG(has_service) 乘 100 | 空集合时不报告比例 |

### 29　Schema Linking 与示例提示

把“售后覆盖”关联到 has_service，把“经销商”关联到物理去重视图，就是问题与数据结构之间的映射。模型只需要知道 scoped_outlets 这张逻辑表。后端用 WITH 创建它，绑定快照、国家、允许的品牌、城市和服务类型。Few-shot 是在请求中提供少量示范帮助模型选择结构，这里使用四个明确的参考模式。执行记录中的 :country 等是参数占位符，实际值看查询计划。

### 30　SQLGlot 与 AST

语法树把 SQL 解析成 SELECT、列、表达式、表、分组和排序等节点。只检查语句是不是以 SELECT 开头无法确认它读取了什么。[validator.py](../app/text_to_sql/validator.py) 先限制长度、注释、额外语句等，再解析 MySQL 语法并与目标动作的完整参考树比较。即使一个语句在语义上等价，只要结构不匹配也会被拒绝。这是教学版本主动接受的限制。

### 31　权限、超时与自动修正

应用账号只对两个教学库有 SELECT 权限，连接后还设置只读事务与 3 秒 SELECT 执行限制。分析工具同时限制返回行数。模型生成的候选如果是 SELECT 但未通过结构校验，最多再纠正两次。非 SELECT 直接终止。数据库执行失败给用户简短提示，底层异常不传回模型。可在 [test_text_to_sql.py](../tests/test_text_to_sql.py) 里观察第一次失败、第二次成功的模拟过程。

<a id="rag"></a>

## 第五部分　从检索到有出处的回答

### 32　为什么需要 RAG

“柏林有几家网点”要按快照计数。“一个门店同时销售和售后算几家”要找统计规则。RAG 是先找到材料、把材料放入模型上下文、再生成回答的方法。它适合解释定义、口径、数据限制。实际数量仍由查询工具负责。

### 33　RAG 与向量数据库

RAG 是流程，向量数据库是可选的检索组件。文档少时也能用关键词搜索。Qdrant 存储向量和文档元数据并返回相近片段。没有生成模型时，当前 demo 模式会直接展示首条原文，便于观察检索效果。只有开启聊天模型后才会基于证据生成说明。

### 34　Embedding 怎么选

[embedding.py](../app/llm/embedding.py) 提供三个模式。入库与查询必须使用同一种编码器。

| EMBEDDING_MODE | 原理 | 何时选 |
|---|---|---|
| hash | 相邻两个字符映射到 2048 维的计数向量 | 无下载、先看代码。词面不同的同义句可能漏检 |
| local | Sentence Transformers 加载中文 BGE | 需要本地语义检索，首次会下载模型 |
| api | HTTPX 请求兼容 /embeddings 接口 | 已有独立向量服务，允许发送文档内容和问题 |

选 local 前先停止 Web 服务。设置 .env 的 EMBEDDING_MODE=local，默认权重为 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)。若已下载到本地也可将 EMBEDDING_MODEL 设为目录。安装可选依赖需要额外磁盘空间和网络。之后每次 uv run 都要带 --extra local，避免 uv 同步时移除可选依赖。

```powershell
uv sync --locked --extra local --python 3.11
uv run --locked --extra local python -m scripts.build_index
uv run --locked --extra local python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

选择 api 时分别设置 EMBEDDING_URL、EMBEDDING_KEY、EMBEDDING_MODEL。程序自动追加 /embeddings。聊天模型名不能直接当作向量模型名。只有授权允许外发的知识才可提交给外部接口。local 与 api 都需要单独验证，默认离线测试不覆盖真实供应商或下载的权重。

### 35　向量与余弦相似度

向量是一串数，两个向量的点积除以各自长度的乘积得到余弦相似度。假设问句向量为 (1, 0)，文档 A 为 (1, 1)，文档 B 为 (0, 1)。问句和 A 的余弦约 0.707，和 B 为 0，所以先检查 A。运行示例 08 对比“网点数量如何去重”“经销商网点去重规则”“今日天气”。相似分数不能解读为答案正确的概率。

### 36　文档切分与元数据

[loader.py](../app/rag/loader.py) 只读取 knowledge 目录的 Markdown。一级标题标识文档，二级标题开始实际内容。每节最多取 320 个字符，长段之间重叠 40 个字符。这个长度按字符而非 token 计算。片段包含原文件名、标题、正文和 chunk_id，便于追溯。新增文档示例：

```markdown
# 经销商业务
## 一个品牌有多个服务类型时怎么统计
对同一物理网点去重，销售与售后可以同时存在。
```

### 37　Qdrant 索引

[retriever.py](../app/rag/retriever.py) 把标题和正文一起编码，每条记录包含 id、vector 和 payload。向量索引在 .local/qdrant，测试使用内存。文件内容、编码模式、模型标识或服务地址变化时生成新的集合名，重启服务加载。脚本检查到同版本且条数一致就复用。不要同时启动两个占用相同目录的进程。迁移时在目的机器重建索引即可。

### 38　Top K 和召回

运行示例 09 观察前三条。k 太小可能漏掉依据，太大会混入不相关的规则。程序还设有最低相似度，hash 取 0.09，其他模式初始值为 0.48。这些是教学起点，实际值需要用新问题、不同模型重新校准。没有文档时给出证据不足提示。调试时先检查切分，再看分数，最后检查模型组织语言的效果。

### 39　如何核对引用

运行示例 10。后端从检索结果构造来源，返回原文和片段定位。模型只能看到问题和取得的证据，用它生成说明。展开网页上的来源后，逐句核对答案是否被证据支持。citation_text 只证明引用文本存在，不能证明生成的每一句话都正确。

### 40　混合任务

用户问“德国比亚迪有多少家？统计口径是什么？”时，程序会将解释子句单独用于检索，减少国家和品牌对搜索的干扰。查询成功后，把工具的数值与知识说明拼接起来。若数据未覆盖则提前结束。练习时对比纯知识问题与同一会话的混合问题，看哪些状态被保留，哪些只是本轮临时字段。

<a id="web"></a>

## 第六部分　页面、调试与验证

### 41　FastAPI 和 Uvicorn

Uvicorn 在 8010 端口监听 HTTP 请求，FastAPI 定义 URL 如何映射到 Python 函数并做请求校验。app.main:app 左边是 Python 模块，右边是模块内的应用对象。lifespan 是启动和关闭资源的上下文，在这里初始化仓库、HTTP 客户端、向量索引、会话和工作流。

### 42　前端为什么只需要一个网址

访问根路径时，home 返回 index.html。浏览器根据页面标签再请求 /static/style.css、/static/vendor/echarts.min.js 和 /static/app.js。静态文件和接口同源，页面无须另启前端开发服务器。前端图表库已随项目提供并附许可证。仅浏览器自动化测试需要 Node.js。

### 43　Fetch 与会话

打开 [app.js](../app/static/app.js) 的 ask。提交表单后按钮暂时不可用，避免一条消息发送两次。fetch 发出 POST；await 等响应；render 绘制文本、表格和图表；trace 展示执行节点。界面用 textContent 插入内容。点击“新建对话”会清空当前页面并把 sessionId 置空。

### 44　不打开页面也能测接口

在服务启动后的另一个 PowerShell 终端执行下列命令。第一轮 session_id 为空，第二轮带回服务返回的 UUID。中文显式编码成 UTF-8，便于兼容 Windows PowerShell。

```powershell
$url = "http://127.0.0.1:8010/api/chat"
$body = @{message="德国比亚迪有多少家？"} | ConvertTo-Json
$first = Invoke-RestMethod -Method Post -Uri $url -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
$first | ConvertTo-Json -Depth 8
$body = @{message="只看柏林呢？";session_id=$first.session_id} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri $url -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

HTTP 200 只代表请求得到业务答复。还要检查 status 是 ok、clarification、uncovered 还是 unsupported。响应的 count 是数量，table 是表格，sources 是引用，steps 是可观察的步骤。

### 45　会话隔离

开两个浏览器标签页。第一个询问德国比亚迪，第二个直接问“那法国呢”。第二个没有前一轮条件，应该要求澄清。日志中不用记录完整的密钥、数据库账号或历史消息。应用重启后旧 ID 返回 404，新建会话即可。并发复用同一 ID 时可能收到 409。

### 46　学习面板

点击城市排名示例，展开“查看 SQL”，对照 plan 中的动作、国家和 limit。表格保留精确数字，短的数值表加柱状图，较长的明细只显示表格。窄屏下执行记录在输入框后。LEARNING_MODE=false 隐藏步骤、查询计划和 SQL。公开部署另需身份认证、权限、审计及并发管理。

### 47　测试方法

```powershell
uv run --locked python -m pytest -q
$env:DEALER_TEST_MYSQL="1"
uv run --locked python -m pytest -q
uv run --locked python -m scripts.evaluate
```

默认 pytest 只测离线路径，设置 DEALER_TEST_MYSQL 后包含 dealer_test 集成测试。test_readability.py 遍历自编 Python 的语法树，检查模块、类、函数说明及 30 行限制。test_agent.py 用 MockTransport 模拟网关，test_text_to_sql.py 模拟模型纠错。不会用真实密钥测试。

可选浏览器检查需要已启动的默认 MySQL 模式页面、Chrome、Node.js 与 npm。执行 `npm.cmd install --prefix .local/frontend --ignore-scripts --no-audit --no-fund playwright-core@1.56.1`，再执行 `node tests/browser.cjs`。测试启动全新无头浏览器，在四种宽度下检查键盘焦点、图表、重置、引用、错误提示和横向溢出。

### 48　评估结果怎么读

[data/evaluation.json](../data/evaluation.json) 为每题写明预期路由，部分题附条件、数值、表格或来源。scripts.evaluate 默认使用 dealer_test、demo 和 hash，每题独立会话。route 是路径命中，parameters 是标注字段全部相等，count 是数值相等，rows 比较完整有序表，sql_completed 检查是否成功生成与执行，hit@3 检查前三个文档是否命中目标文件。中位延迟包含本地 HTTP 测试客户端调用过程。

当次离线回归的路由为 53/53，标注参数 27/27，计数 28/28，SQL 结果表 8/8，知识文件命中 14/14。这是开发时已知题目的回归结果。要评估泛化能力，另收集未参与规则调试的提问。要测试实际模型，可在确认授权与费用后使用 `uv run --locked python -m scripts.evaluate --configured`，显式读取当前模型配置。

### 49　常见问题

| 现象 | 排查方法 |
|---|---|
| 找不到 mysqld | 检查 bin 目录与 PATH，确认 mysqld --no-defaults --version 能运行 |
| 端口占用 | 不关闭其他 MySQL。首次配置可选 33318 等独立端口，已有配置时先确认本项目实例已停，再仅修改 instance.json 的 port |
| PID 文件存在 | 先执行 status 查看是否仍在运行，查看 .local/mysql.log 与进程信息，不要盲目删 PID 或结束别的服务 |
| 无法读取表 | 先 start 再 init_demo_db，确认当前目录正确。不要用生产库连接串代替 |
| 建索引时目录被占用 | 停掉正在使用这个项目的 Web 进程，避免多个 worker 打开同一路径 |
| UnicodeDecodeError | 使用 UTF-8 保存代码和文档，当前 PowerShell 执行 `$env:PYTHONUTF8="1"` 再启动 |
| 模型 401 或 404 | 核对密钥授权、网关根地址、模型名，避免多写或漏写 /v1 |
| 502 或参数格式不符 | 检查 tool_choice 支持情况，尝试 QWEN_PLAN_FORMAT=json。模型自行生成的字段可能不符合约束 |
| 只有原文，没有生成式总结 | 当前可能是 demo。检查 /api/status 的 mode 和 embedding 分别是什么 |
| 排名和比例不可用 | 查看 source 是否为 mysql，V1 JSON 只提供普通查询 |
| 新终端变量不生效 | 在各终端重新设置或写入项目 .env，服务需重启 |

### 50　四周练习和面试自查

| 时间 | 独立练习 | 验收方式 |
|---|---|---|
| 第 1 周 | 跑 01–05，画出一次查询的函数调用关系 | 不看代码解释工具参数和会话记忆的区别 |
| 第 2 周 | 跑 06，增加一个类型筛选用例 | 对比两种数据源的物理网点数 |
| 第 3 周 | 跑 07，给 top 加一个非法输入测试 | 解释为什么只允许 SELECT 仍然不够 |
| 第 4 周 | 跑 08–10，增加一篇业务规则和五个陌生问法 | 比较检索分数、引用出处和答案是否一致 |

面试时用一个具体案例讲清楚选择。为什么去重视图和参数查询能共享口径？为什么未覆盖不能答零？切换国家为什么要清除城市？混合问答里哪些内容来自数据库，哪些来自文档？能否拿出一次失败样本与修复前后的指标？明确区分已测路径、模拟网关与需要另行联调的真实服务。

<a id="move"></a>

## 迁移到另一台 Windows 电脑

1. 只搬源码、知识文档、合成数据、依赖声明和锁文件。不要复制 .local、.venv、.env、__pycache__、.pytest_cache。项目不需要原电脑 D 盘路径。
2. 新电脑安装 uv、MySQL 8 服务端程序与必要运行库。解压后从项目根目录重复第 4、5 节。初始化会生成新口令、新目录和相同样本。默认演示不需要模型 Key。已有业务 MySQL 即使在运行，也不用停。
3. 打开 /api/status，检查 source=mysql。询问“意大利有多少家网点”，期望 180；“德国比亚迪多少家”，期望 2。运行第 47 节确认测试库。
4. 需要外部模型时在新电脑单独配置。若修改了知识文档，重建索引。此流程重建合成样本，不搬运手工加入教学库的额外数据，也不迁移聊天记录。

## 十个示例的独立运行命令

默认 demo + hash 下无需模型密钥。06 要求已启动并初始化专属 MySQL。01、07、10 在启用 qwen 后会调用网关。08–10 使用配置的向量模式。

```powershell
uv run --locked python -m examples.01_call_llm
uv run --locked python -m examples.02_structured_output
uv run --locked python -m examples.03_function_calling
uv run --locked python -m examples.04_langgraph_basic
uv run --locked python -m examples.05_memory
uv run --locked python -m examples.06_database_query
uv run --locked python -m examples.07_text_to_sql
uv run --locked python -m examples.08_embedding
uv run --locked python -m examples.09_vector_search
uv run --locked python -m examples.10_rag
```

# V3　让问题选择分析工具

查总数和算排名都可以写 SQL。你要弄清的区别是，什么时候选择固定参数工具，什么时候让模型提交分析语句。

**本课第一个问题**　意大利网点最多的前五个城市

| 先做什么 | 到哪里找 |
|---|---|
| 先运行，观察一次完整答复 | [main.py](main.py) 中的 chat |
| 再看节点如何连起来 | [agent.py](agent.py) 中的 DealerAgent.build_graph |
| 本课最值得看的地方 | [路由后的聚合查询](analysis_sql/query.py) 与 [语法校验](analysis_sql/validator.py) |
| 用程序检查自己理解得对不对 | [check.py](check.py) |

## 1　先启动，再读原理

Windows 建议直接在 VS Code 里“打开文件夹”选择 **v3_text_to_sql_agent**。在该文件夹终端中执行下方命令。如果从仓库根目录开始，先运行 `Set-Location .\learning\v3_text_to_sql_agent`。当前目录应该能同时看到 main.py 和 pyproject.toml。

本课需要 Windows、uv、Python 3.11 和 MySQL 8 服务程序。缺 uv 时用 `winget install --id=astral-sh.uv -e`，重开 PowerShell 后执行 `uv python install 3.11`。从 [MySQL Community Server 8.0](https://dev.mysql.com/downloads/mysql/8.0.html) 选择 Windows x64 ZIP，解压到你自己的目录。若命令找不到 mysqld，把实际 bin 路径加到当前终端，例如 `$env:Path="D:\tools\mysql8\bin;$env:Path"`。用 `mysqld --no-defaults --version` 验证。无需注册系统服务，也不要提供业务库密码。

```powershell
uv run --locked --python 3.11 python main.py
```

打开 [本课页面](http://127.0.0.1:8113/)，看右上方是否显示 V3、MySQL 和离线规则。API 文档在 [本课 /docs](http://127.0.0.1:8113/docs)。先点第一个问题。网页由 Python 提供，不要双击 web 目录里的 HTML 文件。

第一次启动自动在本目录 .local 下生成随机凭据、数据目录和合成快照，MySQL 仅使用本机独立端口 **33403**。项目服务与教学库是两个进程。先按 Ctrl+C 停止网页，随后执行 `uv run --locked python -m lab stop` 关闭本课 MySQL。只看状态可执行 `uv run --locked python -m lab status`。若本课默认端口已被占用，在首次配置前用 `uv run --locked python -m lab config --port 33503` 选空闲端口。

无需浏览器时直接运行自测，逐条打印提问、决策、执行步骤和记住的条件。末行应为 **V3 PASS**。自测始终使用离线配置。如果教学实例由自测启动，结束时也由自测关闭。

```powershell
uv run --locked --python 3.11 python check.py
```

## 2　先亲手试两个只差几个字的问题

新建对话，分别输入“意大利有多少家网点？”和“意大利网点最多的前五个城市”。第一问答 180，步骤以 query_data 结尾。第二问返回五个城市，步骤进入 analyze，并可展开 SQL。一个问总数，一个要求先分组、再排序、再截取前五。

两条路径最终都会访问 MySQL。真正的区别在于第一条复用固定的筛选工具，第二条选择专门的聚合分析形式。按城市统计或普通品牌比较已经有固定工具，不必每次都让模型重新生成 SQL。

## 3　架构与流程

```mermaid
flowchart TD
  A[main.chat] --> B[understand 识别动作]
  B --> C[validate 合并上下文并校验]
  C --> D{route}
  D -->|已答复| E[结束]
  D -->|普通查询| T[query_data]
  T --> F[Store.find 和 Python 去重]
  F --> E
  D -->|分析动作| S[analyze]
  S --> G[生成候选 SQL]
  G --> V{完整语法树校验}
  V -->|符合结构| R[绑定快照和市场范围]
  R --> M[(只读 MySQL)]
  M --> O[生成表格并保存条件]
  O --> E
  V -->|可修正且有次数| G
  V -->|拒绝| E
```

**谁决定走哪条路？**　规则或模型负责把语言解释成 action，Python 的 [DealerAgent.route](agent.py) 决定能进入哪个节点。模型只提交请求，数据库连接由 [Store](store.py) 管理。route 里没有请求用户自行选择查询方式。

| 文件 | 做什么 | 本课要找到的符号 |
|---|---|---|
| [planner/demo.py](planner/demo.py) | 无密钥时用关键词识别问题 | action_fields |
| [planner/prompts.py](planner/prompts.py) | 启用模型后说明动作及字段 | SYSTEM_PROMPT |
| [schemas.py](schemas.py) | 定义 action 取值和 1 到 50 的 limit | Action、QueryPatch |
| [agent.py](agent.py) | 判断是否可执行、选择工具 | route、analyze |
| [analysis_sql/schema.py](analysis_sql/schema.py) | 给出逻辑表结构、参考语句和列名 | SCHEMA、TEMPLATES |
| [analysis_sql/generator.py](analysis_sql/generator.py) | 构造候选并按校验反馈重试 | generate |
| [analysis_sql/validator.py](analysis_sql/validator.py) | 判断候选是否符合授权的结构 | validate_sql |
| [analysis_sql/query.py](analysis_sql/query.py) | 绑定范围、调用数据库、组织结果 | SCOPE、run_analysis |
| [web/index.html](web/index.html) | 点击历史答复时显示对应语句 | trace、render |

## 4　从一句人话推到一张表

输入“意大利网点最多的前五个城市”。规划器应当提取以下变化。

```json
{"intent":"new","changes":{"country_code":"IT","action":"top","limit":5}}
```

limit 表示最多返回多少行。它和网点总量无关。后端从当前快照确定意大利覆盖的品牌，用 WITH scoped_outlets AS (...) 建立本次语句可用的临时查询范围。它来源于 dealer_outlets_view，同一品牌物理网点只出现一行；has_service 是 0 或 1；first_brand 和 second_brand 是品牌顺序标记。

模型只需要知道这张逻辑表的允许字段。这种把用户用语映射到表、字段和计算规则的过程常称为 Schema Linking。为了确保一店只算一次，这里用去重视图，不能直接对服务记录做 COUNT(*)。

```sql
SELECT city, COUNT(*) AS total
FROM scoped_outlets
GROUP BY city
ORDER BY total DESC, city ASC
LIMIT 5
```

先把同一城市归为一组，COUNT 计算组内物理网点数，DESC 把数量大的排在前面。平局时按城市名升序，避免排序不稳定。程序生成的 WITH 前缀里有 :snapshot、:country 和 :brands 等绑定参数，展示的是语句结构，不适合把它原样粘贴到数据库客户端运行。

## 5　四个分析动作逐项核对

| action 与问题 | SQL 的关键运算 | 用固定样本手算 |
|---|---|---|
| top · 德国比亚迪前两个城市 | GROUP BY、ORDER BY、LIMIT | 柏林和汉堡各 1 家 |
| both · 德国哪些城市同时拥有比亚迪和名爵？ | HAVING COUNT(DISTINCT brand)=2 | 柏林两个品牌都有，共 2 家 |
| gap · 德国比亚迪和名爵按城市的差值 | 两个品牌的标记分别求和，再用前者减后者 | 汉堡 1，柏林 0，慕尼黑 -1 |
| rate · 德国比亚迪售后占比 | AVG(has_service) × 100 | 2 家中有 1 家可售后，为 50% |

问“法国里昂比亚迪售后占比”，分母为零，本课返回空结果。再把 gap 的两个品牌顺序调换，城市差值会反号。rate 故意清除旧的服务筛选，防止先筛选出有售后能力的门店再计算售后占比。

## 6　Text-to-SQL 的边界与纠错

- **离线**　直接由动作和数量渲染标准模板，不调用模型。
- **Qwen**　第一轮调用 submit_query_plan 取得业务动作，进入分析节点后调用 submit_sql 提交候选语句，或按设置用文本 JSON。普通计数无需第二次模型请求。
- **校验**　SQLGlot 把语句拆成 SELECT、列、聚合、排序等语法树节点。只有一条且整棵树与本次动作的参考树一致才通过。执行器重新序列化可信的标准结构。语义相同但写法差异太大的 SQL 也可能被拒绝。
- **纠错**　对于可反馈的 SELECT 候选，生成器只告诉模型受控的校验原因和目标结构。第一次生成失败后最多再试两次。非 SELECT、耗尽次数或数据库执行异常会停止。没有开放任意 SQL 执行。
- **执行**　SQLAlchemy 绑定参数，PyMySQL 连接本课独立实例，dealer_reader 只读，查询限时，返回至多 50 行。失败不覆盖上一轮有效条件。

所以本课的准确描述是**四种限定分析任务的 Text-to-SQL 教学实现**。若业务增加新的指标，需要一起更新数据口径、动作定义、允许的结构、展示列和测试。

## 7　技术栈和断点实验

FastAPI 接口、Pydantic 结构化输出、LangGraph 节点、HTTPX 模型客户端、会话记忆和 SQLAlchemy 筛选延续上一课。新增 SQLGlot 做结构检查，MySQL 的 CTE、聚合及条件统计负责计算。CTE 是 WITH 定义的临时结果，只在这一条语句内存在。持久的去重视图在 [lab/models.py](lab/models.py) 定义。

| 到哪里停 | 看什么 | 要解释的现象 |
|---|---|---|
| agent.py → route | state["plan"].action | 同一市场为何走不同路径 |
| generator.py → generate | model、plan、steps | demo 为什么不发网关请求 |
| validator.py → validate_sql | query、expected | SQL 字符串怎样变成树 |
| query.py → run_analysis | params、statement | 为什么实际国家不从模型 SQL 拼进去 |
| main.py → chat | result、remembered | 失败时是否破坏历史条件 |

**练习**　先问“德国比亚迪前两个城市”，再问“那法国呢？”。第二轮沿用 top、BYD 和 2，只返回有数据的城市。尝试“德国比亚迪前60个城市”，检查是否追问。打开 [check.py](check.py) 查找 validate_sql，观察一条与目标无关的 SELECT 怎样在应用层被拒绝，没有对数据库执行。

**过关标准**　能够解释模型做了哪个决定、路由函数做了哪个决定、为什么 AST 校验后还要只读账号，以及模板支持不到的问题该如何答复。下一课加入“这套统计口径从何而来”的文档检索。

## 进阶　什么时候才真正调大模型

默认走 [planner/demo.py](planner/demo.py) 的关键词和别名规则。它方便单步调试，只能识别有限问法。想看模型调用时，在本课目录第一次运行：

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

在新建的 .env 中将 AGENT_MODE 改成 qwen，填写你有权使用的兼容网关。下面仅示意字段，域名和密钥需替换。只读本课的 .env，不会自动沿用其他版本配置。

```dotenv
AGENT_MODE=qwen
QWEN_API_URL=https://your-gateway.example/v1
QWEN_API_KEY=填入自己的密钥
QWEN_DEFAULT_MODEL=aiyy-dashscope/qwen-plus
QWEN_PLAN_FORMAT=tool
```

重启本课。基础地址会追加 /chat/completions，保留网关实际需要的前缀。模型名由服务提供方决定。若服务不支持工具选择，可试 QWEN_PLAN_FORMAT=json。模型请求可能计费。密钥留在本机，不要上传 .env。模型看到问题和上一轮结构化条件，分析时还会收到限定的逻辑表结构与查询模式。请只使用允许外发的材料。

**检查调用是否发生**　在 [planner/model.py](planner/model.py) 中给 ChatModel.ask 内的 client.post 打断点。用 VS Code 选本课 .venv 下的 Python，打开 main.py，按 F5 选择 Python 文件，再从网页发送消息。demo 模式不经这里。注意终端直接启动的进程不会自动命中另一个调试器的断点。

## 排错与迁移

| 现象 | 处理 |
|---|---|
| 找不到 main.py | 终端切换到 v3_text_to_sql_agent，用 Get-Location 检查。 |
| 找不到依赖或编辑器标红 | 在本课目录运行 uv sync --locked --python 3.11，重新选择本课 .venv\Scripts\python.exe。 |
| 浏览器打不开 | 终端保留运行，等到 Application startup complete。检查正在访问 8113。若已有同端口服务，先确认是否已启动本课。 |
| 返回澄清或不支持 | demo 只支持有限问法，先复制页面上的示例并看本轮 decision。 |
| 旧会话过期 | 后端重启后点击新建对话。刷新页面也会获得新的会话。 |
| 真实网关失败 | 检查基础地址、模型名、密钥及工具调用支持，切回 demo 可单独排查界面和工具。 |
| 独立实例无法启动 | 先检查本课 .local/mysql.log、mysqld 版本、端口和 lab status。不要删除 PID 或关闭其他数据库服务。 |

迁移可单独复制这一课。保留源码、数据和依赖锁，排除 .venv、.local、.env、__pycache__。在新机器上按第 1 节重建。只使用合成教学数据，未实现用户登录、持久会话或生产部署。

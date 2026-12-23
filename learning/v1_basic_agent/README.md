# V1　从一句话到一次查询

你会亲眼看到一句话变成几个参数，再由 Python 数出门店。先不碰真实模型，第二遍再打开模型开关。

**本课第一个问题**　德国比亚迪有多少家经销商？

| 先做什么 | 到哪里找 |
|---|---|
| 先运行，观察一次完整答复 | [main.py](main.py) 中的 chat |
| 再看节点如何连起来 | [agent.py](agent.py) 中的 DealerAgent.build_graph |
| 本课最值得看的地方 | [工具如何算出两家店](tools.py) 和 [状态如何合并](planner/context.py) |
| 用程序检查自己理解得对不对 | [check.py](check.py) |

## 1　先启动，再读原理

Windows 建议直接在 VS Code 里“打开文件夹”选择 **v1_basic_agent**。在该文件夹终端中执行下方命令。如果从仓库根目录开始，先运行 `Set-Location .\learning\v1_basic_agent`。当前目录应该能同时看到 main.py 和 pyproject.toml。

第一次准备环境只需要 uv 和 Python。用 `uv --version` 检查。若没有 uv，运行 `winget install --id=astral-sh.uv -e` 后重开 PowerShell。再执行 `uv python install 3.11`。不需要数据库、API Key 或前端构建工具。

```powershell
uv run --locked --python 3.11 python main.py
```

打开 [本课页面](http://127.0.0.1:8111/)，看右上方是否显示 V1、JSON 和离线规则。API 文档在 [本课 /docs](http://127.0.0.1:8111/docs)。先点第一个问题。网页由 Python 提供，不要双击 web 目录里的 HTML 文件。

启动和提问是两件事。启动只读入一份合成样本、创建工作流、等待消息。按下发送后才会执行工作流。

无需浏览器时直接运行自测，逐条打印提问、决策、执行步骤和记住的条件。末行应为 **V1 PASS**。自测始终使用离线配置。

```powershell
uv run --locked --python 3.11 python check.py
```

## 2　第一遍只看这条线

问“德国比亚迪有多少家经销商？”。先把终端和页面都放在眼前。你会看到 **2 个网点**。先猜猜“2”是谁算的，然后去 [data/dealers.json](data/dealers.json) 搜索 DE-BYD。你能找到三行记录，对应两个不同的 outlet_id。这就是本课要解释的第一个问题。

```text
浏览器把问题发给 main.chat
    → agent.understand 把人话变成查询意图
    → agent.validate 合并条件，检查国家和品牌
    → agent.query_data 调用 tools.execute_query
    → tools.count_dealers 让 store.find 筛出三条记录
    → Python 按物理网点去重，得到两家
    → main.chat 存下本次条件并返回结果
```

先不用读所有 import 和类。打开 [main.py](main.py)，Ctrl+F 搜索 `async def chat`，找到 `state = await agent.graph.ainvoke(inputs)`。这一行左边是整次运行结果，右边把问题交给工作流。按下去之前只有问题和旧条件，回来之后才有最终答案。

## 3　你真正需要认识的对象

| 名词 | 在本课中是什么 | 去哪里看 |
|---|---|---|
| Agent | 解释用户要求，决定调用哪个工具，保留后续有用的条件 | [DealerAgent](agent.py) |
| LLM | 可以读懂不同问法、按格式输出参数的语言模型。默认课堂用规则模拟其决策 | [planner/model.py](planner/model.py) |
| Prompt | 给模型的任务说明，列出允许的动作与缺失信息怎么处理 | [planner/prompts.py](planner/prompts.py) |
| Tool | 真正会做事的 Python 函数，本课可以数门店、列地址、比较品牌 | [tools.py](tools.py) |
| State | 一个问题执行到当前节点时已知的所有字段 | [agent.py](agent.py) 的 State |
| Memory | 已完成的一轮留下给下一轮的条件 | [memory.py](memory.py) 的 Sessions |
| API | 浏览器和服务器约定好的请求地址、参数和返回结构 | [main.py](main.py) 的 /api/chat |

把 Agent 想成一段有选择能力的程序。你写过的 Python 筛选和统计函数仍然有用。新增部分在于把自然语言转为受限制的动作，并在信息不完整时停下来问用户。

## 4　项目结构与阅读顺序

```text
main.py               启动和聊天入口
agent.py              把节点连成图，先读 build_graph
tools.py              计数、明细、城市分组、品牌比较、覆盖
store.py              读取 JSON，按字段筛选
schemas.py            定义请求、决策、计划和回复的数据形状
memory.py             每个会话保留自己的条件
planner/
    demo.py           离线规则，只需要理解输入输出
    context.py        处理追问、别名、条件覆盖
    model.py          调用 Qwen 接口，解析工具参数
    prompts.py        模型任务说明
    config.py         本版本的可选配置
data/dealers.json     合成样本
web/index.html        页面、样式、Fetch 请求和答复展示
check.py              可直接执行的实验与断言
```

第一遍看 main、agent、tools、store 四个文件。第二遍读 schemas、context 和 memory。最后读 model、prompts。demo.py 的正则只是离线辅助，读懂输入是一句话、返回值是 Decision 就可以继续。

## 5　架构与真实执行顺序

```mermaid
flowchart TD
  B[浏览器 ask] --> C[POST /api/chat]
  C --> H[chat 读会话历史]
  H --> U[understand]
  U --> P{是否启用模型}
  P -->|demo| D[本地规则]
  P -->|qwen| Q[模型返回工具参数]
  D --> V[validate]
  Q --> V
  V --> R{是否可执行}
  R -->|需要澄清或不支持| F[返回说明]
  R -->|条件齐全| T[query_data]
  T --> S[Store.find 读取样本]
  S --> A[分组去重并组织表格]
  A --> F
  F --> M[按需更新会话并返回]
```

**启动时**　Python 从 main.py 最下方进入，Uvicorn 监听 8111。FastAPI 的 lifespan 加载配置、Store、HTTP 客户端、DealerAgent 和会话。build_graph 只在初始化时编译图。访问 / 后，home 返回 HTML。浏览器再读取 /api/status 显示模式。

**每轮提问时**　网页 ask 函数发起 POST。FastAPI 先用 ChatRequest 校验参数，再执行 chat。LangGraph 的 StateGraph 用 add_node 注册节点，add_edge 规定固定顺序，add_conditional_edges 根据 route 的返回值决定去查数据还是结束。START、END 表示入口、出口。graph.compile 得到可运行的图，ainvoke 提交一轮任务。节点只返回自己更新的字段，框架负责把它们合并回 State。

**一次答复结束后**　查询结果表格返回浏览器。下轮会用到的是 remembered 中的条件。整张数据表不留在会话里。

## 6　把第一问拆开看

第一步，在浏览器按 F12，打开 Network → Fetch/XHR，点击德国比亚迪示例，选中 chat。在 Payload 中找请求体。

```json
{"message":"德国比亚迪有多少家经销商？","session_id":null}
```

第二步，[understand](agent.py) 选择离线或模型规划器。默认模式在页面“本轮变化”里可以看到：

```json
{
  "intent": "new",
  "changes": {
    "country_code": "DE",
    "brands": ["BYD"],
    "action": "count",
    "group_by_city": false
  }
}
```

这里没有门店数量。action=count 只表达“我要计数”。DE 对应德国，BYD 对应比亚迪。brands 用数组是因为比较时需要多个品牌。group_by_city 表示是否按城市分组。

第三步，validate 读取 [schemas.py](schemas.py)。Decision 是“要做什么”，QueryPatch 是“这次改哪些字段”，Plan 是“最后按哪些条件执行”。Patch 允许缺字段，所以“只看柏林”也能表达。如果国家缺失，missing_condition 会追问；如果市场或品牌不在覆盖清单中，coverage_issue 会说明未覆盖。

第四步， [Store.find](store.py) 筛选后， [count_dealers](tools.py) 用三元组作为字典的键。

| 国家 | 品牌 | 网点编号 | 记录类型 | 新增的物理网点数 |
|---|---|---|---|---:|
| DE | BYD | DE-BYD-001 | sales 销售 | 1 |
| DE | BYD | DE-BYD-001 | service 售后 | 0 |
| DE | BYD | DE-BYD-002 | sales 销售 | 1 |

为什么不用地址去重？同一地址可能有不同品牌。同一物理门店也可能拥有两类服务。网点数量来自 `len(outlets)`。如果先按售后筛选，再统计，只会得到 1 家。

第五步，chat 将 Reply 及调试字段组装为 ChatResponse。页面 render 使用 answer 显示文字，table 显示表格，trace 显示 previous、decision、plan、remembered。四个字段来自这次真实运行。

## 7　记忆实验

不要点新建对话，依次输入下面三句。

| 输入 | changes 中的关键字段 | 继承与清空 | 结果 |
|---|---|---|---|
| 德国比亚迪有多少家经销商？ | DE、BYD、count | 新任务 | 2 |
| 只看柏林呢？ | city=柏林 | 国家、品牌、计数保留 | 1 |
| 那法国呢？ | country_code=FR | 品牌和计数保留，柏林清除 | 1 |

这三次请求使用同一个 session_id。浏览器拿到首轮返回的 UUID，后续原样带回。Sessions.queries 是保存在**当前 Python 进程内存**的字典。每个会话只保存上一轮有效条件，最多保留 256 个会话。刷新页面会丢掉当前浏览器使用的 ID，服务进程退出后字典消失。

在 [merge_context](planner/context.py) 观察三种不同表达。没有 city 字段表示沿用旧值，明确发送 city=null 表示去掉筛选，切换国家会主动移除旧城市。Pydantic 的 `model_dump(exclude_unset=True)` 正是为了保留“缺省”和“显式清空”的差别。知识来自上下文时，模型仍需要程序在下一轮把这些条件交给它。

## 8　什么时候叫工具调用

在模型模式，HTTPX 向网关发送 system 指令、当前问题、上一轮条件，以及一个名为 submit_query_plan 的工具定义。Pydantic 的 model_json_schema 生成参数说明。模型在 tool_calls 返回 arguments，Python 用 parse_reply 验证调用名称、数量和 JSON，再交给 validate。这个工具提交的是查询计划，后端再分派业务函数。

```text
模型输出的示意片段
tool_calls[0].function.name       → submit_query_plan
tool_calls[0].function.arguments  → 包含 intent、changes 的 JSON 字符串
Python 执行                       → execute_query(store, plan)
```

Structured Output 指输出结构符合约定。Function Calling 是通过工具名与参数来表达调用请求。文本 JSON 模式也能获得结构化计划，但不使用工具调用报文。两种方式都必须校验，模型无法直接打开本地 JSON 文件。

## 9　为什么选这些库

| 技术 | 此处解决的问题 |
|---|---|
| Python 3.11、uv、uv.lock | 运行源码、建立独立虚拟环境、锁定依赖版本 |
| FastAPI、Uvicorn | 前者注册 HTTP 路由，后者负责监听端口 |
| Pydantic | 把不可信的输入转换成约定类型，限制 action 的取值 |
| LangGraph | 显式描述执行顺序与提前结束路径 |
| HTTPX、async/await | 等待网关响应时让出事件循环，复用连接 |
| asyncio.to_thread | 把同步查询工具移到工作线程 |
| python-dotenv | 从当前版本 .env 读取配置 |
| HTML、CSS、JavaScript、Fetch | 展示页面、发请求、显示响应；不需要 npm |
| TestClient | 不开启监听端口也能走实际 API 和工作流 |

## 10　第一次断点调试和练习

在 VS Code 为以下位置打断点。按 F5 启动 main.py，页面发送第一问。F10 单步跳过，F11 进入函数，F5 继续到下一断点。

| 位置 | 看哪个变量 | 预期 |
|---|---|---|
| main.chat 的 ainvoke 之前 | inputs | previous 为空 |
| agent.validate 的 merge_context | decision.changes | DE、BYD、count |
| tools.count_dealers 的 return | outlets | 两个键，第一个键下两行 |
| main.chat 的 result.update | remembered | 下一轮将沿用的条件 |

**练习 A**　新建会话，先问“比亚迪有多少家？”，再答“德国”。预期先澄清国家，再返回 2。找出第一次查询保存的不完整条件。

**练习 B**　分别问“法国里昂比亚迪有多少家？”和“德国丰田有多少家？”。前者已覆盖但匹配到 0，后者未覆盖。检查 status 和 count 是否不同。

**练习 C**　给 [planner/context.py](planner/context.py) 的品牌别名增加一种拼写，用同一句问题验证原问法和新问法。改完重启，再跑 check.py。

**可以进入 V2 的标志**　你能回答“程序在哪里得到数字”“为什么不让模型给出数字”“追问为什么能省略品牌”。下一课重点对照两个版本的 store.py。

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

重启本课。基础地址会追加 /chat/completions，保留网关实际需要的前缀。模型名由服务提供方决定。若服务不支持工具选择，可试 QWEN_PLAN_FORMAT=json。模型请求可能计费。密钥留在本机，不要上传 .env。模型看到问题和上一轮结构化条件。请只使用允许外发的材料。

**检查调用是否发生**　在 [planner/model.py](planner/model.py) 中给 ChatModel.ask 内的 client.post 打断点。用 VS Code 选本课 .venv 下的 Python，打开 main.py，按 F5 选择 Python 文件，再从网页发送消息。demo 模式不经这里。注意终端直接启动的进程不会自动命中另一个调试器的断点。

## 排错与迁移

| 现象 | 处理 |
|---|---|
| 找不到 main.py | 终端切换到 v1_basic_agent，用 Get-Location 检查。 |
| 找不到依赖或编辑器标红 | 在本课目录运行 uv sync --locked --python 3.11，重新选择本课 .venv\Scripts\python.exe。 |
| 浏览器打不开 | 终端保留运行，等到 Application startup complete。检查正在访问 8111。若已有同端口服务，先确认是否已启动本课。 |
| 返回澄清或不支持 | demo 只支持有限问法，先复制页面上的示例并看本轮 decision。 |
| 旧会话过期 | 后端重启后点击新建对话。刷新页面也会获得新的会话。 |
| 真实网关失败 | 检查基础地址、模型名、密钥及工具调用支持，切回 demo 可单独排查界面和工具。 |

迁移可单独复制这一课。保留源码、数据和依赖锁，排除 .venv、.local、.env、__pycache__。在新机器上按第 1 节重建。只使用合成教学数据，未实现用户登录、持久会话或生产部署。

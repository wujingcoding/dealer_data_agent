# V2　把数据源换成 MySQL

保留上一课的提问和工具，只改变数据获取方式。你会验证一条服务记录与一家实体店为什么不能画等号。

**本课第一个问题**　意大利有多少家网点？

| 先做什么 | 到哪里找 |
|---|---|
| 先运行，观察一次完整答复 | [main.py](main.py) 中的 chat |
| 再看节点如何连起来 | [agent.py](agent.py) 中的 DealerAgent.build_graph |
| 本课最值得看的地方 | [Store.find 如何用查询条件构造 SQL](store.py) |
| 用程序检查自己理解得对不对 | [check.py](check.py) |

## 1　先启动，再读原理

Windows 建议直接在 VS Code 里“打开文件夹”选择 **v2_mysql_agent**。在该文件夹终端中执行下方命令。如果从仓库根目录开始，先运行 `Set-Location .\learning\v2_mysql_agent`。当前目录应该能同时看到 main.py 和 pyproject.toml。

本课需要 Windows、uv、Python 3.11 和 MySQL 8 服务程序。缺 uv 时用 `winget install --id=astral-sh.uv -e`，重开 PowerShell 后执行 `uv python install 3.11`。从 [MySQL Community Server 8.0](https://dev.mysql.com/downloads/mysql/8.0.html) 选择 Windows x64 ZIP，解压到你自己的目录。若命令找不到 mysqld，把实际 bin 路径加到当前终端，例如 `$env:Path="D:\tools\mysql8\bin;$env:Path"`。用 `mysqld --no-defaults --version` 验证。无需注册系统服务，也不要提供业务库密码。

```powershell
uv run --locked --python 3.11 python main.py
```

打开 [本课页面](http://127.0.0.1:8112/)，看右上方是否显示 V2、MySQL 和离线规则。API 文档在 [本课 /docs](http://127.0.0.1:8112/docs)。先点第一个问题。网页由 Python 提供，不要双击 web 目录里的 HTML 文件。

第一次启动自动在本目录 .local 下生成随机凭据、数据目录和合成快照，MySQL 仅使用本机独立端口 **33402**。项目服务与教学库是两个进程。先按 Ctrl+C 停止网页，随后执行 `uv run --locked python -m lab stop` 关闭本课 MySQL。只看状态可执行 `uv run --locked python -m lab status`。若本课默认端口已被占用，在首次配置前用 `uv run --locked python -m lab config --port 33502` 选空闲端口。

无需浏览器时直接运行自测，逐条打印提问、决策、执行步骤和记住的条件。末行应为 **V2 PASS**。自测始终使用离线配置。如果教学实例由自测启动，结束时也由自测关闭。

```powershell
uv run --locked --python 3.11 python check.py
```

## 2　从 V1 到 V2，先找变化最小的地方

重复 V1 的“德国比亚迪有多少家经销商？”。还是 2 家。右侧的 plan 也还是 DE、BYD、count。为什么得到了同样的答案？因为上层只调用 Store.find(plan)。V1 在 JSON 记录列表中筛选，V2 把筛选条件交给 MySQL。两种做法都返回 Dealer 列表，[tools.py](tools.py) 继续用同一套规则去重。

本课的主线只有两个问题。第一，门店记录从哪里读？第二，查出来的记录是怎样变成业务数量的？先读 [store.py](store.py) 的 find，再去了解实例管理。

## 3　架构图与文件

```mermaid
flowchart TD
  subgraph S[启动准备]
  I[main.py] --> L[lab.ensure_ready]
  L --> M[本课独立 mysqld]
  M --> G[seed.initialize 建表并导入样本]
  end
  subgraph Q[一次提问]
  B[浏览器 POST] --> C[main.chat 读取会话]
  C --> U[understand 生成 Decision]
  U --> V[validate 合并条件和覆盖检查]
  V -->|条件满足| A[query_data]
  V -->|缺条件或未覆盖| E[说明或追问]
  A --> T[tools.execute_query]
  T --> F[store.find]
  F --> DB[(MySQL 只读查询)]
  DB --> R[按物理网点去重]
  R --> E
  E --> H[保存条件并返回网页]
  end
  G -.当前快照.-> DB
```

| 文件或目录 | 调用关系和阅读目标 |
|---|---|
| [main.py](main.py) | 直接运行时先 ensure_ready，再启动 FastAPI。lifespan 构造 Store，chat 执行图 |
| [agent.py](agent.py) | understand → validate → query_data。条件不足提前结束 |
| [store.py](store.py) | 读最新快照，缓存覆盖信息，根据计划筛选记录 |
| [tools.py](tools.py) | count_dealers 负责去重，list_dealers 整理地址，compare_brands 对齐城市和品牌 |
| [lab/models.py](lab/models.py) | 用 Table 和 Column 声明数据库表 |
| [lab/seed.py](lab/seed.py) | 读取固定边界样本，生成意大利市场样本，初始化两套表 |
| [lab/instance.py](lab/instance.py) | 读取本课配置，核对实例路径，创建连接 |
| [lab/__main__.py](lab/__main__.py) | config、start、status、stop 的命令实现 |
| [web/index.html](web/index.html) | 发出问题、展示结果表及每轮决策 |

## 4　先分清四个容易混淆的东西

1. mysqld.exe 是服务程序，可以被多次启动。mysql.exe 只是命令行客户端。
2. 实例是一次启动的服务进程，有自己的端口、配置和数据目录。本课用 127.0.0.1 的 33402，忽略系统 my.ini。
3. 数据库是实例里的逻辑空间。本课建 dealer_learning 和 dealer_test 两套样本。网页和本课 check.py 默认为 dealer_learning，另一个供独立实验。
4. 数据表属于某个逻辑库。dealer_outlets 的行保存服务记录。表名相同不代表连接的是同一组数据。

`.local/instance.json` 保存本机随机口令，`.local/mysql/` 保存数据库引擎文件。连接后先检查 @@datadir 与 @@pid_file，确认属于本课才允许后续操作。管理账号仅用于建表、导入与关闭。网页查询使用只读 dealer_reader。不要复制密码到源码，也不要把目录改为已有数据库的数据目录。

## 5　数据怎样进来

```text
data/dealers.json   德国、法国、西班牙的固定样本
      +             Random(2026) 生成意大利网点及服务类型
      ↓
lab/seed.py         写入 238 条服务记录，合计 192 个物理网点
      ↓
Store.__init__      在启动时锁定一份快照和覆盖清单
```

| 表或视图 | 一行代表什么 | 为什么需要它 |
|---|---|---|
| data_snapshots | 一批数据 | 让版本、日期和结果对应同一批次 |
| data_coverage | 该批次覆盖的一个国家和品牌 | 区分“没有这个市场的数据”和“有数据但查不到符合条件的记录” |
| dealer_outlets | 网点提供的一种服务 | 同一家可以分别有销售和售后两行 |
| dealer_outlets_view | 某批次的一个物理网点 | 预先合并服务，下一课用于聚合分析 |

初始化发现库中已有快照就不会重复插入。修改 JSON 后刷新网页不会改掉已存在的 MySQL 记录。迁移通过源文件和固定种子重建，只保证演示样本一致。

## 6　一个问题如何变成参数化查询

发送“德国比亚迪有多少家经销商？”，再问“只看售后呢？”。第二轮把 outlet_type 改成 service，其余条件由 [merge_context](planner/context.py) 继承。下面是等价的简化查询，实际代码用 SQLAlchemy 表达式构造。

```sql
SELECT outlet_id, country_code, brand, city, name, address, outlet_type
FROM dealer_outlets
WHERE snapshot_id = :snapshot
  AND country_code = :country
  AND brand IN (:brand)
  AND outlet_type = :kind
ORDER BY id
```

:country 绑定 DE，:brand 绑定 BYD，:kind 绑定 service。占位符是为了让数据库驱动单独传值，避免把用户文字直接拼成 SQL。字段名和查询结构由程序确定。这里用到的工具如下。

| 技术 | 在本课做什么 |
|---|---|
| SQLAlchemy Core | 用 select 与 where 构造查询，使用同一份表定义读写 |
| Engine 与连接池 | 管理连接。with engine.connect() 取连接，退出时归还 |
| PyMySQL | 处理 MySQL 协议和参数绑定，实际发送查询 |
| Pydantic | 把结果的每个映射行校验为 Dealer，保证上层拿到稳定字段 |
| FastAPI、LangGraph、HTTPX | 保持 V1 的接口、流程和可选模型调用，模型无需掌握表结构 |

ORM 常说的 Session 用于对象映射和事务跟踪。本课使用 Core。memory.py 中的 Sessions 只跟踪聊天条件，与数据库连接没有关系。

## 7　断点实验与常见误区

1. 在 [store.py](store.py) 的 conn.execute 行停下，看 query 和 plan。使用调试控制台观察 `str(query)`，参数名和查询文本分离。
2. 在 [tools.py](tools.py) 的 count_dealers 返回处看 outlets。服务类型不限时德国 BYD 是两家；只看售后时剩一家。
3. 新建会话问“法国里昂比亚迪有多少家？”，再问“德国丰田有多少家？”。前者查到了空记录，后者在覆盖检查就停止。看两次 steps 的区别。
4. 输入“意大利有多少家网点？”，预期 180。它验证了本课确实在使用初始化生成的样本。V1 的原始 JSON 不含意大利。
5. 输入“意大利网点最多的前五个城市”。V2 尚未开放城市排名，下一课再问同一句。

**动手练习**　在 check.py 的 database 中给销售类型新增一个断言。德国 BYD 提供销售的网点为 2 家，提供售后的为 1 家，总数还是 2 家。想清楚为什么不能直接把两个数字相加。

**过关标准**　能解释数据库实例、表、快照、服务行和物理网点之间的关系。能说出哪些值来自模型，哪些逻辑由 Python 固定，数据量变大后可以把哪些分组计算移到数据库。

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
| 找不到 main.py | 终端切换到 v2_mysql_agent，用 Get-Location 检查。 |
| 找不到依赖或编辑器标红 | 在本课目录运行 uv sync --locked --python 3.11，重新选择本课 .venv\Scripts\python.exe。 |
| 浏览器打不开 | 终端保留运行，等到 Application startup complete。检查正在访问 8112。若已有同端口服务，先确认是否已启动本课。 |
| 返回澄清或不支持 | demo 只支持有限问法，先复制页面上的示例并看本轮 decision。 |
| 旧会话过期 | 后端重启后点击新建对话。刷新页面也会获得新的会话。 |
| 真实网关失败 | 检查基础地址、模型名、密钥及工具调用支持，切回 demo 可单独排查界面和工具。 |
| 独立实例无法启动 | 先检查本课 .local/mysql.log、mysqld 版本、端口和 lab status。不要删除 PID 或关闭其他数据库服务。 |

迁移可单独复制这一课。保留源码、数据和依赖锁，排除 .venv、.local、.env、__pycache__。在新机器上按第 1 节重建。只使用合成教学数据，未实现用户登录、持久会话或生产部署。

# V4　让答案带上知识来源

把“有几家”与“为什么这么算”放在同一条消息里，让两个不同来源分别提供数字和证据。

**本课第一个问题**　德国比亚迪有多少家？统计口径是什么？

| 先做什么 | 到哪里找 |
|---|---|
| 先运行，观察一次完整答复 | [main.py](main.py) 中的 chat |
| 再看节点如何连起来 | [agent.py](agent.py) 中的 DealerAgent.build_graph |
| 本课最值得看的地方 | [向量检索](rag/retriever.py) 与 [证据如何进入回答](rag/answer.py) |
| 用程序检查自己理解得对不对 | [check.py](check.py) |

## 1　先启动，再读原理

Windows 建议直接在 VS Code 里“打开文件夹”选择 **v4_rag_agent**。在该文件夹终端中执行下方命令。如果从仓库根目录开始，先运行 `Set-Location .\learning\v4_rag_agent`。当前目录应该能同时看到 main.py 和 pyproject.toml。

本课需要 Windows、uv、Python 3.11 和 MySQL 8 服务程序。缺 uv 时用 `winget install --id=astral-sh.uv -e`，重开 PowerShell 后执行 `uv python install 3.11`。从 [MySQL Community Server 8.0](https://dev.mysql.com/downloads/mysql/8.0.html) 选择 Windows x64 ZIP，解压到你自己的目录。若命令找不到 mysqld，把实际 bin 路径加到当前终端，例如 `$env:Path="D:\tools\mysql8\bin;$env:Path"`。用 `mysqld --no-defaults --version` 验证。无需注册系统服务，也不要提供业务库密码。

```powershell
uv run --locked --python 3.11 python main.py
```

打开 [本课页面](http://127.0.0.1:8114/)，看右上方是否显示 V4、MySQL 和离线规则。API 文档在 [本课 /docs](http://127.0.0.1:8114/docs)。先点第一个问题。网页由 Python 提供，不要双击 web 目录里的 HTML 文件。

第一次启动自动在本目录 .local 下生成随机凭据、数据目录和合成快照，MySQL 仅使用本机独立端口 **33404**。项目服务与教学库是两个进程。先按 Ctrl+C 停止网页，随后执行 `uv run --locked python -m lab stop` 关闭本课 MySQL。只看状态可执行 `uv run --locked python -m lab status`。若本课默认端口已被占用，在首次配置前用 `uv run --locked python -m lab config --port 33504` 选空闲端口。

无需浏览器时直接运行自测，逐条打印提问、决策、执行步骤和记住的条件。末行应为 **V4 PASS**。自测始终使用离线配置。如果教学实例由自测启动，结束时也由自测关闭。

```powershell
uv run --locked --python 3.11 python check.py
```

## 2　先把一句话拆成两个问题

“德国比亚迪有多少家？统计口径是什么？”前半句要的是数量，后半句要的是依据。

| 子问题 | 信息来源 | 如何验证 |
|---|---|---|
| 有多少家 | MySQL 的网点记录 | 三条服务记录中只有两个物理网点 ID，答案为 2 |
| 为什么只算两家 | [business_rules.md](knowledge/business_rules.md) | 展开引用，对照原文和“国家、品牌、物理网点 ID”三个字段 |

如果把数量写死进手册，数据更新后手册就可能过时。如果只查询表，数字又无法解释“为什么这样算”。混合问答把两种任务放到同一张图里，数字从工具返回，解释有可展开的原文。

## 3　两个阶段的架构

### 准备知识库

```mermaid
flowchart LR
  M[Markdown 业务文档] --> C[按标题和长度切分]
  C --> E[Encoder 编码]
  E --> V[向量与原文元数据]
  V --> Q[(本课 Qdrant)]
```

这是建索引过程。启动时检查当前文档与编码配置，缺少对应集合时才构建。每次用户提问都重新向量化整个知识库会浪费资源。

### 回答用户

```mermaid
flowchart TD
  A[用户提问] --> U[understand]
  U --> V[validate]
  V --> R{route}
  R -->|澄清或无法处理| F[结束]
  R -->|仅问知识| K[knowledge]
  R -->|参数查询| D[query_data]
  R -->|复杂聚合| S[analyze]
  D --> H{after_data}
  S --> H
  H -->|数据成功且需解释| K
  H -->|其余情况| F
  K --> E[问题向量化]
  E --> Q[(Qdrant 检索)]
  Q --> T[原文摘录或模型归纳]
  T --> J[保留数据结果并追加解释与来源]
  J --> F
```

纯知识问题的 decision.intent 是 knowledge。混合问题仍是 new 或 refine，同时 knowledge=true。执行数据工具后，after_data 再决定要不要进 knowledge 节点。没有数据覆盖时会提前返回，避免用手册上的规则推断未知数量。

## 4　先掌握四个词

| 概念 | 通俗理解 | 代码位置 |
|---|---|---|
| RAG | 先找依据，把相关材料交给模型，再让它依据材料回答 | [rag/answer.py](rag/answer.py) |
| Chunk | 从一篇文档切出的连续小段，保留文件名和标题 | [rag/loader.py](rag/loader.py) |
| Embedding | 把文本编码成数字数组，方便计算问题和片段的相似程度 | [rag/embedding.py](rag/embedding.py) |
| 向量数据库 | 保存文档向量及来源，用问题向量寻找相近记录 | [rag/retriever.py](rag/retriever.py) |

RAG 是一种问答流程，向量库是一种检索实现。也可以用关键词或全文索引找资料。当前 MySQL 负责精确数字，Qdrant 负责找规则段落，聊天模型负责理解和组织语言。向量检索的最高分不能当成概率、业务数量或模型信心。

## 5　跟踪一次检索

1. 打开 [knowledge/data_coverage.md](knowledge/data_coverage.md)。第一行是文档名，二级标题下面才是可检索的正文。当前文档分别描述定义、口径、数据字典、范围、质量、常见问题和支持的问法。
2. [chunks](rag/loader.py) 先按二级标题分章，再以最多 320 个字符切块，重叠 40 个字符，减少关键句被截断的机会。字符数不同于模型的 token 数。
3. [Retriever.build](rag/retriever.py) 取标题和正文共同编码，保存向量、source、section、text、chunk_id。每个片段都有定位信息，引用不用模型编造。集合名包含文档及编码配置的摘要。更换模型、修改文件后重启会选择新的集合。
4. 用户问“未覆盖和零匹配有什么区别？”。[explain](rag/answer.py) 选择解释子句，遇到去重问题时补充业务同义词，再请求检索。国家和品牌等无关词有时会干扰规则检索。
5. [Retriever.search](rag/retriever.py) 用相同的编码器处理问题，按余弦相似度取得最多三个片段。hash 门槛为 0.09，其他模式初始值 0.48，这些是教学参数，需要在新语料上重新测。没找到证据时说明无法确认。
6. demo 摘录第一条原文。qwen 把问题与证据交给模型归纳。两种方式都由 Python 返回实际检索到的来源。页面列出的候选来源不保证每一条都直接支持每一句回答，阅读原文才能核对。

余弦相似度可以手算。假设问题为 (1, 0)，段落 A 为 (1, 1)，段落 B 为 (0, 1)。相似度为两向量点积除以各自长度的乘积，问题与 A 约 0.707，与 B 为 0。此时 A 排在前面。现实中的向量通常有更多维度。

## 6　怎么选模型，怎样打开完整 RAG

这里有两个独立开关。AGENT_MODE 控制语言理解与生成，EMBEDDING_MODE 控制找材料的方式。运行一次离线问答后再逐步切换，便于定位问题。

| 规划与回答 | 检索 | 能观察到什么 |
|---|---|---|
| demo | hash | 本地规则、相邻字符对的 2048 维计数向量、Qdrant 和原文摘录，默认无需模型 |
| demo | local | 本地中文 BGE 负责语义相似度，返回原文，适合比较同义句 |
| qwen | hash | 模型理解问题并归纳检索材料，检索仍基于词面 |
| qwen | local 或 api | 模型规划、语义检索、证据增强和生成式回答，需单独配置与验证 |

默认 hash 是可复现的教学基线，擅长重合词，对完全不同的同义表述不敏感。先试“经销商数量如何统计”和“同一个门店销售和售后是否重复计算”。把第一条来源记下来，切换模型后再比较。

### 选择 A　本地语义检索

停止本课页面。首次创建 .env 时复制 .env.example，设置 EMBEDDING_MODE=local。默认使用 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)，也可以把 EMBEDDING_MODEL 设成已有的本地模型目录。首次需要下载 Sentence Transformers、PyTorch 及权重，耗时和占用空间取决于网络及环境。启动时会自动建索引。

```powershell
uv sync --locked --extra local --python 3.11
uv run --locked --extra local python main.py
```

使用本地模型时记得给启动命令加 --extra local。若只想验证离线主流程，恢复 EMBEDDING_MODE=hash。每个进程独占 .local/qdrant，避免同时开两个本课服务。自测则使用单独内存集合。

### 选择 B　兼容的向量接口

将 EMBEDDING_MODE 设成 api，配置 EMBEDDING_URL、EMBEDDING_KEY、EMBEDDING_MODEL。地址填写基础路径，程序追加 /embeddings。向量模型输出数组，聊天模型输出文字或工具请求，两种模型不一定共用接口。此模式会发送知识片段与查询文本，使用前确认有上传权限。

## 7　源码与技术栈怎么配合

| 位置 | 责任 | 在哪里打断点 |
|---|---|---|
| [main.py](main.py) | FastAPI 启动时创建 SQLAlchemy 仓库、HTTPX 客户端和向量索引 | Retriever 初始化之后 |
| [agent.py](agent.py) | LangGraph 执行数据或知识节点，状态在节点间传递 | route 和 after_data 的返回位置 |
| [schemas.py](schemas.py) | Pydantic 限定 Decision、Citation 和 Reply | 检查知识标志和来源结构 |
| [tools.py](tools.py)、[store.py](store.py) | 普通工具按快照查询 MySQL，Python 完成去重 | count_dealers 的 return |
| [analysis_sql/query.py](analysis_sql/query.py) | SQLGlot 校验过的限定聚合，绑定参数执行 | run_analysis |
| [rag/answer.py](rag/answer.py) | 读取检索材料，决定摘录还是生成 | evidence 之后 |
| [web/index.html](web/index.html) | 把结果表、原文、分数和定位字段展示给用户 | 浏览器开发者工具里的 render |

## 8　四次实验，检查自己学会了什么

1. **数据加解释**　问“德国比亚迪有多少家？统计口径是什么？”。应经过 query_data → knowledge，看到 2 家以及 business_rules.md。核对声明的去重键和实际 Python 代码是否一致。
2. **只问知识**　紧接着问“未覆盖和零匹配有什么区别？”。看 previous 和 remembered 没有丢失德国比亚迪条件。再问“那法国呢？”，应返回 1 家。纯知识回答不需要重新查网点表。
3. **分析加解释**　问“德国比亚迪前两个城市，统计口径是什么？”。应经过 analyze → knowledge，能同时看到城市表、SQL 和知识来源。
4. **扩充资料**　在 knowledge 下新增一篇自己的教学 Markdown。用二级标题写一个新术语，例如“教学样本批次是什么”，写一段定义。重启后用同一句问题查询，展开引用核对来源。如果检索不理想，先检查标题、正文和返回分数，再看模型。

**如何评估**　给新问题逐条标出预期路由、预期数量或表、应该命中的文件。路由命中、计算正确、前三条包含目标文档、答案确实得到原文支持，分别判断。只看“能回答”容易掩盖问题。

**毕业练习**　自己增加一个“销售网点占比”任务。先明确分母是否为全部物理网点，再写一条预期答案，才考虑新增动作、修改分析结构、补知识文档和回归测试。这样能把前四课串起来。完成后再阅读根目录综合项目，观察相同逻辑是如何拆成更多模块的。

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

重启本课。基础地址会追加 /chat/completions，保留网关实际需要的前缀。模型名由服务提供方决定。若服务不支持工具选择，可试 QWEN_PLAN_FORMAT=json。模型请求可能计费。密钥留在本机，不要上传 .env。模型看到问题和上一轮结构化条件，分析时还会收到限定的逻辑表结构与查询模式，知识归纳时会收到检索出的文档片段。请只使用允许外发的材料。

**检查调用是否发生**　在 [planner/model.py](planner/model.py) 中给 ChatModel.ask 内的 client.post 打断点。用 VS Code 选本课 .venv 下的 Python，打开 main.py，按 F5 选择 Python 文件，再从网页发送消息。demo 模式不经这里。注意终端直接启动的进程不会自动命中另一个调试器的断点。

## 排错与迁移

| 现象 | 处理 |
|---|---|
| 找不到 main.py | 终端切换到 v4_rag_agent，用 Get-Location 检查。 |
| 找不到依赖或编辑器标红 | 在本课目录运行 uv sync --locked --python 3.11，重新选择本课 .venv\Scripts\python.exe。 |
| 浏览器打不开 | 终端保留运行，等到 Application startup complete。检查正在访问 8114。若已有同端口服务，先确认是否已启动本课。 |
| 返回澄清或不支持 | demo 只支持有限问法，先复制页面上的示例并看本轮 decision。 |
| 旧会话过期 | 后端重启后点击新建对话。刷新页面也会获得新的会话。 |
| 真实网关失败 | 检查基础地址、模型名、密钥及工具调用支持，切回 demo 可单独排查界面和工具。 |
| 独立实例无法启动 | 先检查本课 .local/mysql.log、mysqld 版本、端口和 lab status。不要删除 PID 或关闭其他数据库服务。 |

迁移可单独复制这一课。保留源码、数据和依赖锁，排除 .venv、.local、.env、__pycache__。在新机器上按第 1 节重建。只使用合成教学数据，未实现用户登录、持久会话或生产部署。

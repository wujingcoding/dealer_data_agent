# 经销商数据 Agent · 零基础学习路线

**第一次看，先打开 [V1 的第一课](v1_basic_agent/README.md)。** 如果你只想先搞清楚一个自然语言问题怎样变成查询，把 VS Code 的“打开文件夹”指向 `learning/v1_basic_agent`，暂时不用看其他目录。

## 先把第一个问题跑起来

Windows PowerShell 从整个项目根目录执行。已打开 V1 文件夹时省略第一行。

```powershell
Set-Location .\learning\v1_basic_agent
uv run --locked --python 3.11 python main.py
```

终端保持运行，打开 [V1 聊天页](http://127.0.0.1:8111)。如果本机已经启动 V1，直接打开网页。停掉自己启动的 Web 服务按 Ctrl+C。只想读控制台输出，可以执行 `uv run --locked python check.py`，不需要先开网页。

第一次安装需要 uv 和联网下载 Python 包。用 `uv --version` 检查，没有时可用 `winget install --id=astral-sh.uv -e`，重开终端，运行 `uv python install 3.11`。V1 不要求 MySQL、Docker、密钥或 Node。V2 开始才需要 Windows 版 MySQL 8 的 **mysqld.exe**，安装见第二课。

## 每一课只解决一个新问题

| 版本与入口 | 这次要回答的问题 | 首先对照的代码 | Web / 本机 MySQL |
|---|---|---|---|
| [V1 · 从语言到动作](v1_basic_agent/README.md) | “德国比亚迪多少家”怎样变成 count、DE、BYD？ | main.py、agent.py、tools.py、store.py | 8111 / 无 |
| [V2 · 换成数据库](v2_mysql_agent/README.md) | 相同的查询计划怎样安全地变成数据库查询？ | store.py、lab/models.py | 8112 / 33402 |
| [V3 · 选择工具](v3_text_to_sql_agent/README.md) | 普通计数与城市排名为什么走不同路径？ | agent.py 的 route、analysis_sql/ | 8113 / 33403 |
| [V4 · 查数字再给依据](v4_rag_agent/README.md) | 统计口径从哪里来？怎么知道回答有证据？ | agent.py 的 after_data、rag/、knowledge/ | 8114 / 33404 |

这是四个独立项目。每个目录都有自己的 main.py、README、离线模式、网页、样本、依赖锁和 check.py。进入相应目录执行同一条 `uv run --locked --python 3.11 python main.py` 即可。无需先启动上个版本或根目录服务，版本之间不共享 .env、会话和 MySQL 实例。不要在项目根目录执行 `python main.py`。

## 先学会读一条请求

1. 在 V1 点“德国比亚迪有多少家经销商？”。在右侧找到 decision（本轮决定）和 plan（可执行条件）。看它们是否已经包含最终数字。
2. 接着点“只看柏林呢？”。本轮 changes 只有 city。比较 previous 与 remembered，找出 DE 与 BYD 的来源。
3. 再点“那法国呢？”。观察城市被清除。点击第一条回答下的“回看此轮步骤”，对比两轮的状态。回看只影响显示，不会倒退会话。
4. 在新的对话直接问“那法国呢？”。缺少动作时系统会追问。至此你已经用一次实验区分了语言理解和记忆。

## 从开发者的角度打开它

- **一次只看一课**　VS Code → 文件 → 打开文件夹，选该版本目录。资源管理器里先读 README，再读 main.py。用 Ctrl+P 输入文件名，用 Ctrl+Shift+O 跳到函数。PyCharm 也可直接 Open 当课目录。
- **需要看版本差异时**　用 VS Code 打开 [四课工作区](四课对照.code-workspace)。它只列出四个教学目录，隐藏虚拟环境、锁文件和运行数据，不会修改全局设置。右键 V1 的 store.py → 选择以进行比较，右键 V2 同名文件 → 与已选项目进行比较。
- **找到自己的解释器**　首次 uv run 后，选择当前目录下的 `.venv\Scripts\python.exe`。每版单独建环境，不要用根项目解释器替代。调试时打开当前版本 main.py 并选“调试 Python 文件”。先停止占用同端口的旧网页。
- **读完一课的标准**　能在不看指南的情况下解释一个请求，改一项条件，预测结果，再执行 check.py 验证。先理解输入输出，再深入模型与框架的实现。

## 哪些是真实执行，哪些是教学替代

默认 AGENT_MODE=demo。规则代码代替语言模型生成决策，LangGraph、Python 工具、数据库操作和 Qdrant 查询实际执行。V3 演示时用模板，接入 Qwen 后才有候选 SQL 生成与纠错。V4 默认 hash 用字符对检索并摘录原文，local/API 嵌入和 Qwen 归纳需要额外配置。检索和生成可以分别打开。

## 顺序建议

| 学习时间 | 实验 | 过关问题 |
|---|---|---|
| 第一个晚上 | 只读 V1 的首轮与两次追问 | 业务数字由谁计算？为什么可以省略上轮品牌？ |
| 第二次 | 从 JSON 找三条记录，运行 V2 对比 | 为什么一张表里三行服务记录只算两家店？ |
| 第三次 | V3 比较 count 和 top | 为什么一个能用预定义参数，一个需要受限聚合？ |
| 第四次 | V4 展开引用、改写问题 | 向量库在找什么？什么情况应该承认缺少依据？ |
| 最后 | [回到完整系统指南](../docs/Agent项目开发与学习指南.md) | 能否对应到根目录 app 中的模块，区分已实现和可扩展能力？ |

## 迁移一课或全部课程

只搬想学的版本目录即可。保留源代码、README、data、web、.env.example、pyproject.toml、uv.lock 和本课其他源文件。排除 .env、.venv、.local、__pycache__。新电脑安装相应依赖，运行 main.py 后会重建环境和合成样本。V2–V4 数据库是三个私有教学实例，只监听 127.0.0.1。先 Ctrl+C 停止网页，再在各自目录运行 `uv run --locked python -m lab stop` 关闭本课数据库。无需操作原项目 33317 端口。

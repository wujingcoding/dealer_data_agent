# 经销商数据 Agent · 从这里开始

**如果你是第一次做 Agent，请先打开 [V1 手把手教程](learning/v1_basic_agent/README.md)。** 只用当前版本的代码即可完成第一课。无需先看 app、搭建 MySQL 或配置模型。

| 你现在想做什么 | 入口 |
|---|---|
| 看 V1、V2、V3、V4 各自的架构与学习顺序 | [四课学习地图](learning/README.md) |
| 从 JSON 理解工具与记忆 | [V1](learning/v1_basic_agent/README.md) |
| 学习独立 MySQL 与参数查询 | [V2](learning/v2_mysql_agent/README.md) |
| 学习路由和受限 Text-to-SQL | [V3](learning/v3_text_to_sql_agent/README.md) |
| 学习向量检索与混合问答 | [V4](learning/v4_rag_agent/README.md) |
| 对比各版本源码 | 在 VS Code 打开 [四课工作区](learning/四课对照.code-workspace) |
| 查看完整项目和 50 节技术参考 | [综合版指南](docs/Agent项目开发与学习指南.md) |

从本目录启动 V1，打开 [http://127.0.0.1:8111](http://127.0.0.1:8111)。

```powershell
uv run --directory learning/v1_basic_agent --locked --python 3.11 python main.py
```

## 根目录只需认清三组内容

- learning 是四个各自可运行的教学项目。第一遍只读 V1。
- app、scripts、knowledge、data、tests 是原来的综合应用，使用 8010 端口。下面是综合版的操作步骤。
- examples 是十个独立知识点练习，docs 是综合参考资料。完成课程后按需查阅。

---

## 综合应用 · Dealer Atlas V4

用一个问题学习结构化输出、查询工具、MySQL、LangGraph 与 RAG。样本全部合成。默认不请求模型服务，使用规则规划、四种限定 SQL 分析、哈希向量和 Qdrant 原文检索。

**先看 [Agent 项目开发与学习指南](docs/Agent项目开发与学习指南.md)**，里面有安装、异机重建、源码路径、50 个学习主题和练习。

### 综合版在 Windows 第一次运行

用 PowerShell 进入**项目根目录**，准备好 uv、Python 3.11 和 MySQL 8 的 mysqld.exe。安装见指南。不要复制其他机器的 .local、.env 或 .venv。

```powershell
uv sync --locked --python 3.11
uv run --locked python -m scripts.mysql_instance start
uv run --locked python -m scripts.init_demo_db
uv run --locked python -m scripts.build_index
uv run --locked python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

打开 [对话页面](http://127.0.0.1:8010) 和 [API 文档](http://127.0.0.1:8010/docs)。以后启动前用 `uv run --locked python -m scripts.mysql_instance status` 检查实例。已在运行时只需启动 Web 服务。停止时先对 Web 终端按 Ctrl+C，再执行 `uv run --locked python -m scripts.mysql_instance stop`。

| 练习 | 在页面输入 | 重点文件 |
|---|---|---|
| 参数查询 | 德国比亚迪有多少家经销商？ | [dealer_query.py](app/tools/dealer_query.py) |
| 追问 | 只看柏林呢？→ 那法国呢？ | [context.py](app/agent/context.py) |
| 城市排名 | 意大利网点最多的前五个城市 | [sql_query.py](app/tools/sql_query.py) |
| 业务知识 | 未覆盖和零匹配有什么区别？ | [retriever.py](app/rag/retriever.py) |
| 混合任务 | 德国比亚迪有多少家？统计口径是什么？ | [graph.py](app/agent/graph.py) |

### 综合版没装 MySQL 时

当前 PowerShell 里先设置 `$env:DATA_SOURCE="json"` 再运行上述 uvicorn 命令，可练 V1 普通查询与 V4 知识检索。排名等 SQL 分析需要教学 MySQL。在同一个终端执行 `Remove-Item Env:DATA_SOURCE` 后重启即可恢复默认。

### 综合版验证

```powershell
uv run --locked python -m pytest -q
$env:DEALER_TEST_MYSQL="1"
uv run --locked python -m pytest -q
uv run --locked python -m scripts.evaluate
```

第一行默认跳过教学库集成测试。后两项只连接项目的 dealer_test。真实模型要显式配置，详见 [.env.example](.env.example)。本地学习用途，服务只绑定回环地址。


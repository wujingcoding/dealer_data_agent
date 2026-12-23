"""本课主线。用 LangGraph 把规划、校验和工具串起来，由 main.py 在启动时构建一次。"""
import asyncio
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from planner.context import merge_context
from planner.demo import demo_planner
from planner.model import qwen_planner
from schemas import Decision, Plan, QueryPatch, Reply
from tools import coverage_issue, execute_query, metadata
from analysis_sql.query import analyze
from rag.answer import explain


class State(TypedDict, total=False):
    """一次请求的工作台。每个节点只需返回自己改变的字段。"""

    message: str
    previous: QueryPatch | None
    decision: Decision
    plan: Plan
    reply: Reply
    remembered: QueryPatch | None
    steps: list[str]


def missing_condition(query):
    """检查执行所需的业务参数，缺失时向用户追问。"""
    if not query.action:
        return "你想查询网点数量、地址，还是比较品牌？"
    if query.action != "coverage" and not query.country_code:
        return "请问要查询哪个国家？"
    if query.action == "compare" and len(query.brands or []) < 2:
        return "请再提供一个需要比较的品牌。"
    if query.action in {"gap", "both"} and len(query.brands or []) != 2:
        return "请指定两个需要比较的品牌。"


class DealerAgent:
    """仓库和模型供所有请求共用，每个用户的条件放在独立的 State 中。"""

    def __init__(self, store, model, retriever):
        """保存依赖，编译执行图。先读 build_graph，再看各节点。"""
        self.store = store
        self.model = model
        self.retriever = retriever
        self.graph = self.build_graph()

    def build_graph(self):
        """第一站是 understand。条件分支决定是否需要执行查询。"""
        graph = StateGraph(State)
        graph.add_node("understand", self.understand)
        graph.add_node("validate", self.validate)
        graph.add_node("query_data", self.query_data)
        graph.add_node("analyze", self.analyze)
        graph.add_node("knowledge", self.knowledge)
        graph.add_edge(START, "understand")
        graph.add_edge("understand", "validate")
        graph.add_conditional_edges("validate", self.route, [END, "query_data", "analyze", "knowledge"])
        graph.add_conditional_edges("query_data", self.after_data, [END, "knowledge"])
        graph.add_conditional_edges("analyze", self.after_data, [END, "knowledge"])
        graph.add_edge("knowledge", END)
        return graph.compile()

    async def understand(self, state):
        """离线规则和在线 Qwen 返回相同结构的 Decision，后续流程共用。"""
        question = state["message"]
        previous = state["previous"]
        if self.model is None:
            decision = await demo_planner(question, previous)
        else:
            decision = await qwen_planner(self.model, question, previous)
        return {"decision": decision, "steps": ["understand"]}

    def validate(self, state):
        """处理无法查询、缺少条件和数据未覆盖三种情况。"""
        decision = state["decision"]
        info = metadata(self.store)
        steps = state["steps"] + ["validate"]
        if decision.intent == "knowledge":
            return {"steps": steps}
        if decision.intent in {"clarify", "unsupported"}:
            status = "clarification" if decision.intent == "clarify" else "unsupported"
            answer = decision.question or "当前版本无法回答该问题，请试试页面上的例子。"
            return {"reply": Reply(status=status, answer=answer, **info), "steps": steps}

        query = merge_context(decision, state["previous"])
        if question := missing_condition(query):
            reply = Reply(status="clarification", answer=question, **info)
            return {"reply": reply, "remembered": query, "steps": steps}

        plan = Plan.model_validate(query.model_dump())
        if plan.action != "coverage" and (issue := coverage_issue(self.store, plan)):
            reply = Reply(status="uncovered", answer=issue, plan=plan, **info)
            return {"reply": reply, "steps": steps}
        return {"plan": plan, "steps": steps}

    def route(self, state):
        """校验已有答复时结束，否则按任务选择下一站。"""
        if "reply" in state:
            return END
        if state["decision"].intent == "knowledge":
            return "knowledge"
        if state["plan"].action in {"top", "both", "gap", "rate"}:
            return "analyze"
        return "query_data"

    async def query_data(self, state):
        """用已校验的计划查教学 MySQL，记住本轮条件。"""
        plan = state["plan"]
        reply = await asyncio.to_thread(execute_query, self.store, plan)
        return {"reply": reply, "remembered": plan, "steps": state["steps"] + ["query_data"]}

    async def analyze(self, state):
        """执行受限聚合，只有成功的查询才替换历史条件。"""
        steps = state["steps"] + ["analyze"]
        result = await analyze(self.store, state["plan"], state["message"], self.model, steps)
        remembered = state["plan"] if result.status == "ok" else state["previous"]
        return {"reply": result, "remembered": remembered, "steps": steps}

    def after_data(self, state):
        """既要数据又要口径时，第二次分支才进入知识库。"""
        if state["decision"].knowledge and state["reply"].status == "ok":
            return "knowledge"
        return END

    async def knowledge(self, state):
        """在数据答复后附加带出处的解释，纯知识问题不改会话条件。"""
        text, sources = await explain(self.retriever, state["message"], self.model)
        reply = state.get("reply") or Reply(status="ok", answer="", **metadata(self.store))
        answer = "\n\n".join(filter(None, (reply.answer, text)))
        updated = reply.model_copy(update={"answer": answer, "sources": sources})
        return {"reply": updated, "steps": state["steps"] + ["knowledge"]}

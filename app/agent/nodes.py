"""图中的业务步骤。依赖规划器、仓库、查询工具和检索器，由 graph 注册。"""
import asyncio

from app.agent.context import merge_context
from app.agent.router import ANALYSIS, missing_condition, route
from app.schemas import Plan, Reply
from app.tools.dealer_query import coverage_issue, execute_query, metadata
from app.tools.knowledge_query import explain
from app.tools.sql_query import analyze


class Nodes:
    """共享应用资源，每轮对话数据只保存在 state 中。"""

    def __init__(self, repo, planner, model, retriever):
        """注入工具依赖，测试时可替换模型。"""
        self.repo = repo
        self.planner = planner
        self.model = model
        self.retriever = retriever

    async def understand(self, state):
        """识别新任务、追问、知识问题或无法处理的问题。"""
        decision = await self.planner(state["message"], state.get("previous"))
        mode = "Qwen" if self.model else "离线规则"
        context = "载入上一轮条件" if state.get("previous") else "无历史条件"
        return {"decision": decision, "steps": [context, f"{mode}规划 · {decision.intent}"]}

    def validate(self, state):
        """合并上下文，缺条件先追问，未覆盖时停止，其他任务才进入工具分支。"""
        decision = state["decision"]
        meta = metadata(self.repo)
        steps = state["steps"] + ["检查任务与查询范围"]
        if decision.intent == "knowledge":
            return dict(route="knowledge", steps=steps)
        if decision.intent in {"clarify", "unsupported"}:
            status = "clarification" if decision.intent == "clarify" else "unsupported"
            answer = decision.question or "当前仅支持网点、覆盖范围和相关规则，无法回答此问题。"
            return dict(route=status, steps=steps, reply=Reply(status=status, answer=answer, **meta))
        query = merge_context(decision, state.get("previous"))
        if question := missing_condition(query):
            reply = Reply(status="clarification", answer=question, **meta)
            return dict(route="clarification", next_context=query, reply=reply, steps=steps)
        plan = Plan.model_validate(query.model_dump())
        if plan.action != "coverage" and (issue := coverage_issue(self.repo, plan)):
            reply = Reply(status="uncovered", answer=issue, plan=plan, **meta)
            return dict(route="uncovered", steps=steps, reply=reply)
        return dict(plan=plan, route=route(plan, decision.knowledge), steps=steps)

    async def query_data(self, state):
        """执行普通工具或受限 SQL，成功后才保存完整查询。"""
        plan = state["plan"]
        steps = state["steps"] + [f"执行查询 · {plan.action}"]
        if plan.action in ANALYSIS:
            result = await analyze(self.repo, plan, state["message"], self.model, steps)
        else:
            result = await asyncio.to_thread(execute_query, self.repo, plan)
        updates = dict(reply=result, steps=steps)
        if result.status == "ok":
            updates["next_context"] = plan
        return updates

    async def knowledge(self, state):
        """仅追加带出处的知识说明，保持程序计算的表格和数字。"""
        answer, sources = await explain(self.retriever, state["message"], self.model)
        result = state.get("reply") or Reply(status="ok", answer="", **metadata(self.repo))
        combined = "\n\n".join(filter(None, (result.answer, answer)))
        steps = state["steps"] + [f"Qdrant 检索 · {len(sources)} 条证据"]
        if sources:
            steps.append("模型归纳" if self.model else "摘录首条原文")
        return dict(reply=result.model_copy(update=dict(answer=combined, sources=sources)), steps=steps)

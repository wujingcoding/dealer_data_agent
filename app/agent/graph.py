"""组装 LangGraph 工作流。依赖 GraphState 与 Nodes，由 FastAPI 启动时编译一次。"""
from langgraph.graph import END, START, StateGraph
from app.agent.nodes import Nodes
from app.agent.state import GraphState


def next_node(state):
    """有最终答复就结束，纯知识去检索，其余先查数据。"""
    if "reply" in state:
        return END
    return "knowledge" if state["route"] == "knowledge" else "query_data"


def after_query(state):
    """混合问题在数据工具成功后追加知识检索。"""
    return "knowledge" if state["route"] == "hybrid" and state["reply"].status == "ok" else END


def build_agent(repository, planner, model, retriever):
    """从 START 读到 END 即可看到完整的业务路径。"""
    nodes = Nodes(repository, planner, model, retriever)
    graph = StateGraph(GraphState)
    graph.add_node("understand", nodes.understand)
    graph.add_node("validate", nodes.validate)
    graph.add_node("query_data", nodes.query_data)
    graph.add_node("knowledge", nodes.knowledge)
    graph.add_edge(START, "understand")
    graph.add_edge("understand", "validate")
    graph.add_conditional_edges("validate", next_node, [END, "knowledge", "query_data"])
    graph.add_conditional_edges("query_data", after_query, [END, "knowledge"])
    graph.add_edge("knowledge", END)
    return graph.compile()

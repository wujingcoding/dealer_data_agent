"""第四课，最小条件图。仅依赖 LangGraph，单独运行对比两条路径。"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict, total=False):
    """两个节点通过此结构交换信息。"""

    question: str
    country: str
    answer: str


def parse(state):
    """演示节点只需返回变化的字段。"""
    return {"country": "DE" if "德国" in state["question"] else ""}


def main():
    """运行同一张图并打印每个节点返回的更新。"""
    graph = StateGraph(State)
    graph.add_node("parse", parse)
    graph.add_node("ready", lambda state: {"answer": "可以查 " + state["country"]})
    graph.add_node("ask", lambda state: {"answer": "哪个国家？"})
    graph.add_edge(START, "parse")
    graph.add_conditional_edges("parse", lambda state: "ready" if state["country"] else "ask")
    graph.add_edge("ready", END)
    graph.add_edge("ask", END)
    app = graph.compile()
    for question in ["多少家？", "德国多少家？"]:
        print(list(app.stream({"question": question}, stream_mode="updates")))


if __name__ == "__main__":
    main()

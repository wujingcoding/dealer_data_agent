"""工作流知识工具，依赖 Qdrant 检索器和可选聊天模型，返回可核对的规则原文。"""
import asyncio
import re

from planner.prompts import ANSWER_PROMPT


async def explain(retriever, question, model):
    """离线展示首条证据，在线用证据生成，不让模型构造引用信息。"""
    # 提取独立的解释子句，避免品牌和市场词挤掉统计定义。
    clause = re.split(r"[？?，,。]|并解释|并说明", question.rstrip("？?。"))[-1].strip()
    query = clause if re.search("口径|去重|规则|区别|计算", clause) else question
    if re.search("口径|去重|怎么统计|如何统计|算一家|重复", query) and not re.search("占比|比例", query):
        query += " 经销商数量统计口径 物理网点去重"
    evidence = await asyncio.to_thread(retriever.search, query)
    if not evidence:
        return "知识库没有找到足够依据，暂时无法确认。", []
    if model is None:
        return evidence[0].text, evidence
    data = {"question": question, "evidence": [item.text for item in evidence]}
    return await model.ask(ANSWER_PROMPT, data), evidence

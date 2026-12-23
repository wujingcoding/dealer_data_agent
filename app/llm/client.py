"""使用 HTTPX 调用兼容网关。供路由、受限 SQL 和 RAG 复用，测试可替换传输层。"""
import json
import re
from collections.abc import Awaitable, Callable

from app.schemas import Decision, QueryPatch
from app.llm.prompts import SYSTEM_PROMPT

Planner = Callable[[str, QueryPatch | None], Awaitable[Decision]]


class InvalidModelReply(ValueError):
    """网关返回内容无法解析为期望类型。"""


class ChatModel:
    """一个共享 HTTP 客户端，支持普通文本和单工具结构化响应。"""

    def __init__(self, settings, client):
        """保存配置和由应用管理的连接池。"""
        self.settings = settings
        self.client = client

    async def ask(self, prompt, data, schema=None, name="submit_query_plan"):
        """将本次任务的最小上下文发给模型。"""
        cfg = self.settings
        payload = {
            "model": cfg.model, "temperature": 0, "max_tokens": 900,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": json.dumps(data, ensure_ascii=False)}],
        }
        if schema and cfg.plan_format == "tool":
            function = {"name": name, "parameters": schema.model_json_schema(), "description": "提交任务结果"}
            payload["tools"] = [{"type": "function", "function": function}]
            payload["tool_choice"] = {"type": "function", "function": {"name": name}}
        elif schema:
            payload["messages"][0]["content"] += "\n只返回 JSON：" + json.dumps(schema.model_json_schema())
        response = await self.client.post(
            cfg.api_url.rstrip("/") + "/chat/completions", json=payload,
            headers={"Authorization": "Bearer " + cfg.api_key.get_secret_value()},
        )
        response.raise_for_status()
        return parse_reply(response, schema, name if "tools" in payload else None)


def parse_reply(response, schema, tool_name):
    """验证工具名称、参数或 JSON 文本，拒绝意外的额外调用。"""
    try:
        message = response.json()["choices"][0]["message"]
        if tool_name:
            call, = message["tool_calls"]
            if call["function"]["name"] != tool_name:
                raise ValueError("tool")
            raw = call["function"]["arguments"]
        else:
            raw = message["content"].strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        return schema.model_validate_json(raw) if schema else raw
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise InvalidModelReply("模型未返回约定格式。") from None


def qwen_planner(settings, client) -> Planner:
    """将通用模型约束为只能提交 Decision 的规划器。"""
    model = ChatModel(settings, client)

    async def plan(message, previous):
        """仅发送问题和上轮条件，不传原始网点记录。"""
        context = previous.model_dump(exclude_unset=True) if previous else None
        return await model.ask(SYSTEM_PROMPT, {"question": message, "previous_query": context}, Decision)

    return plan

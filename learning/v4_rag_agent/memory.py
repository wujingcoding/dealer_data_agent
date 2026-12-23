"""进程内短期记忆。依赖 OrderedDict 和 UUID，由聊天接口按会话读取和更新。"""
from collections import OrderedDict
from contextlib import contextmanager
from uuid import uuid4

from fastapi import HTTPException


class Sessions:
    """只保存结构化条件，不保存整段聊天原文。"""

    def __init__(self, capacity=256):
        """设置容量和正在执行的会话集合。"""
        self.capacity = capacity
        self.queries = OrderedDict()
        self.active = set()

    @contextmanager
    def acquire(self, session_id):
        """同会话一次只处理一个请求，淘汰最久未使用的空闲会话。"""
        key = session_id or uuid4()
        if session_id and key not in self.queries:
            raise HTTPException(404, "会话已过期，请新建对话。")
        if key in self.active:
            raise HTTPException(409, "当前对话正在处理。")
        if not session_id and len(self.queries) >= self.capacity:
            idle = next((k for k in self.queries if k not in self.active), None)
            if idle is None:
                raise HTTPException(503, "所有会话都在忙，请稍后再试。")
            del self.queries[idle]
        self.active.add(key)
        self.queries.setdefault(key, None)
        try:
            yield key
            self.queries.move_to_end(key)
        except Exception:
            if not session_id:
                self.queries.pop(key, None)
            raise
        finally:
            self.active.remove(key)

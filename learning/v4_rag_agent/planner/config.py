"""加载本地配置，依赖 dotenv 和 Pydantic，供应用与教学脚本调用。"""
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, SecretStr, model_validator
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    """由入口读取，集中定义各阶段的可选配置。"""

    model_config = ConfigDict(hide_input_in_errors=True)

    mode: Literal["demo", "qwen"] = "demo"
    api_url: str = ""
    api_key: SecretStr = SecretStr("")
    model: str = "aiyy-dashscope/qwen-plus"
    plan_format: Literal["tool", "json"] = "tool"

    embedding: Literal["hash", "local", "api"] = "hash"
    embedding_model: str = ""
    embedding_url: str = ""
    embedding_key: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def validate_gateway(self):
        """仅对开启的外部服务要求相应凭据。"""
        if self.embedding == "api" and not all((
            self.embedding_model, self.embedding_url, self.embedding_key.get_secret_value()
        )):
            raise ValueError("请配置 EMBEDDING_MODEL、EMBEDDING_URL 和 EMBEDDING_KEY")
        if self.mode == "qwen":
            url = urlsplit(self.api_url)
            if (
                url.scheme not in {"http", "https"}
                or not url.hostname
                or url.username
                or url.password
                or url.query
                or url.fragment
            ):
                raise ValueError("QWEN_API_URL 必须是 HTTP(S) 网关基础地址")
            if not self.api_key.get_secret_value().strip() or not self.model.strip():
                raise ValueError("Qwen 模式需要 QWEN_API_KEY 和 QWEN_DEFAULT_MODEL")
        return self


def load_settings():
    """本课只读取当前目录 .env，避免误用其他项目的模型配置。"""
    env = dotenv_values(ROOT / ".env", interpolate=False)
    return Settings(
        mode=env.get("AGENT_MODE") or "demo",
        api_url=env.get("QWEN_API_URL") or "",
        api_key=env.get("QWEN_API_KEY") or "",
        model=env.get("QWEN_DEFAULT_MODEL") or "aiyy-dashscope/qwen-plus",
        plan_format=env.get("QWEN_PLAN_FORMAT") or "tool",
        embedding=env.get("EMBEDDING_MODE") or "hash",
        embedding_url=env.get("EMBEDDING_URL") or "",
        embedding_model=env.get("EMBEDDING_MODEL") or "",
        embedding_key=env.get("EMBEDDING_KEY") or "",
    )

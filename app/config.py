"""加载本地配置，依赖 dotenv 和 Pydantic，供应用与教学脚本调用。"""
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, SecretStr, model_validator
from urllib.parse import urlsplit
import os

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    """由入口读取，集中定义各阶段的可选配置。"""

    model_config = ConfigDict(hide_input_in_errors=True)

    mode: Literal["demo", "qwen"] = "demo"
    api_url: str = ""
    api_key: SecretStr = SecretStr("")
    model: str = "aiyy-dashscope/qwen-plus"
    plan_format: Literal["tool", "json"] = "tool"

    source: Literal["json", "mysql"] = "json"
    embedding: Literal["hash", "local", "api"] = "hash"
    embedding_model: str = ""
    embedding_url: str = ""
    embedding_key: SecretStr = SecretStr("")
    learning: bool = True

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


def load_settings() -> Settings:
    """系统环境变量优先，其次为项目 .env。"""
    values = dotenv_values(ROOT / ".env") if (ROOT / ".env").is_file() else {}
    names = {
        "source": "DATA_SOURCE",
        "embedding": "EMBEDDING_MODE", "embedding_model": "EMBEDDING_MODEL",
        "embedding_url": "EMBEDDING_URL", "embedding_key": "EMBEDDING_KEY",
        "learning": "LEARNING_MODE",
        "mode": "AGENT_MODE",
        "api_url": "QWEN_API_URL",
        "api_key": "QWEN_API_KEY",
        "model": "QWEN_DEFAULT_MODEL",
        "plan_format": "QWEN_PLAN_FORMAT",
    }
    defaults = {"DATA_SOURCE": "mysql"}
    return Settings.model_validate({
        field: value
        for field, name in names.items()
        if (value := (os.environ.get(name, values.get(name, defaults.get(name))) or "").strip())
    })


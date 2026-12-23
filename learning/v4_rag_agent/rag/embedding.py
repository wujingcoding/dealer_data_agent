"""为索引和检索生成同一空间的向量。默认哈希特征，可选本地 BGE 或 HTTPX 兼容 API。"""
import hashlib
import re

import httpx


def lexical_vector(text):
    """用相邻中文字符对构造可重复的词面基线，无法真正理解语义。"""
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", text.lower())
    vector = [0.0] * 2048
    for i in range(len(text) - 1):
        pair = text[i:i+2].encode()
        bucket = int.from_bytes(hashlib.blake2b(pair, digest_size=2).digest(), "little") % len(vector)
        vector[bucket] += 1.0
    return vector


class Encoder:
    """一次启动共享一个编码器。"""

    def __init__(self, cfg):
        """仅在用户选择本地语义模型时加载权重。"""
        self.cfg = cfg
        self.name = cfg.embedding_model or "BAAI/bge-small-zh-v1.5"
        if cfg.embedding == "local":
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.name, device="cpu")

    def encode(self, texts):
        """输入一批文本，输出同序等长向量。"""
        if self.cfg.embedding == "hash":
            return [lexical_vector(t) for t in texts]
        if self.cfg.embedding == "local":
            return self.model.encode(texts, normalize_embeddings=True).tolist()
        response = httpx.post(
            self.cfg.embedding_url.rstrip("/") + "/embeddings", timeout=35,
            headers={"Authorization": "Bearer " + self.cfg.embedding_key.get_secret_value()},
            json={"model": self.name, "input": texts},
        )
        response.raise_for_status()
        records = sorted(response.json()["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in records]

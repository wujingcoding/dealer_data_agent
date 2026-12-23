"""Qdrant 本地模式的索引和 Top K 检索。由 API、命令行重建脚本与学习示例共享。"""
import hashlib
import json

from qdrant_client import QdrantClient, models

from app.config import ROOT
from app.llm.embedding import Encoder
from app.rag.loader import chunks
from app.schemas import Citation


class Retriever:
    """按文档与编码配置标识索引，避免不同向量空间混用。"""

    def __init__(self, cfg, persistent=False):
        """测试默认用内存，应用和构建脚本共享 .local 下的单进程索引。"""
        self.encoder = Encoder(cfg)
        self.docs = list(chunks())
        signature = [self.docs, cfg.embedding, self.encoder.name, cfg.embedding_url, "v1"]
        digest = hashlib.sha256(json.dumps(signature).encode()).hexdigest()[:16]
        self.name = f"dealer_{digest}"
        self.client = QdrantClient(path=str(ROOT / ".local/qdrant")) if persistent else QdrantClient(":memory:")
        if not self.client.collection_exists(self.name) or self.client.count(self.name).count != len(self.docs):
            self.build()

    def build(self):
        """批量写入向量与原文，只重建本版本的教学集合。"""
        vectors = self.encoder.encode([d["section"] + " " + d["text"] for d in self.docs])
        params = models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE)
        if self.client.collection_exists(self.name):
            self.client.delete_collection(self.name)
        self.client.create_collection(self.name, vectors_config=params)
        points = [models.PointStruct(id=i, vector=v, payload=doc)
                  for i, (v, doc) in enumerate(zip(vectors, self.docs, strict=True))]
        self.client.upsert(self.name, points=points)

    def search(self, question, k=3):
        """返回带出处的相似段落，无匹配时交给问答节点说明证据不足。"""
        query = self.encoder.encode([question])[0]
        threshold = 0.09 if self.encoder.cfg.embedding == "hash" else 0.48
        result = self.client.query_points(self.name, query=query, limit=k, score_threshold=threshold)
        return [Citation(score=round(hit.score, 4), **hit.payload) for hit in result.points]

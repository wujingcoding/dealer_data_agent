"""检查知识切分、索引及检索引用。依赖离线 Qdrant，供 pytest 运行。"""
from app.config import Settings
from app.rag.loader import chunks
from app.rag.retriever import Retriever


def test_retrieve_source():
    """检索命中的文本应能在原始文档片段中找到。"""
    index = Retriever(Settings())
    docs = {doc["chunk_id"]: doc["text"] for doc in chunks()}
    hits = index.search("经销商数量如何统计和去重")
    assert hits[0].source == "business_rules.md"
    assert all(docs[hit.chunk_id] == hit.text for hit in hits)
    assert not index.search("x")
    index.client.close()

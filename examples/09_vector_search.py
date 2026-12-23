"""第九课，在内存 Qdrant 里检索，依赖项目 Retriever，运行后自动释放。"""
from app.config import load_settings
from app.rag.retriever import Retriever


def main():
    """只做检索，逐条打印来源与分数。"""
    index = Retriever(load_settings())
    for hit in index.search("未覆盖和零匹配有什么区别？"):
        print(hit.score, hit.source, hit.section)
    index.client.close()


if __name__ == "__main__":
    main()

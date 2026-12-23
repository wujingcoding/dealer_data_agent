"""在服务停止时运行。使用 Retriever 按当前配置生成项目专属 Qdrant 索引。"""
from app.config import load_settings
from app.rag.retriever import Retriever


def main():
    """创建缺失索引，显示版本和片段数量。"""
    index = Retriever(load_settings(), persistent=True)
    print(index.name, len(index.docs))
    index.client.close()


if __name__ == "__main__":
    main()

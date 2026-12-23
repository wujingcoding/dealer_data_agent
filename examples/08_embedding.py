"""第八课，把短句编码成向量。依赖 Encoder 和 NumPy，运行时读取向量模式。"""
import numpy as np
from app.config import load_settings
from app.llm.embedding import Encoder


def main():
    """比较相似问法与无关文本的余弦相似度。"""
    texts = ["网点数量如何去重", "经销商网点去重规则", "今日天气"]
    vectors = np.array(Encoder(load_settings()).encode(texts))
    unit = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    print(vectors.shape, vectors[0, :8])
    print("余弦相似度", unit @ unit[0])


if __name__ == "__main__":
    main()

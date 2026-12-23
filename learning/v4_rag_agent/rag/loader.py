"""从 Markdown 二级标题切块。使用标准库，供向量索引构建与教程调用。"""
import re

from planner.config import ROOT


def chunks(folder=ROOT / "knowledge", size=320, overlap=40):
    """先按章节，再按滑动窗口切分，保留来源和稳定编号。"""
    if not 0 <= overlap < size:
        raise ValueError("重叠必须小于片段长度")
    for path in sorted(folder.glob("*.md")):
        content = path.read_text(encoding="utf8")
        parts = re.split(r"^## (.+)$", content, flags=re.MULTILINE)
        for chapter, (title, body) in enumerate(zip(parts[1::2], parts[2::2]), 1):
            body = body.strip()
            for offset in range(0, len(body), size - overlap):
                yield dict(source=path.name, section=title.strip(), text=body[offset:offset+size],
                           chunk_id=f"{path.stem}-{chapter}-{offset}")
                if offset + size >= len(body):
                    break

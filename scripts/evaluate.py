"""用标注问题评估整个 HTTP 链路。依赖 FastAPI TestClient，默认仅用独立测试库和离线模式。"""
import argparse
import json
from collections import defaultdict
from statistics import median

from fastapi.testclient import TestClient

from app.config import ROOT, Settings, load_settings
from app.database.connection import open_repository
from app.main import create_app
from app.rag.loader import chunks


def checks(case, result, docs):
    """各指标单独计分，只在题目给出相应标注时检查。"""
    yield "route", result.get("route") == case["route"]
    if "plan" in case:
        plan = result.get("plan") or {}
        yield "parameters", all(plan.get(key) == value for key, value in case["plan"].items())
    if "count" in case:
        yield "count", result.get("count") == case["count"]
    if "rows" in case:
        yield "sql_completed", result.get("status") == "ok" and bool(result.get("sql"))
        yield "rows", (result.get("table") or {}).get("rows") == case["rows"]
    if "source" in case:
        hits = result.get("sources", [])
        yield "hit@3", any(hit["source"] == case["source"] for hit in hits[:3])
        yield "citation_text", bool(hits) and all(docs.get(h["chunk_id"]) == h["text"] for h in hits)


def main():
    """打印逐项分数与失败问题，不把离线分数当成大模型成绩。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--configured", action="store_true", help="使用配置的模型，可能产生 API 费用")
    cfg = load_settings() if parser.parse_args().configured else Settings()
    cfg = cfg.model_copy(update=dict(source="mysql", learning=True))
    repo = open_repository(cfg, "dealer_test")
    cases = json.loads((ROOT / "data/evaluation.json").read_text(encoding="utf8"))
    docs = {item["chunk_id"]: item["text"] for item in chunks()}
    metrics, latency = defaultdict(list), []
    print(cfg.mode, cfg.embedding, len(cases))
    with TestClient(create_app(cfg, repository=repo)) as client:
        for case in cases:
            response = client.post("/api/chat", json={"message": case["question"]})
            latency.append(response.elapsed.total_seconds() * 1000)
            result = response.json()
            for name, ok in checks(case, result, docs):
                metrics[name].append(ok)
                if not ok:
                    print("MISS", name, case["question"])
    for name, scores in metrics.items():
        print(name, f"{sum(scores)}/{len(scores)}")
    print("median ms", round(median(latency), 1))


if __name__ == "__main__":
    main()

"""V1 数据访问契约与合成 JSON 实现。使用 Pydantic，由应用或测试创建。"""
from pathlib import Path
from planner.config import ROOT

from schemas import Dataset, Dealer, Plan


class Store:
    """用本地合成样本演示 V1 的筛选。"""

    synthetic = True

    def __init__(self, path: Path = ROOT / "data/dealers.json"):
        """加载并校验快照。"""
        dataset = Dataset.model_validate_json(path.read_text(encoding="utf-8"))
        self.version = dataset.version
        self.as_of = dataset.as_of
        self.coverage = dataset.coverage
        self._records = tuple(dataset.records)

    def find(self, plan: Plan) -> list[Dealer]:
        """按国家、品牌、城市和服务类型依次筛选 JSON 记录。"""
        return [
            row for row in self._records
            if row.country_code == plan.country_code
            and (not plan.brands or row.brand in plan.brands)
            and (not plan.city or row.city.casefold() == plan.city.casefold())
            and (not plan.outlet_type or row.outlet_type == plan.outlet_type)
        ]

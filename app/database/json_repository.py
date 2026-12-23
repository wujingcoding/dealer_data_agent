"""V1 数据访问契约与合成 JSON 实现。使用 Pydantic，由应用或测试创建。"""
from pathlib import Path
from typing import Protocol

from app.schemas import Dataset, Dealer, Plan


class DealerRepository(Protocol):
    """只需满足这些属性和方法即可替换数据源。"""

    version: str
    as_of: str
    coverage: dict[str, list[str]]

    def find(self, plan: Plan) -> list[Dealer]:
        """筛选原始网点记录。"""
        ...


class JsonDealerRepository:
    """用本地合成样本演示 V1 的筛选。"""

    synthetic = True

    def __init__(self, path: Path):
        """加载并校验快照。"""
        dataset = Dataset.model_validate_json(path.read_text(encoding="utf-8"))
        self.version = dataset.version
        self.as_of = dataset.as_of
        self.coverage = dataset.coverage
        self._records = tuple(dataset.records)

    def find(self, plan: Plan) -> list[Dealer]:
        """对照 SQL 版本理解筛选条件。"""
        return [
            row for row in self._records
            if row.country_code == plan.country_code
            and (not plan.brands or row.brand in plan.brands)
            and (not plan.city or row.city.casefold() == plan.city.casefold())
            and (not plan.outlet_type or row.outlet_type == plan.outlet_type)
        ]

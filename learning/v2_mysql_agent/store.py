"""V2 参数化查询。使用 SQLAlchemy 表和 Dealer 模型，供普通工具及分析节点调用。"""
from collections import defaultdict

from sqlalchemy import select, create_engine
from lab.instance import connect
from lab.models import coverage, outlets, snapshots
from schemas import Dealer


class Store:
    """一次启动使用同一快照，保证展示的日期、覆盖和记录一致。"""

    def __init__(self, database="dealer_learning"):
        """选择最近快照，预先读取该批次覆盖的市场。"""
        self.engine = create_engine("mysql+pymysql://", creator=lambda: connect(database))
        self.coverage = defaultdict(list)
        with self.engine.connect() as conn:
            latest = select(snapshots).order_by(snapshots.c.as_of.desc(), snapshots.c.snapshot_id.desc())
            row = conn.execute(latest.limit(1)).one()
            self.snapshot_id, self.version, self.as_of = row.snapshot_id, row.version, row.as_of
            self.synthetic = row.source == "synthetic"
            markets = select(coverage).where(coverage.c.snapshot_id == self.snapshot_id,
                                             coverage.c.is_covered == 1)
            for item in conn.execute(markets.order_by(coverage.c.brand)):
                self.coverage[item.country_code].append(item.brand)

    def find(self, plan):
        """值通过绑定参数传入，字段名由代码固定。"""
        c = outlets.c
        query = select(*(c[name] for name in Dealer.model_fields)).where(
            c.snapshot_id == self.snapshot_id, c.country_code == plan.country_code,
            c.brand.in_(plan.brands or self.coverage[plan.country_code]),
        )
        if plan.city:
            query = query.where(c.city == plan.city)
        if plan.outlet_type:
            query = query.where(c.outlet_type == plan.outlet_type)
        with self.engine.connect() as conn:
            rows = conn.execute(query.order_by(c.id)).mappings()
            return [Dealer.model_validate(row) for row in rows]

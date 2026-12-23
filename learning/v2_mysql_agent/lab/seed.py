"""初始化两个独立 MySQL 教学库。由终端调用，用 SQLAlchemy 写入固定随机种子的合成样本。"""
from random import Random

from sqlalchemy import create_engine, select

from planner.config import ROOT
from lab.instance import DATABASES, connect
from lab.models import VIEW, coverage, metadata, outlets, snapshots
from schemas import Dataset, Dealer


def samples():
    """保留 V1 边界样本，为意大利市场补充可复现的城市分布与服务组合。"""
    data = Dataset.model_validate_json((ROOT / "data/dealers.json").read_text(encoding="utf8"))
    rng = Random(2026)
    data.coverage["IT"] = ["BYD", "MG"]
    cities = ["罗马", "米兰", "都灵", "威尼斯", "佛罗伦萨", "那不勒斯", "博洛尼亚", "热那亚"]
    for i in range(180):
        city, brand = rng.choice(cities), rng.choice(data.coverage["IT"])
        kinds = rng.choice([["sales"], ["sales"], ["service"], ["sales", "service"]])
        for kind in kinds:
            data.records.append(Dealer(
                outlet_id=f"IT-{i:03d}", country_code="IT", brand=brand, city=city,
                name=f"{city}{brand}教学店{i:03d}", address=f"样本街道{i}号", outlet_type=kind,
            ))
    return data


def seed(engine, data):
    """创建缺失的教学表。已有快照则跳过数据插入，可重复运行。"""
    metadata.create_all(engine)
    markets = [
        dict(snapshot_id=1, country_code=country, brand=brand, is_covered=1)
        for country, brands in data.coverage.items() for brand in brands
    ]
    with engine.begin() as conn:
        conn.exec_driver_sql(VIEW.replace("CREATE VIEW", "CREATE OR REPLACE SQL SECURITY INVOKER VIEW"))
        if conn.execute(select(snapshots.c.snapshot_id).limit(1)).first():
            print("已有快照，保留现有样本。")
            return
        conn.execute(snapshots.insert(), dict(snapshot_id=1, version=data.version + "-mysql",
                                              as_of=data.as_of, source="synthetic"))
        conn.execute(coverage.insert(), markets)
        conn.execute(outlets.insert(), [dict(snapshot_id=1, **r.model_dump()) for r in data.records])
        print("已导入服务记录数", len(data.records))


def initialize():
    """管理账号仅初始化项目内的学习库和测试库。"""
    for name in DATABASES:
        print(name)
        engine = create_engine("mysql+pymysql://", creator=lambda: connect(name, admin=True))
        try:
            seed(engine, samples())
        finally:
            engine.dispose()


if __name__ == "__main__":
    initialize()

"""用 SQLAlchemy Core 定义教学表与去重视图，由初始化脚本和查询层共用。"""
from sqlalchemy import Column, Integer, MetaData, String, Table

metadata = MetaData()
snapshots = Table(
    "data_snapshots", metadata,
    Column("snapshot_id", Integer, primary_key=True),
    Column("version", String(64)), Column("as_of", String(10)), Column("source", String(64)),
)
coverage = Table(
    "data_coverage", metadata,
    Column("snapshot_id", Integer, primary_key=True),
    Column("country_code", String(8), primary_key=True),
    Column("brand", String(48), primary_key=True),
    Column("is_covered", Integer),
)
outlets = Table(
    "dealer_outlets", metadata,
    Column("id", Integer, primary_key=True),
    Column("snapshot_id", Integer, nullable=False),
    Column("outlet_id", String(64)), Column("country_code", String(8)),
    Column("brand", String(48)), Column("city", String(80)),
    Column("name", String(200)), Column("address", String(500)),
    Column("outlet_type", String(16)),
)

# 先按物理网点聚合，再统计服务能力。不能把销售与售后两条记录当两家店。
VIEW = """
CREATE VIEW dealer_outlets_view AS
SELECT snapshot_id, country_code, brand, outlet_id, city,
       MAX(CASE WHEN outlet_type='service' THEN 1 ELSE 0 END) AS has_service,
       MAX(CASE WHEN outlet_type='sales' THEN 1 ELSE 0 END) AS has_sales
FROM dealer_outlets
GROUP BY snapshot_id, country_code, brand, outlet_id, city
"""

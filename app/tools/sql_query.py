"""在固定快照的 MySQL 子集上执行分析。依赖 SQLAlchemy、受限生成器，由图的分析节点调用。"""
import asyncio

from sqlalchemy import bindparam, text
from sqlalchemy.exc import SQLAlchemyError

from app.schemas import Reply, Table
from app.text_to_sql.generator import generate
from app.text_to_sql.schema import COLUMNS, DESCRIPTIONS
from app.text_to_sql.validator import UnsafeSQL
from app.tools.dealer_query import METHOD, metadata

SCOPE = """WITH scoped_outlets AS (
    SELECT city, brand, has_service, has_sales,
           (brand = :first) AS first_brand, (brand = :second) AS second_brand
    FROM dealer_outlets_view
    WHERE snapshot_id = :snapshot AND country_code = :country AND brand IN :brands
      AND (:city IS NULL OR city = :city)
      AND (:kind IS NULL OR (:kind = 'sales' AND has_sales = 1)
                         OR (:kind = 'service' AND has_service = 1))
)
"""


def run_analysis(repo, plan, sql):
    """程序绑定查询范围，模型只能操作已过滤的逻辑表。"""
    brands = plan.brands or repo.coverage[plan.country_code]
    params = dict(snapshot=repo.snapshot_id, country=plan.country_code, brands=brands,
                  city=plan.city, kind=plan.outlet_type, first=brands[0], second=brands[-1])
    statement = text(SCOPE + sql).bindparams(bindparam("brands", expanding=True))
    with repo.engine.connect() as conn:
        rows = [list(row) for row in conn.execute(statement, params).fetchmany(50)]
    if plan.action == "rate":
        rows = [] if not rows or rows[0][0] is None else [[float(rows[0][0])]]
    if plan.action == "gap":
        rows = [[city, int(a), int(b), int(diff)] for city, a, b, diff in rows]
    columns = COLUMNS.get(plan.action, ["城市", *brands, "差值"])
    return Table(columns=columns, rows=rows)


async def analyze(repo, plan, question, model, steps):
    """记录生成与校验步骤，回答中的数字只取自结果表。"""
    meta = dict(plan=plan, **metadata(repo))
    if not hasattr(repo, "engine"):
        return Reply(status="unsupported", answer="城市排名等分析请启用独立 MySQL 教学实例。", **meta)
    try:
        sql = await generate(plan, question, model, steps)
        steps.append("SQLGlot 结构校验通过")
        table = await asyncio.to_thread(run_analysis, repo, plan, sql)
    except UnsafeSQL:
        return Reply(status="unsupported", answer="生成的 SQL 未通过校验，未执行。", **meta)
    except SQLAlchemyError:
        return Reply(status="unsupported", answer="查询失败，请检查教学实例和视图。", **meta)
    steps.append("MySQL 只读聚合")
    label = DESCRIPTIONS[plan.action]
    answer = f"{label}，返回 {len(table.rows)} 行。" if table.rows else "当前范围没有匹配网点。"
    if plan.action == "rate" and table.rows:
        answer = f"{label}为 {table.rows[0][0]:g}%。"
    return Reply(status="ok", answer=answer, sql=SCOPE + sql, table=table, method=METHOD, **meta)

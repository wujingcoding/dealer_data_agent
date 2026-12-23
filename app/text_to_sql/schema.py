"""定义分析任务及允许的句式。无数据库依赖，由生成器、校验器与离线演示共用。"""
SCHEMA = """
MySQL 8，仅能从 scoped_outlets 读取，一行代表一个品牌物理网点。
city 城市，brand 品牌，has_service 是否售后（0/1），has_sales 是否销售（0/1），
first_brand、second_brand 分别表示是否属于第一个或第二个比较品牌（0/1）。
系统已限定快照、国家、品牌、城市和类型。不要添加 WHERE，不要查询其他表。
"""
# 约束教学范围。复杂度来自聚合、HAVING、差值与排序，不开放任意 SQL。
TEMPLATES = {
    "top": """SELECT city, COUNT(*) AS total FROM scoped_outlets
              GROUP BY city ORDER BY total DESC, city ASC LIMIT {limit}""",
    "both": """SELECT city, COUNT(*) AS total FROM scoped_outlets GROUP BY city
               HAVING COUNT(DISTINCT brand) = 2 ORDER BY city ASC LIMIT 50""",
    "gap": """SELECT city, SUM(first_brand) AS a, SUM(second_brand) AS b,
              SUM(first_brand) - SUM(second_brand) AS gap_value FROM scoped_outlets
              GROUP BY city ORDER BY gap_value DESC, city ASC LIMIT 50""",
    "rate": """SELECT ROUND(AVG(has_service) * 100, 2) AS pct FROM scoped_outlets LIMIT 1""",
}
COLUMNS = {"top": ["城市", "网点数"], "both": ["城市", "两品牌网点总数"], "rate": ["售后占比 (%)"]}
DESCRIPTIONS = {"top": "按网点数量排名的城市", "both": "两个品牌都设有网点的城市",
                "gap": "各城市网点差值（前一品牌减后一品牌）", "rate": "售后网点占全部网点的比例"}


def template(plan):
    """按动作和已校验的 Top N 生成离线参考查询。"""
    return TEMPLATES[plan.action].format(limit=plan.limit)

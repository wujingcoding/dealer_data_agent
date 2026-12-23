"""普通数据查询。使用仓库筛选和 Python 去重，由工作流的 query_data 节点调用。"""
from schemas import Reply, Table

COUNTRIES = {"DE": "德国", "FR": "法国", "ES": "西班牙", "GB": "英国", "IT": "意大利"}
TYPES = {"sales": "销售", "service": "售后"}
METHOD = "按国家、品牌和物理网点 ID 去重，同一品牌网点的销售和售后合计一次。"


def metadata(repo):
    """把来源标记与查询绑定，避免把演示数字误读为市场事实。"""
    return dict(version=repo.version, as_of=repo.as_of, synthetic=repo.synthetic)


def coverage_issue(repo, plan):
    """缺少市场或品牌覆盖时返回原因，不能把未知误报成零。"""
    brands = repo.coverage.get(plan.country_code, [])
    missing = [b for b in plan.brands or [] if b not in brands]
    if not brands or missing:
        country = COUNTRIES.get(plan.country_code, plan.country_code)
        return f"当前数据未覆盖 {country} {'、'.join(missing)}，无法判断数量。"


def get_coverage(repo):
    """列出当前版本可查询的市场。"""
    rows = [[COUNTRIES.get(c, c), "、".join(b)] for c, b in sorted(repo.coverage.items())]
    return Table(columns=["市场", "品牌"], rows=rows)


def list_dealers(outlets):
    """同一家店合并服务类型，明细最多展示五十条。"""
    rows = []
    for group in list(outlets.values())[:50]:
        first = group[0]
        kinds = "、".join(sorted({TYPES[r.outlet_type] for r in group}))
        rows.append([first.brand, first.city, first.name, first.address, kinds])
    return Table(columns=["品牌", "城市", "网点名称", "地址", "匹配类型"], rows=rows)


def compare_brands(outlets, plan):
    """固定每个品牌的列顺序，缺失的城市交叉项显示零。"""
    brands = plan.brands
    counts = {} if plan.group_by_city else {"全部": dict.fromkeys(brands, 0)}
    for group in outlets.values():
        row = group[0]
        key = row.city if plan.group_by_city else "全部"
        counts.setdefault(key, dict.fromkeys(brands, 0))[row.brand] += 1
    if plan.group_by_city:
        rows = [[key, *counts[key].values()] for key in sorted(counts)]
        return Table(columns=["城市", *brands], rows=rows)
    return Table(columns=["品牌", "网点数"], rows=list(counts["全部"].items()))


def group_by_city(outlets):
    """按城市计数并按数量从多到少排序。"""
    counts = {}
    for group in outlets.values():
        city = group[0].city
        counts[city] = counts.get(city, 0) + 1
    rows = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return Table(columns=["城市", "网点数"], rows=rows)


def count_dealers(repo, plan):
    """以物理网点为键保留原始记录组，键的个数就是网点数。"""
    outlets = {}
    for row in repo.find(plan):
        key = (row.country_code, row.brand, row.outlet_id)
        outlets.setdefault(key, []).append(row)
    return outlets


def execute_query(repo, plan):
    """根据动作生成数量或表格，所有数字遵循相同去重规则。"""
    meta = dict(plan=plan, **metadata(repo))
    if plan.action == "coverage":
        return Reply(status="ok", answer="当前覆盖的市场和品牌", table=get_coverage(repo), **meta)
    issue = coverage_issue(repo, plan)
    if issue:
        return Reply(status="uncovered", answer=issue, **meta)
    outlets = count_dealers(repo, plan)
    table = None
    if plan.action == "list":
        table = list_dealers(outlets)
    elif plan.action == "compare":
        table = compare_brands(outlets, plan)
    elif plan.group_by_city:
        table = group_by_city(outlets)
    label = " · ".join(filter(None, [COUNTRIES.get(plan.country_code, plan.country_code),
                                     "、".join(plan.brands or []) or "已覆盖品牌",
                                     plan.city, TYPES.get(plan.outlet_type, "全部类型")]))
    answer = f"{label}，共 {len(outlets)} 个网点。"
    if plan.action == "list" and len(outlets) > 50:
        answer += "仅显示前 50 个。"
    return Reply(status="ok", answer=answer, table=table, count=len(outlets), method=METHOD, **meta)

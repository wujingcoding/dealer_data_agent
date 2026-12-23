"""把模型决策转成程序可执行的分支，依赖查询计划，由校验节点调用。"""
ANALYSIS = {"top", "gap", "both", "rate"}


def missing_condition(query):
    """检查执行所需的业务参数，缺失时向用户追问。"""
    if not query.action:
        return "你想查询网点数量、地址，还是比较品牌？"
    if query.action != "coverage" and not query.country_code:
        return "请问要查询哪个国家？"
    if query.action == "compare" and len(query.brands or []) < 2:
        return "请再提供一个需要比较的品牌。"
    if query.action in {"gap", "both"} and len(query.brands or []) != 2:
        return "请指定两个需要比较的品牌。"


def route(query, knowledge):
    """数据动作确定执行工具，解释需求决定是否追加检索。"""
    if knowledge:
        return "hybrid"
    return "text_to_sql" if query.action in ANALYSIS else "parameter_query"

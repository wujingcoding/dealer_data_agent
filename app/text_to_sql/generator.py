"""离线渲染或让 Qwen 生成受限 SQL。由 SQL 工具调用，依赖模型适配器和 AST 校验。"""
from app.schemas import Schema
from app.text_to_sql.schema import SCHEMA, TEMPLATES, template
from app.text_to_sql.validator import UnsafeSQL, validate_sql


class Candidate(Schema):
    """模型只能返回一条 SQL 候选。"""

    sql: str


async def generate(plan, question, model, steps):
    """最多两次纠错，只反馈受控的校验提示，不返回数据库内部信息。"""
    if model is None:
        steps.append("离线模板生成 SQL")
        return validate_sql(template(plan), plan)
    prompt = SCHEMA + "按分析任务选择下面一种结构，替换 limit 数值，保留字段别名，不加分号。"
    data = {"question": question, "task": plan.action, "limit": plan.limit, "patterns": TEMPLATES}
    for attempt in range(3):
        steps.append(f"模型生成 SQL · 第 {attempt + 1} 次")
        candidate = await model.ask(prompt, data, Candidate, "submit_sql")
        try:
            return validate_sql(candidate.sql, plan)
        except UnsafeSQL as error:
            if attempt == 2 or not candidate.sql.strip().lower().startswith("select "):
                raise
            data["feedback"] = str(error)
            data["required_pattern"] = template(plan)
            steps.append("候选未通过，按校验提示修正")

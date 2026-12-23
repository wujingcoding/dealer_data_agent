"""用 SQLGlot 校验模型候选语句。分析执行前比较完整语法树，不执行原始文本。"""
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.text_to_sql.schema import template


class UnsafeSQL(ValueError):
    """表示超出教学 SQL 能力范围的查询。"""


def validate_sql(sql, plan):
    """只允许单条与目标分析结构等价的 SELECT，重新序列化后交给执行器。"""
    if len(sql) > 2000 or any(token in sql for token in ("/*", "--", "#", ";", "@", "\\")):
        raise UnsafeSQL("仅允许不带注释及分号的单条 SELECT。")
    try:
        statements = sqlglot.parse(sql, read="mysql")
    except (SqlglotError, RecursionError) as error:
        raise UnsafeSQL("无法解析 MySQL 语句。") from error
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise UnsafeSQL("仅支持单条只读分析。")
    query = statements[0]
    expected = sqlglot.parse_one(template(plan), read="mysql")
    if query != expected:
        raise UnsafeSQL("聚合、字段、排序或范围不符合该动作的限定结构。")
    return expected.sql(dialect="mysql")

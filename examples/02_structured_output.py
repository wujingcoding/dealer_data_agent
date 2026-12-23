"""第二课，使用 Pydantic 验证模拟 JSON。运行本模块，不需要网络。"""
from app.schemas import Decision


def main():
    """查看生成给模型的字段定义和解析后的强类型参数。"""
    raw = '{"intent":"new","changes":{"country_code":"DE","brands":["BYD"],"action":"count"}}'
    print(Decision.model_json_schema()["properties"])
    result = Decision.model_validate_json(raw)
    print(result.changes.model_dump(exclude_unset=True))


if __name__ == "__main__":
    main()

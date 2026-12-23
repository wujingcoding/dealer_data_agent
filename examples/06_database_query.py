"""第六课，执行参数化查询。依赖已启动和导入样本的教学 MySQL，独立运行。"""
from app.config import Settings
from app.database.connection import open_repository
from app.schemas import Plan
from app.tools.dealer_query import execute_query


def main():
    """对照原始记录数与物理网点数。"""
    repo = open_repository(Settings(source="mysql"))
    plan = Plan(action="count", country_code="DE", brands=["BYD"])
    print("服务记录", len(repo.find(plan)))
    print(execute_query(repo, plan).answer)
    repo.engine.dispose()


if __name__ == "__main__":
    main()

"""由 API 和教学脚本创建数据仓库。SQLAlchemy 只通过本项目实例连接工厂连接 MySQL。"""
from sqlalchemy import create_engine

from app.config import ROOT
from app.database.instance import connect
from app.database.json_repository import JsonDealerRepository
from app.database.sql_repository import SqlDealerRepository

SAMPLE = ROOT / "data/demo_dealers.json"


def open_repository(settings, database="dealer_learning"):
    """V1 从 JSON 加载，V2 起只连接项目的 MySQL 只读账号。"""
    if settings.source == "json":
        return JsonDealerRepository(SAMPLE)
    engine = create_engine("mysql+pymysql://", creator=lambda: connect(database), pool_pre_ping=True)
    return SqlDealerRepository(engine)

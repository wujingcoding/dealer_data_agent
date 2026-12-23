"""限定教学实例的身份与连接位置。依赖 PyMySQL，供实例脚本及 SQLAlchemy 连接工厂使用。"""
import json
from pathlib import Path

import pymysql

from app.config import ROOT

HOME = ROOT / ".local"
DATA = HOME / "mysql"
PID = HOME / "mysql.pid"
CONFIG = HOME / "instance.json"
INIT = HOME / "bootstrap.sql"
DATABASES = ("dealer_learning", "dealer_test")


def settings():
    """读取项目自己的随机口令，拒绝目录重定向及非教学端口。"""
    if HOME.resolve() != ROOT / ".local" or DATA.resolve() != HOME / "mysql":
        raise RuntimeError("教学目录不能指向项目外部。")
    if not CONFIG.exists():
        raise RuntimeError("请先执行 uv run python -m scripts.mysql_instance start")
    cfg = json.loads(CONFIG.read_text(encoding="utf8"))
    if not 10240 <= cfg["port"] <= 65535:
        raise ValueError("请选择 10240 到 65535 的独立教学端口。")
    return cfg


def connect(database="dealer_learning", admin=False):
    """只连接项目启动并验证过的本机独立进程，先核实数据目录，再选择库。"""
    cfg = settings()
    if not PID.exists() or database not in DATABASES:
        raise RuntimeError("独立教学实例未启动或库名不在教学范围。")
    db = pymysql.connect(host="127.0.0.1", port=cfg["port"], connect_timeout=2,
                         read_timeout=8, charset="utf8mb4", user="root" if admin else "dealer_reader",
                         password=cfg["root" if admin else "reader"])
    with db.cursor() as cursor:
        cursor.execute("SELECT @@datadir, @@pid_file")
        folder, pid_file = cursor.fetchone()
        if Path(folder).resolve() != DATA.resolve() or Path(pid_file).resolve() != PID.resolve():
            db.close()
            raise RuntimeError("未匹配本项目实例。")
        db.select_db(database)
        if not admin:
            cursor.execute("SET SESSION TRANSACTION READ ONLY")
            cursor.execute("SET SESSION MAX_EXECUTION_TIME=3000")
    return db

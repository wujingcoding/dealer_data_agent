"""管理 Windows 独立教学实例。依赖 MySQL 8 与 PyMySQL，由终端调用，文件仅放 .local。"""
import argparse
import json
import secrets
import shutil
import socket
import subprocess
import time

import pymysql
from lab.seed import initialize

from lab.instance import CONFIG, DATA, DATABASES, HOME, INIT, PID, connect, settings


def configure(port):
    """首次生成项目专属凭据，永不覆盖已有配置。"""
    HOME.mkdir(exist_ok=True)
    if HOME.resolve() != HOME:
        raise RuntimeError("请使用真实的 .local 目录。")
    if not CONFIG.exists():
        cfg = dict(port=port, root=secrets.token_hex(24), reader=secrets.token_hex(24))
        with CONFIG.open("x", encoding="utf8") as file:
            json.dump(cfg, file)
    return settings()


def prepare(executable, cfg):
    """仅在新的空数据目录初始化，首启设置管理员和只读账号。"""
    if DATA.exists():
        return
    if not all(cfg[key].isalnum() for key in ("root", "reader")):
        raise ValueError("教学实例密码应为随机字母数字串。")
    subprocess.run([executable, "--no-defaults", "--initialize-insecure", f"--datadir={DATA}",
                    "--console"], cwd=HOME, check=True)
    lines = [f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{cfg['root']}';",
             f"CREATE USER IF NOT EXISTS 'dealer_reader'@'127.0.0.1' IDENTIFIED BY '{cfg['reader']}';"]
    for name in DATABASES:
        lines.append(f"CREATE DATABASE IF NOT EXISTS {name} CHARACTER SET utf8mb4;")
        escaped = name.replace("_", r"\_")
        lines.append(f"GRANT SELECT ON `{escaped}`.* TO 'dealer_reader'@'127.0.0.1';")
    INIT.write_text("\n".join(lines) + "\n", encoding="ascii")


def launch(executable, port):
    """启动隐藏的独立进程，不注册服务，不加载系统配置。"""
    args = [executable, "--no-defaults", f"--datadir={DATA}", "--bind-address=127.0.0.1",
            "--no-monitor", "--mysqlx=OFF", "--skip-log-bin", "--secure-file-priv=NULL",
            f"--port={port}", f"--pid-file={PID}", f"--log-error={HOME / 'mysql.log'}",
            "--innodb-buffer-pool-size=64M", "--performance-schema=OFF"]
    if INIT.exists():
        args.append(f"--init-file={INIT}")
    return subprocess.Popen(args, cwd=HOME, creationflags=subprocess.CREATE_NO_WINDOW,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start(cfg):
    """检查空闲端口，仅在自己启动的进程写出 PID 后才进行就绪探测。"""
    executable = shutil.which("mysqld")
    if not executable:
        raise SystemExit("请将 MySQL 8 的 bin 目录加入 PATH。")
    if PID.exists():
        raise SystemExit("已有 PID，请先使用 status 检查。")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", cfg["port"]))
    prepare(executable, cfg)
    process = launch(executable, cfg["port"])
    for _ in range(120):
        time.sleep(0.5)
        if process.poll() is not None:
            break
        if PID.exists() and PID.read_text().strip() == str(process.pid):
            try:
                connect().close()
            except pymysql.err.OperationalError:
                continue
            INIT.unlink(missing_ok=True)
            print("Dealer MySQL ready", cfg["port"])
            return
    raise SystemExit("未就绪，请检查 .local/mysql.log。")


def stop():
    """仅在双重路径校验成功后请求本实例正常关机。"""
    with connect(admin=True) as db:
        with db.cursor() as cursor:
            cursor.execute("SHUTDOWN")
    for _ in range(60):
        if not PID.exists():
            print("教学实例已关闭。")
            return
        time.sleep(0.5)
    raise SystemExit("尚未完成关闭，请检查日志。")


def ensure_ready(port=33403):
    """由 main.py 或命令行入口调用，配置、验证并按需初始化本课实例。"""
    cfg = configure(port)
    if PID.exists():
        connect().close()
        print("已验证当前版本的教学实例。")
    else:
        start(cfg)
    initialize()


def main():
    """解析管理命令，start 可以第一次直接使用。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["config", "start", "stop", "status"])
    parser.add_argument("--port", type=int, default=33403, help="仅首次配置生效")
    args = parser.parse_args()
    if args.command == "stop":
        stop()
    elif args.command == "status":
        if not PID.exists():
            print("教学实例未启动。")
            return
        connect().close()
        INIT.unlink(missing_ok=True)
        print("教学实例运行中", settings()["port"])
    elif args.command == "start":
        ensure_ready(args.port)
    else:
        print("教学端口", configure(args.port)["port"])



if __name__ == "__main__":
    main()

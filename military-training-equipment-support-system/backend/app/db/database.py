import hashlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from app.core.config import DATA_DIR, DB_PATH


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def database_status() -> dict:
    return {
        "path": str(DB_PATH),
        "exists": DB_PATH.exists(),
    }


def init_db(reset: bool = False) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    with get_connection() as conn:
        create_schema(conn)
        seed_initial_data(conn)


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS roles (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL,
            role_code TEXT NOT NULL,
            unit_id INTEGER,
            personnel_id INTEGER,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(role_code) REFERENCES roles(code)
        );

        CREATE TABLE IF NOT EXISTS operation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT,
            detail TEXT,
            ip TEXT,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )


def table_count(conn: sqlite3.Connection, table: str) -> int:
    row = conn.execute(f"SELECT COUNT(*) AS count FROM {table}").fetchone()
    return int(row["count"])


def seed_initial_data(conn: sqlite3.Connection) -> None:
    now = datetime.utcnow().isoformat(timespec="seconds")

    if table_count(conn, "roles") == 0:
        roles = [
            ("admin", "系统管理员", "管理用户、角色、单位、字典、系统配置和操作日志", now),
            ("training_admin", "训练管理员", "管理训练科目、训练计划、训练任务、成绩规则和训练统计", now),
            ("equipment_admin", "装备管理员", "管理装备台账、装备状态、使用审批、检查记录和维修流转", now),
            ("unit_leader", "分队负责人", "接收训练任务、组织人员参训、提交完成情况和异常说明", now),
            ("trainee", "参训人员", "查看个人训练任务、确认参训、查看个人成绩", now),
            ("maintainer", "维修人员", "接收维修工单、记录维修过程、提交维修结果和附件", now),
        ]
        conn.executemany(
            "INSERT INTO roles(code, name, description, created_at) VALUES (?, ?, ?, ?)",
            roles,
        )

    if table_count(conn, "users") == 0:
        users = [
            ("admin", "admin123", "系统管理员", "admin"),
            ("training", "training123", "训练管理员", "training_admin"),
            ("equipment", "equipment123", "装备管理员", "equipment_admin"),
            ("leader", "leader123", "分队负责人", "unit_leader"),
            ("soldier", "soldier123", "参训人员", "trainee"),
            ("repair", "repair123", "维修人员", "maintainer"),
        ]
        conn.executemany(
            """
            INSERT INTO users(username, password_hash, display_name, role_code, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'active', ?, ?)
            """,
            [(username, hash_password(password), display_name, role_code, now, now) for username, password, display_name, role_code in users],
        )


def get_db_path() -> Path:
    return DB_PATH

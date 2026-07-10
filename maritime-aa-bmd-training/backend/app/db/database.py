import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from app.core.config import DATA_DIR, DB_PATH
from app.core.security import hash_password


@contextmanager
def get_conn():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(row) for row in rows]


def init_db(reset: bool = False):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    with get_conn() as conn:
        create_schema(conn)
        migrate_schema(conn)
        seed_data(conn)


def create_schema(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS roles (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL,
            role_code TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            FOREIGN KEY(role_code) REFERENCES roles(code)
        );

        CREATE TABLE IF NOT EXISTS knowledge_docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT NOT NULL,
            is_published INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS qa_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            sources TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'answered',
            related_points TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS study_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            doc_id INTEGER NOT NULL,
            viewed_at TEXT NOT NULL,
            UNIQUE(user_id, doc_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(doc_id) REFERENCES knowledge_docs(id)
        );

        CREATE TABLE IF NOT EXISTS scenarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            objective TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            status TEXT NOT NULL,
            safety_note TEXT NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS scenario_entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            side TEXT NOT NULL,
            x REAL NOT NULL,
            y REAL NOT NULL,
            metadata TEXT NOT NULL,
            FOREIGN KEY(scenario_id) REFERENCES scenarios(id)
        );

        CREATE TABLE IF NOT EXISTS scenario_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id INTEGER NOT NULL,
            event_time INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            FOREIGN KEY(scenario_id) REFERENCES scenarios(id)
        );

        CREATE TABLE IF NOT EXISTS scenario_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            options TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            score INTEGER NOT NULL,
            FOREIGN KEY(scenario_id) REFERENCES scenarios(id)
        );

        CREATE TABLE IF NOT EXISTS evaluation_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            dimension TEXT NOT NULL,
            max_score INTEGER NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evaluation_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            total_score INTEGER NOT NULL,
            detail_json TEXT NOT NULL,
            suggestions TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS training_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            answers TEXT NOT NULL,
            review TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(scenario_id) REFERENCES scenarios(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_type TEXT NOT NULL,
            category TEXT NOT NULL,
            stem TEXT NOT NULL,
            options TEXT NOT NULL,
            answer TEXT NOT NULL,
            analysis TEXT NOT NULL,
            difficulty TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS exam_papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            question_ids TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL,
            total_score INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS exam_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            answers TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS operation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            detail TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )



def column_names(conn, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def migrate_schema(conn):
    qa_columns = column_names(conn, "qa_records")
    if "status" not in qa_columns:
        conn.execute("ALTER TABLE qa_records ADD COLUMN status TEXT NOT NULL DEFAULT 'answered'")
    if "related_points" not in qa_columns:
        conn.execute("ALTER TABLE qa_records ADD COLUMN related_points TEXT NOT NULL DEFAULT '[]'")
def table_count(conn, table: str) -> int:
    return conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]


def seed_data(conn):
    now = datetime.utcnow().isoformat(timespec="seconds")
    if table_count(conn, "roles") == 0:
        conn.executemany(
            "INSERT INTO roles(code, name, description) VALUES (?, ?, ?)",
            [
                ("admin", "管理员", "管理用户、角色、系统数据和审计日志"),
                ("teacher", "教员", "建设训练内容、发布想定、查看学员表现"),
                ("student", "学员", "学习知识、参与训练、参加考试"),
            ],
        )

    if table_count(conn, "users") == 0:
        users = [
            ("admin", "admin123", "系统管理员", "admin"),
            ("teacher", "teacher123", "默认教员", "teacher"),
            ("student", "student123", "默认学员", "student"),
        ]
        conn.executemany(
            "INSERT INTO users(username, password_hash, display_name, role_code, status, created_at) VALUES (?, ?, ?, ?, 'active', ?)",
            [(u, hash_password(p), d, r, now) for u, p, d, r in users],
        )

    if table_count(conn, "knowledge_docs") == 0:
        categories = ["海上防空基础", "反导训练基础", "预警识别流程", "协同通报流程", "想定评估规则"]
        docs = []
        for i in range(1, 11):
            category = categories[(i - 1) % len(categories)]
            docs.append(
                (
                    f"虚构训练知识文档 {i:02d}",
                    category,
                    f"{category} 的训练化摘要，用于 QA 检索和学习复习。",
                    f"本文档为虚构训练资料，介绍 {category} 中的信息识别、流程检查、通报完整性和复盘要点。所有示例均为教学用途，不代表真实装备能力或真实处置方案。",
                    json.dumps([category, "训练", "虚构数据"], ensure_ascii=False),
                    1,
                    now,
                )
            )
        conn.executemany(
            "INSERT INTO knowledge_docs(title, category, summary, content, tags, is_published, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            docs,
        )

    if table_count(conn, "scenarios") == 0:
        scenarios = []
        for i in range(1, 6):
            scenarios.append(
                (
                    f"训练海区 Alpha 想定 {i}",
                    "训练学员在虚构态势下完成信息识别、流程选择、通报组织和复盘分析。",
                    ["初级", "中级", "高级"][(i - 1) % 3],
                    "published",
                    "本想定仅用于教学训练，所有实体、事件和参数均为虚构数据。",
                    2,
                    now,
                )
            )
        conn.executemany(
            "INSERT INTO scenarios(title, objective, difficulty, status, safety_note, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            scenarios,
        )

        for scenario_id in range(1, 6):
            entities = [
                (scenario_id, f"蓝方训练舰-{scenario_id:02d}", "ship", "blue", 20.0, 55.0, json.dumps({"note": "虚构训练平台"}, ensure_ascii=False)),
                (scenario_id, f"训练目标-A{scenario_id}", "air_target", "training", 72.0, 24.0, json.dumps({"track": "虚构航迹"}, ensure_ascii=False)),
                (scenario_id, f"训练目标-B{scenario_id}", "air_target", "training", 82.0, 68.0, json.dumps({"track": "虚构航迹"}, ensure_ascii=False)),
            ]
            conn.executemany(
                "INSERT INTO scenario_entities(scenario_id, name, entity_type, side, x, y, metadata) VALUES (?, ?, ?, ?, ?, ?, ?)",
                entities,
            )
            events = [
                (scenario_id, 0, "start", "想定开始", "进入虚构训练海区，检查初始态势。"),
                (scenario_id, 60, "detect", "发现训练目标", "系统提示出现训练目标，要求完成信息识别。"),
                (scenario_id, 120, "report", "组织通报", "根据教材流程选择通报对象和内容。"),
                (scenario_id, 180, "review", "复盘节点", "提交态势判断和流程复盘。"),
            ]
            conn.executemany(
                "INSERT INTO scenario_events(scenario_id, event_time, event_type, title, description) VALUES (?, ?, ?, ?, ?)",
                events,
            )
            decisions = [
                (
                    scenario_id,
                    "发现训练目标后应优先完成哪项动作？",
                    json.dumps(["记录并核对信息", "直接输出拦截方案", "忽略并等待结束"], ensure_ascii=False),
                    "记录并核对信息",
                    20,
                ),
                (
                    scenario_id,
                    "通报内容应重点包含什么？",
                    json.dumps(["来源、时间、目标特征和不确定性", "真实武器参数", "无关个人判断"], ensure_ascii=False),
                    "来源、时间、目标特征和不确定性",
                    20,
                ),
            ]
            conn.executemany(
                "INSERT INTO scenario_decisions(scenario_id, title, options, correct_option, score) VALUES (?, ?, ?, ?, ?)",
                decisions,
            )

    if table_count(conn, "evaluation_rules") == 0:
        rules = [
            ("信息识别完整性", "identify", 20, "是否完整记录训练目标来源、时间和基础特征。"),
            ("事件响应及时性", "timing", 20, "是否在训练窗口内完成响应。"),
            ("流程选择正确性", "process", 25, "是否选择教材规定的训练流程。"),
            ("通报内容完整性", "report", 20, "通报是否包含必要信息和不确定性。"),
            ("复盘分析质量", "review", 15, "是否能说明判断依据和改进方向。"),
        ]
        conn.executemany("INSERT INTO evaluation_rules(name, dimension, max_score, description) VALUES (?, ?, ?, ?)", rules)

    if table_count(conn, "questions") == 0:
        qtypes = ["single", "multiple", "judge", "short", "scenario"]
        rows = []
        for i in range(1, 81):
            qtype = qtypes[(i - 1) % len(qtypes)]
            options = [] if qtype in ["short", "scenario"] else ["A. 完成信息核对", "B. 输出真实拦截方案", "C. 忽略事件", "D. 记录无关内容"]
            answer = "A" if qtype in ["single", "judge"] else "A,C" if qtype == "multiple" else "围绕训练流程、信息完整性和复盘依据作答。"
            rows.append(
                (
                    qtype,
                    ["海上防空基础", "反导训练基础", "预警识别流程", "协同通报流程"][(i - 1) % 4],
                    f"虚构训练题目 {i:02d}：在教学想定中应如何保持流程合规？",
                    json.dumps(options, ensure_ascii=False),
                    answer,
                    "解析：本题考查训练流程、信息完整性和安全边界，不涉及真实作战方案。",
                    ["易", "中", "难"][(i - 1) % 3],
                )
            )
        conn.executemany(
            "INSERT INTO questions(question_type, category, stem, options, answer, analysis, difficulty) VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )

    if table_count(conn, "exam_papers") == 0:
        papers = [
            ("基础流程测评 A", json.dumps(list(range(1, 21))), 45, 100),
            ("想定评估测评 B", json.dumps(list(range(21, 51))), 60, 100),
            ("综合复盘测评 C", json.dumps(list(range(51, 81))), 75, 100),
        ]
        conn.executemany("INSERT INTO exam_papers(title, question_ids, duration_minutes, total_score) VALUES (?, ?, ?, ?)", papers)

    if table_count(conn, "evaluation_records") == 0:
        records = []
        for i in range(20):
            score = 72 + (i % 21)
            detail = {"identify": 16, "timing": 15 + i % 5, "process": 20, "report": 15, "review": score - 66}
            records.append((1 + i % 5, 3, score, json.dumps(detail, ensure_ascii=False), "建议复习预警识别流程和通报完整性。", (datetime.utcnow() - timedelta(days=i)).isoformat(timespec="seconds")))
        conn.executemany("INSERT INTO evaluation_records(scenario_id, user_id, total_score, detail_json, suggestions, created_at) VALUES (?, ?, ?, ?, ?, ?)", records)

    if table_count(conn, "qa_records") == 0:
        rows = []
        for i in range(1, 11):
            rows.append((3, f"训练问题 {i}: 如何进行流程复盘？", "应依据知识库中的训练流程检查信息完整性、响应时序和复盘依据。", json.dumps([{"id": 1, "title": "虚构训练知识文档 01", "category": "海上防空基础", "snippet": "虚构训练资料片段。"}], ensure_ascii=False), "answered", json.dumps(["流程检查", "信息完整性"], ensure_ascii=False), now))
        conn.executemany("INSERT INTO qa_records(user_id, question, answer, sources, status, related_points, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", rows)





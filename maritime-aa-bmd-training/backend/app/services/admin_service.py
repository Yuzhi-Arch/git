from __future__ import annotations

import csv
import io
from datetime import datetime

from app.db.database import get_conn, rows_to_dicts

EXPORT_TABLES = {
    "users": "SELECT id, username, display_name, role_code, status, created_at FROM users ORDER BY id",
    "knowledge_docs": "SELECT id, title, category, summary, is_published, created_at FROM knowledge_docs ORDER BY id",
    "scenarios": "SELECT id, title, objective, difficulty, status, created_by, created_at FROM scenarios ORDER BY id",
    "evaluation_records": "SELECT id, scenario_id, user_id, total_score, suggestions, created_at FROM evaluation_records ORDER BY id",
    "exam_records": "SELECT id, paper_id, user_id, score, created_at FROM exam_records ORDER BY id",
    "operation_logs": "SELECT id, user_id, action, target_type, target_id, detail, created_at FROM operation_logs ORDER BY id",
}


def log_operation(user_id: int | None, action: str, target_type: str, target_id: str, detail: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO operation_logs(user_id, action, target_type, target_id, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, action, target_type, target_id, detail, datetime.utcnow().isoformat(timespec="seconds")),
        )


def list_operation_logs(limit: int = 50) -> dict:
    with get_conn() as conn:
        rows = rows_to_dicts(
            conn.execute(
                """
                SELECT l.id, l.user_id, u.display_name, l.action, l.target_type, l.target_id, l.detail, l.created_at
                FROM operation_logs l
                LEFT JOIN users u ON u.id = l.user_id
                ORDER BY l.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        )
    return {"items": rows, "total": len(rows)}


def export_table(table_name: str) -> dict:
    if table_name not in EXPORT_TABLES:
        raise ValueError("不支持导出的表")
    with get_conn() as conn:
        rows = rows_to_dicts(conn.execute(EXPORT_TABLES[table_name]).fetchall())
    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    else:
        output.write("")
    return {"format": "csv", "table": table_name, "content": output.getvalue(), "row_count": len(rows)}

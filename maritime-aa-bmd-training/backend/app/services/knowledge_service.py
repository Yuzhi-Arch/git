from __future__ import annotations

from app.db.database import get_conn, row_to_dict, rows_to_dicts


def _split_tags(value: str) -> list[str]:
    text = value.strip()
    if not text:
        return []
    if text.startswith("["):
        import json

        try:
            return [str(item) for item in json.loads(text)]
        except json.JSONDecodeError:
            return [text]
    return [item.strip() for item in text.split(",") if item.strip()]


def record_study(user_id: int, doc_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO study_records(user_id, doc_id, viewed_at)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT(user_id, doc_id) DO UPDATE SET viewed_at = excluded.viewed_at
            """,
            (user_id, doc_id),
        )


def list_categories(user_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = rows_to_dicts(
            conn.execute(
                """
                SELECT
                    k.category AS category,
                    COUNT(k.id) AS doc_count,
                    COUNT(s.id) AS studied_count
                FROM knowledge_docs k
                LEFT JOIN study_records s ON s.doc_id = k.id AND s.user_id = ?
                WHERE k.is_published = 1
                GROUP BY k.category
                ORDER BY k.category
                """,
                (user_id,),
            ).fetchall()
        )
    return rows


def list_knowledge(user_id: int, query: str = "", category: str = "") -> dict:
    sql = """
        SELECT
            k.id,
            k.title,
            k.category,
            k.summary,
            k.tags,
            k.created_at,
            CASE WHEN s.id IS NULL THEN 0 ELSE 1 END AS studied
        FROM knowledge_docs k
        LEFT JOIN study_records s ON s.doc_id = k.id AND s.user_id = ?
        WHERE k.is_published = 1
    """
    params: list = [user_id]
    if query:
        sql += " AND (k.title LIKE ? OR k.summary LIKE ? OR k.content LIKE ? OR k.tags LIKE ?)"
        like = f"%{query}%"
        params.extend([like, like, like, like])
    if category:
        sql += " AND k.category = ?"
        params.append(category)
    sql += " ORDER BY k.category, k.id"

    with get_conn() as conn:
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
    for row in rows:
        row["studied"] = bool(row["studied"])
        row["tags"] = _split_tags(row["tags"])
    return {"items": rows, "total": len(rows), "categories": list_categories(user_id)}


def get_knowledge_detail(user_id: int, doc_id: int, mark_viewed: bool = True) -> dict:
    if mark_viewed:
        record_study(user_id, doc_id)
    with get_conn() as conn:
        doc = row_to_dict(
            conn.execute(
                """
                SELECT
                    k.*,
                    CASE WHEN s.id IS NULL THEN 0 ELSE 1 END AS studied
                FROM knowledge_docs k
                LEFT JOIN study_records s ON s.doc_id = k.id AND s.user_id = ?
                WHERE k.id = ? AND k.is_published = 1
                """,
                (user_id, doc_id),
            ).fetchone()
        )
    if not doc:
        return {}
    doc["studied"] = bool(doc["studied"])
    doc["tags"] = _split_tags(doc["tags"])
    return doc

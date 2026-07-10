from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from app.db.database import get_conn, row_to_dict, rows_to_dicts
from app.services.admin_service import log_operation

DEFAULT_SAFETY_NOTE = "本想定仅用于教学训练，所有实体、事件和参数均为虚构数据。"


def list_scenarios(role_code: str = "student") -> dict:
    with get_conn() as conn:
        rows = rows_to_dicts(conn.execute("SELECT * FROM scenarios ORDER BY id").fetchall())
    if role_code == "student":
        rows = [row for row in rows if row["status"] == "published"]
    return {"items": rows, "total": len(rows)}


def get_scenario_detail(scenario_id: int) -> dict:
    with get_conn() as conn:
        scenario = row_to_dict(conn.execute("SELECT * FROM scenarios WHERE id = ?", (scenario_id,)).fetchone())
        if not scenario:
            return {}
        entities = rows_to_dicts(conn.execute("SELECT * FROM scenario_entities WHERE scenario_id = ?", (scenario_id,)).fetchall())
        events = rows_to_dicts(conn.execute("SELECT * FROM scenario_events WHERE scenario_id = ? ORDER BY event_time", (scenario_id,)).fetchall())
        decisions = rows_to_dicts(conn.execute("SELECT * FROM scenario_decisions WHERE scenario_id = ? ORDER BY id", (scenario_id,)).fetchall())
    for item in entities:
        item["metadata"] = json.loads(item["metadata"])
    for item in decisions:
        item["options"] = json.loads(item["options"])
    return {"scenario": scenario, "entities": entities, "events": events, "decisions": decisions}


def create_scenario(creator_id: int, payload: dict[str, Any]) -> int:
    now = datetime.utcnow().isoformat(timespec="seconds")
    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO scenarios(title, objective, difficulty, status, safety_note, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["title"].strip(),
                payload["objective"].strip(),
                payload.get("difficulty", "初级"),
                payload.get("status", "draft"),
                payload.get("safety_note", DEFAULT_SAFETY_NOTE),
                creator_id,
                now,
            ),
        )
        scenario_id = cursor.lastrowid
        events = payload.get("events", [])
        conn.executemany(
            "INSERT INTO scenario_events(scenario_id, event_time, event_type, title, description) VALUES (?, ?, ?, ?, ?)",
            [
                (
                    scenario_id,
                    int(event.get("event_time", 0)),
                    event.get("event_type", "training"),
                    event["title"].strip(),
                    event.get("description", "").strip(),
                )
                for event in events
            ],
        )
        decisions = payload.get("decisions", [])
        conn.executemany(
            "INSERT INTO scenario_decisions(scenario_id, title, options, correct_option, score) VALUES (?, ?, ?, ?, ?)",
            [
                (
                    scenario_id,
                    decision["title"].strip(),
                    json.dumps(decision.get("options", []), ensure_ascii=False),
                    decision["correct_option"],
                    int(decision.get("score", 10)),
                )
                for decision in decisions
            ],
        )
    log_operation(creator_id, "create", "scenario", str(scenario_id), f"创建虚构想定：{payload['title']}")
    return int(scenario_id)


def submit_training(user_id: int, scenario_id: int, answers: dict[str, str], review: str = "") -> dict:
    detail = get_scenario_detail(scenario_id)
    if not detail:
        return {"status": "not_found", "total_score": 0, "details": [], "suggestions": "想定不存在。"}
    decision_score = 0
    details = []
    for decision in detail["decisions"]:
        answer = answers.get(str(decision["id"]), "")
        correct = answer == decision["correct_option"]
        score = decision["score"] if correct else 0
        decision_score += score
        details.append(
            {
                "decision_id": decision["id"],
                "title": decision["title"],
                "answer": answer,
                "correct_option": decision["correct_option"],
                "correct": correct,
                "score": score,
            }
        )
    review_text = review.strip()
    review_score = 20 if len(review_text) >= 20 else 10 if review_text else 0
    total = min(100, 40 + decision_score + review_score)
    suggestions = "建议继续围绕信息识别、通报完整性和复盘依据进行训练复盘。"
    created_at = datetime.utcnow().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO training_records(scenario_id, user_id, answers, review, status, created_at)
            VALUES (?, ?, ?, ?, 'completed', ?)
            """,
            (scenario_id, user_id, json.dumps(answers, ensure_ascii=False), review_text, created_at),
        )
        conn.execute(
            """
            INSERT INTO evaluation_records(scenario_id, user_id, total_score, detail_json, suggestions, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (scenario_id, user_id, total, json.dumps(details, ensure_ascii=False), suggestions, created_at),
        )
    log_operation(user_id, "submit", "training", str(scenario_id), "提交虚构想定训练并生成评估报告")
    return {
        "status": "completed",
        "scenario": detail["scenario"],
        "total_score": total,
        "details": details,
        "suggestions": suggestions,
        "created_at": created_at,
    }


def list_reports(user_id: int | None = None) -> dict:
    where = ""
    params: list[Any] = []
    if user_id is not None:
        where = "WHERE e.user_id = ?"
        params.append(user_id)
    with get_conn() as conn:
        rows = rows_to_dicts(
            conn.execute(
                f"""
                SELECT e.id, e.scenario_id, s.title AS scenario_title, e.user_id, u.display_name,
                       e.total_score, e.detail_json, e.suggestions, e.created_at
                FROM evaluation_records e
                JOIN scenarios s ON s.id = e.scenario_id
                JOIN users u ON u.id = e.user_id
                {where}
                ORDER BY e.id DESC
                LIMIT 50
                """,
                params,
            ).fetchall()
        )
    for row in rows:
        row["details"] = json.loads(row.pop("detail_json"))
    return {"items": rows, "total": len(rows)}

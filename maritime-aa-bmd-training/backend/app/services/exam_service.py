from __future__ import annotations

import json
from datetime import datetime

from app.db.database import get_conn, row_to_dict, rows_to_dicts
from app.services.admin_service import log_operation


def list_exam_papers() -> list[dict]:
    with get_conn() as conn:
        rows = rows_to_dicts(conn.execute("SELECT * FROM exam_papers ORDER BY id").fetchall())
    return rows


def get_exam_detail(paper_id: int) -> dict:
    with get_conn() as conn:
        paper = row_to_dict(conn.execute("SELECT * FROM exam_papers WHERE id = ?", (paper_id,)).fetchone())
        if not paper:
            return {}
        question_ids = json.loads(paper["question_ids"])
        placeholders = ",".join("?" for _ in question_ids)
        questions = rows_to_dicts(
            conn.execute(f"SELECT * FROM questions WHERE id IN ({placeholders}) ORDER BY id", question_ids).fetchall()
        )
    for question in questions:
        question["options"] = json.loads(question["options"])
    paper["question_ids"] = question_ids
    return {"paper": paper, "questions": questions}


def _score_question(question: dict, answer: str, points: float) -> tuple[float, bool]:
    qtype = question["question_type"]
    expected = question["answer"]
    if qtype in {"single", "judge"}:
        correct = answer == expected
        return (points if correct else 0, correct)
    if qtype == "multiple":
        actual = {part.strip() for part in answer.split(",") if part.strip()}
        wanted = {part.strip() for part in expected.split(",") if part.strip()}
        correct = actual == wanted
        return (points if correct else 0, correct)
    return (0, False)


def submit_exam(user_id: int, paper_id: int, answers: dict[str, str]) -> dict:
    detail = get_exam_detail(paper_id)
    if not detail:
        return {"status": "not_found", "score": 0, "details": [], "summary": "试卷不存在。"}
    paper = detail["paper"]
    questions = detail["questions"]
    points = paper["total_score"] / len(questions) if questions else 0
    total = 0.0
    rows = []
    weak_categories = []
    for question in questions:
        answer = answers.get(str(question["id"]), "")
        score, correct = _score_question(question, answer, points)
        total += score
        if not correct:
            weak_categories.append(question["category"])
        rows.append(
            {
                "question_id": question["id"],
                "category": question["category"],
                "question_type": question["question_type"],
                "answer": answer,
                "correct_answer": question["answer"],
                "correct": correct,
                "score": round(score, 1),
                "analysis": question["analysis"],
            }
        )
    score_value = round(total, 1)
    summary = "薄弱点：" + ("、".join(sorted(set(weak_categories))[:5]) if weak_categories else "暂无明显薄弱点")
    created_at = datetime.utcnow().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO exam_records(paper_id, user_id, score, answers, created_at) VALUES (?, ?, ?, ?, ?)",
            (paper_id, user_id, int(round(score_value)), json.dumps({"answers": answers, "details": rows}, ensure_ascii=False), created_at),
        )
    log_operation(user_id, "submit", "exam", str(paper_id), f"提交试卷：{paper['title']}")
    return {"status": "completed", "paper": paper, "score": score_value, "details": rows, "summary": summary, "created_at": created_at}


def list_exam_records(user_id: int | None = None) -> dict:
    where = ""
    params = []
    if user_id is not None:
        where = "WHERE r.user_id = ?"
        params.append(user_id)
    with get_conn() as conn:
        rows = rows_to_dicts(
            conn.execute(
                f"""
                SELECT r.id, r.paper_id, p.title AS paper_title, r.user_id, u.display_name, r.score, r.answers, r.created_at
                FROM exam_records r
                JOIN exam_papers p ON p.id = r.paper_id
                JOIN users u ON u.id = r.user_id
                {where}
                ORDER BY r.id DESC
                LIMIT 50
                """,
                params,
            ).fetchall()
        )
    for row in rows:
        row["answers"] = json.loads(row["answers"])
    return {"items": rows, "total": len(rows)}

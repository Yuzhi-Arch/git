from __future__ import annotations

from app.db.database import get_conn, rows_to_dicts
from app.services.qa_service import get_qa_stats


def get_analytics_summary(user: dict) -> dict:
    user_id = user["id"]
    is_student = user.get("role_code") == "student"
    where = "WHERE user_id = ?" if is_student else ""
    params = [user_id] if is_student else []
    with get_conn() as conn:
        training_count = conn.execute(f"SELECT COUNT(*) AS c FROM training_records {where}", params).fetchone()["c"]
        eval_avg = conn.execute(f"SELECT AVG(total_score) AS v FROM evaluation_records {where}", params).fetchone()["v"] or 0
        exam_count = conn.execute(f"SELECT COUNT(*) AS c FROM exam_records {where}", params).fetchone()["c"]
        exam_avg = conn.execute(f"SELECT AVG(score) AS v FROM exam_records {where}", params).fetchone()["v"] or 0
        recent_eval = rows_to_dicts(
            conn.execute(
                f"SELECT total_score AS score, created_at, 'training' AS record_type FROM evaluation_records {where} ORDER BY created_at DESC LIMIT 10",
                params,
            ).fetchall()
        )
        recent_exam = rows_to_dicts(
            conn.execute(
                f"SELECT score, created_at, 'exam' AS record_type FROM exam_records {where} ORDER BY created_at DESC LIMIT 10",
                params,
            ).fetchall()
        )
    qa_stats = get_qa_stats(user_id) if is_student else {"total_questions": 0, "refused_questions": 0, "recent": [], "hot_categories": []}
    weak_points = ["预警识别流程", "通报完整性", "复盘依据"]
    if exam_avg and exam_avg < 70:
        weak_points.append("考试基础题")
    if eval_avg and eval_avg < 75:
        weak_points.append("想定处置流程")
    recent_records = sorted(recent_eval + recent_exam, key=lambda row: row["created_at"], reverse=True)[:10]
    return {
        "training": {"completed_count": training_count, "average_score": round(eval_avg, 1)},
        "exams": {"completed_count": exam_count, "average_score": round(exam_avg, 1)},
        "qa": {"total_questions": qa_stats["total_questions"], "refused_questions": qa_stats["refused_questions"]},
        "weak_points": weak_points,
        "recent_records": recent_records,
    }

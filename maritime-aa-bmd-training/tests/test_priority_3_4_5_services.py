import json
import tempfile
import unittest
from pathlib import Path

from app.db import database
from app.db.database import get_conn, init_db
from app.services.admin_service import export_table, list_operation_logs, log_operation
from app.services.analytics_service import get_analytics_summary
from app.services.exam_service import get_exam_detail, list_exam_papers, submit_exam
from app.services.scenario_service import create_scenario, get_scenario_detail, list_scenarios, submit_training


class PriorityThreeToFiveServiceTests(unittest.TestCase):
    def setUp(self):
        self.original_data_dir = database.DATA_DIR
        self.original_db_path = database.DB_PATH
        self.temp_dir = tempfile.TemporaryDirectory()
        database.DATA_DIR = Path(self.temp_dir.name)
        database.DB_PATH = Path(self.temp_dir.name) / "training-test.db"
        init_db(reset=True)

    def tearDown(self):
        database.DATA_DIR = self.original_data_dir
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_teacher_can_create_scenario_with_events_and_decisions(self):
        scenario_id = create_scenario(
            creator_id=2,
            payload={
                "title": "训练海区 Beta 想定",
                "objective": "完成虚构态势下的信息识别、通报和复盘。",
                "difficulty": "中级",
                "status": "published",
                "events": [
                    {"event_time": 0, "event_type": "start", "title": "开始", "description": "检查初始态势。"},
                    {"event_time": 90, "event_type": "detect", "title": "发现目标", "description": "记录训练目标。"},
                ],
                "decisions": [
                    {
                        "title": "应优先做什么？",
                        "options": ["记录并核对信息", "输出真实拦截方案"],
                        "correct_option": "记录并核对信息",
                        "score": 25,
                    }
                ],
            },
        )

        detail = get_scenario_detail(scenario_id)

        self.assertEqual(detail["scenario"]["title"], "训练海区 Beta 想定")
        self.assertEqual(len(detail["events"]), 2)
        self.assertEqual(len(detail["decisions"]), 1)
        self.assertEqual(detail["scenario"]["safety_note"], "本想定仅用于教学训练，所有实体、事件和参数均为虚构数据。")

    def test_training_submit_generates_report_and_training_record(self):
        detail = get_scenario_detail(1)
        answers = {str(item["id"]): item["correct_option"] for item in detail["decisions"]}

        report = submit_training(user_id=3, scenario_id=1, answers=answers, review="我根据训练流程完成信息核对、通报和复盘依据说明。")

        self.assertGreaterEqual(report["total_score"], 80)
        self.assertEqual(report["status"], "completed")
        self.assertIn("复盘", report["suggestions"])
        with get_conn() as conn:
            record_count = conn.execute("SELECT COUNT(*) AS c FROM training_records WHERE user_id = 3 AND scenario_id = 1").fetchone()["c"]
        self.assertEqual(record_count, 1)

    def test_exam_detail_and_submit_scores_objective_questions(self):
        paper = list_exam_papers()[0]
        detail = get_exam_detail(paper["id"])
        answers = {str(question["id"]): question["answer"] for question in detail["questions"][:5]}

        result = submit_exam(user_id=3, paper_id=paper["id"], answers=answers)

        self.assertGreater(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(len(result["details"]), len(detail["questions"]))
        self.assertIn("薄弱点", result["summary"])

    def test_analytics_summary_combines_training_exam_and_qa(self):
        detail = get_scenario_detail(1)
        answers = {str(item["id"]): item["correct_option"] for item in detail["decisions"]}
        submit_training(user_id=3, scenario_id=1, answers=answers, review="完成训练复盘并说明依据。")
        paper = list_exam_papers()[0]
        exam_detail = get_exam_detail(paper["id"])
        submit_exam(user_id=3, paper_id=paper["id"], answers={str(q["id"]): q["answer"] for q in exam_detail["questions"][:3]})

        summary = get_analytics_summary(user={"id": 3, "role_code": "student"})

        self.assertGreaterEqual(summary["training"]["completed_count"], 1)
        self.assertGreaterEqual(summary["exams"]["completed_count"], 1)
        self.assertIn("weak_points", summary)
        self.assertIn("recent_records", summary)

    def test_admin_logs_and_export_are_available(self):
        log_operation(user_id=1, action="create", target_type="scenario", target_id="1", detail="创建虚构想定")

        logs = list_operation_logs(limit=5)
        exported = export_table("users")

        self.assertEqual(logs["items"][0]["action"], "create")
        self.assertEqual(exported["format"], "csv")
        self.assertIn("username", exported["content"].splitlines()[0])
        self.assertIn("admin", exported["content"])


if __name__ == "__main__":
    unittest.main()

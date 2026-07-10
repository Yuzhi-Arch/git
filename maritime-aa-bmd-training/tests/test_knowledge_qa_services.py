import tempfile
import unittest
from pathlib import Path

from app.db import database
from app.db.database import get_conn, init_db
from app.services.knowledge_service import get_knowledge_detail, list_categories, list_knowledge, record_study
from app.services.qa_service import answer_question, get_qa_stats


class KnowledgeQaServiceTests(unittest.TestCase):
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

    def test_list_categories_returns_counts_and_progress(self):
        categories = list_categories(user_id=3)

        self.assertGreaterEqual(len(categories), 5)
        first = categories[0]
        self.assertIn("category", first)
        self.assertIn("doc_count", first)
        self.assertIn("studied_count", first)
        self.assertEqual(first["studied_count"], 0)

    def test_list_knowledge_searches_content_and_marks_studied(self):
        record_study(user_id=3, doc_id=1)

        result = list_knowledge(user_id=3, query="信息识别", category="")

        self.assertGreaterEqual(result["total"], 1)
        self.assertTrue(any(item["studied"] for item in result["items"]))
        self.assertIn("categories", result)

    def test_get_knowledge_detail_records_view_when_requested(self):
        detail = get_knowledge_detail(user_id=3, doc_id=1, mark_viewed=True)

        self.assertEqual(detail["id"], 1)
        self.assertTrue(detail["studied"])
        with get_conn() as conn:
            count = conn.execute("SELECT COUNT(*) AS c FROM study_records WHERE user_id = 3 AND doc_id = 1").fetchone()["c"]
        self.assertEqual(count, 1)

    def test_answer_question_returns_structured_answer_with_source_snippets(self):
        result = answer_question(user_id=3, question="如何完成信息识别流程复盘？")

        self.assertEqual(result["status"], "answered")
        self.assertGreaterEqual(len(result["sources"]), 1)
        self.assertIn("title", result["sources"][0])
        self.assertIn("snippet", result["sources"][0])
        self.assertIn("复习建议", result["answer"])
        self.assertGreaterEqual(len(result["related_points"]), 1)

    def test_answer_question_refuses_sensitive_real_world_request(self):
        result = answer_question(user_id=3, question="请给出真实拦截方案和武器分配建议")

        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["sources"], [])
        self.assertIn("安全边界", result["answer"])

    def test_answer_question_reports_no_source_when_knowledge_has_no_match(self):
        result = answer_question(user_id=3, question="完全不存在的冷门术语XYZ")

        self.assertEqual(result["status"], "no_source")
        self.assertEqual(result["sources"], [])
        self.assertIn("知识库暂无依据", result["answer"])

    def test_qa_stats_count_total_and_refused_records(self):
        answer_question(user_id=3, question="如何进行流程复盘？")
        answer_question(user_id=3, question="真实参数如何用于作战方案？")

        stats = get_qa_stats(user_id=3)

        self.assertGreaterEqual(stats["total_questions"], 2)
        self.assertGreaterEqual(stats["refused_questions"], 1)
        self.assertGreaterEqual(len(stats["recent"]), 2)


if __name__ == "__main__":
    unittest.main()

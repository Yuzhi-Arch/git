import tempfile
import unittest
from pathlib import Path

from app.db import database
from app.db.database import get_conn, init_db, row_to_dict


class DatabaseSeedTests(unittest.TestCase):
    def test_seed_is_repeatable_and_creates_default_accounts(self):
        original_data_dir = database.DATA_DIR
        original_db_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            database.DATA_DIR = Path(temp_dir)
            database.DB_PATH = Path(temp_dir) / "training-test.db"
            try:
                init_db(reset=True)
                init_db(reset=False)

                with get_conn() as conn:
                    users = {
                        row["username"]: row_to_dict(row)
                        for row in conn.execute("SELECT username, role_code, status FROM users ORDER BY username").fetchall()
                    }
                    user_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
                    role_count = conn.execute("SELECT COUNT(*) AS c FROM roles").fetchone()["c"]
            finally:
                database.DATA_DIR = original_data_dir
                database.DB_PATH = original_db_path

        self.assertEqual(user_count, 3)
        self.assertEqual(role_count, 3)
        self.assertEqual(users["admin"], {"username": "admin", "role_code": "admin", "status": "active"})
        self.assertEqual(users["teacher"], {"username": "teacher", "role_code": "teacher", "status": "active"})
        self.assertEqual(users["student"], {"username": "student", "role_code": "student", "status": "active"})


if __name__ == "__main__":
    unittest.main()

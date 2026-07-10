from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "app.db"

APP_NAME = "军事训练与装备保障综合管理系统"
APP_VERSION = "0.1.0"
API_PREFIX = "/api"

CORS_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
]

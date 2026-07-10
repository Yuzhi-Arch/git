from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "training.db"
APP_NAME = "海上防空反导想定评估与 QA 训练系统"

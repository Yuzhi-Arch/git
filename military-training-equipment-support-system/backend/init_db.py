from app.db.database import get_db_path, init_db

if __name__ == "__main__":
    init_db(reset=True)
    print(f"数据库已初始化：{get_db_path()}")

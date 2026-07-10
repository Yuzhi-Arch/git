from app.db.database import init_db

if __name__ == "__main__":
    init_db(reset=True)
    print("数据库已初始化：data/training.db")

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
import datetime
from config import DATABASE_URL

# --- 数据库设置 ---
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# --- 定义数据表模型 ---
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)  # 实际应用中密码应该是哈希过的

    # 建立与学习进度的关联关系
    progress_records = relationship("UserProgress", back_populates="user")


class UserProgress(Base):
    __tablename__ = "user_progress"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_point = Column(String(255), index=True)
    score = Column(Float)
    timestamp = Column(DateTime, default=datetime.datetime.now)

    # 新增外键，指向 users 表的 id 字段
    user_id = Column(Integer, ForeignKey("users.id"))

    # 建立与用户的关联关系
    user = relationship("User", back_populates="progress_records")


# --- 数据库操作函数 ---
def init_db():
    """初始化数据库，创建表"""
    print("正在初始化数据库...")
    # Base.metadata.drop_all(bind=engine) # 如果需要清空并重建，可以取消这行注释
    Base.metadata.create_all(bind=engine)
    print("数据库表已创建或已存在。")


def save_assessment_results(user_id: int, results: list):
    """将评估结果保存到数据库"""
    db = SessionLocal()
    try:
        print(f"正在为 user_id: {user_id} 保存评估记录...")
        for result in results:
            progress_entry = UserProgress(
                user_id=user_id,  # <-- 关联用户ID
                knowledge_point=result.get("knowledge_point"),
                score=result.get("final_score"),
            )
            db.add(progress_entry)
        db.commit()
        print("评估记录保存成功。")
    finally:
        db.close()


def get_user_history(user_id: int) -> dict:
    """获取一个用户的历史学习记录"""
    db = SessionLocal()
    try:
        history_records = db.query(UserProgress).filter(UserProgress.user_id == user_id).order_by(
            UserProgress.timestamp.desc()).all()

        latest_history = {}
        for record in history_records:
            if record.knowledge_point not in latest_history:
                latest_history[record.knowledge_point] = {
                    "last_score": record.score,
                    "last_tested_at": record.timestamp.strftime("%Y-%m-%d %H:%M")
                }
        print(f"已为 user_id: {user_id} 加载历史记录。")
        return latest_history
    finally:
        db.close()
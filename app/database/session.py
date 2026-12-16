
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine


# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# 数据库文件目录
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite 数据库路径
DATABASE_URL = f"sqlite:///{DATA_DIR / 'iot_platform.db'}"

# 开发环境数据库引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


# 数据库会话依赖
def get_session():
    with Session(engine) as session:
        yield session


# 支持指定数据库引擎创建数据表
def create_db_and_tables(target_engine: Engine = engine):
    from app.models.device import Device  # noqa: F401
    from app.models.telemetry import Telemetry  # noqa: F401

    SQLModel.metadata.create_all(target_engine)

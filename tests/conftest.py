
import pytest

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from app.main import create_app


@pytest.fixture
def test_engine():
    """
    为每个测试函数创建独立的内存数据库。
    """
    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False
        },
        poolclass=StaticPool
    )

    yield engine

    engine.dispose()


@pytest.fixture
def client(test_engine):
    """
    创建使用测试数据库的 FastAPI 客户端。
    """
    test_app = create_app(test_engine)

    with TestClient(test_app) as test_client:
        yield test_client

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from app.main import create_app


@pytest.fixture
def client():
    """
    为每个测试函数创建独立的内存数据库。
    """

    test_engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False
        },
        poolclass=StaticPool
    )

    test_app = create_app(test_engine)

    with TestClient(test_app) as test_client:
        yield test_client

    test_engine.dispose()

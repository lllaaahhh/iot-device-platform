
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.api.devices import router as devices_router
from app.api.telemetry import router as telemetry_router
from app.database.session import (
    create_db_and_tables,
    engine,
    get_session
)


def create_app(database_engine: Engine = engine) -> FastAPI:
    """
    创建 FastAPI 应用。

    database_engine:
        指定应用使用的数据库引擎。
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # 应用启动时初始化数据库
        create_db_and_tables(database_engine)

        yield

        # 应用关闭时执行清理逻辑
        # 当前没有额外资源需要释放

    application = FastAPI(
        title="IoT Device Management Platform",
        description="IoT Device Management and Automated Testing Platform",
        version="0.3.0",
        lifespan=lifespan
    )

    # 为当前应用提供对应数据库的 Session
    def get_app_session():
        with Session(database_engine) as session:
            yield session

    # 将路由中的数据库依赖替换为当前应用的数据库
    application.dependency_overrides[get_session] = get_app_session

    application.include_router(devices_router)
    application.include_router(telemetry_router)
    @application.get("/health", tags=["Health"])
    def health_check():
        return {
            "status": "ok",
            "service": "iot-device-platform"
        }

    @application.get("/", tags=["Home"])
    def home():
        return {
            "message": "Welcome to IoT Device Management Platform"
        }

    return application


# 正式运行时使用开发数据库
app = create_app()

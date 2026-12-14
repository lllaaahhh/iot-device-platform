from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class Device(SQLModel, table=True):
    # 设备 ID，主键
    id: int | None = Field(
        default=None,
        primary_key=True
    )

    # 设备唯一编号
    device_code: str = Field(
        index=True,
        unique=True,
        max_length=64
    )

    # 设备名称
    name: str = Field(max_length=100)

    # 设备类型
    device_type: str = Field(max_length=50)

    # 设备状态，默认离线
    status: str = Field(
        default="offline",
        max_length=20
    )

    # 设备创建时间
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # 最后通信时间
    last_seen: datetime | None = None

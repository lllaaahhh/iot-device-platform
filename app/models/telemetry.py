from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class Telemetry(SQLModel, table=True):
    # 遥测记录 ID
    id: int | None = Field(
        default=None,
        primary_key=True
    )

    # 关联设备表的主键
    device_id: int = Field(
        foreign_key="device.id",
        index=True
    )

    # 消息唯一标识，用于处理重复投递
    message_id: str = Field(
        unique=True,
        max_length=36
    )

    # 设备消息序号
    sequence: int

    # 温度
    temperature: float

    # 湿度
    humidity: float

    # 设备采集数据的时间
    recorded_at: datetime

    # 平台接收数据的时间
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TelemetryMessage(BaseModel):
    # 不允许出现未定义的字段
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    # 消息唯一标识
    message_id: UUID

    # 设备编号
    device_code: str = Field(
        min_length=1,
        max_length=64
    )

    # 消息序号
    sequence: int = Field(ge=1)

    # 温度，当前示例设备允许 -50 到 100 摄氏度
    temperature: float = Field(
        ge=-50,
        le=100,
        allow_inf_nan=False
    )

    # 湿度，范围 0 到 100
    humidity: float = Field(
        ge=0,
        le=100,
        allow_inf_nan=False
    )

    # 设备采集时间
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include timezone information")

        return value.astimezone(timezone.utc)

class TelemetryRead(BaseModel):
    # 允许从 SQLModel 数据库对象中读取字段
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    message_id: str
    sequence: int
    temperature: float
    humidity: float
    recorded_at: datetime
    received_at: datetime
from datetime import datetime

from sqlmodel import Field, SQLModel


class DeviceCreate(SQLModel):
    device_code: str = Field(
        min_length=1,
        max_length=64
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )

    device_type: str = Field(
        min_length=1,
        max_length=50
    )


class DeviceUpdate(SQLModel):
    name: str = Field(
        min_length=1,
        max_length=100
    )

    device_type: str = Field(
        min_length=1,
        max_length=50
    )


class DeviceRead(SQLModel):
    id: int
    device_code: str
    name: str
    device_type: str
    status: str
    created_at: datetime
    last_seen: datetime | None = None

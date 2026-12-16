from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine, select
from datetime import timedelta

from app.services.device_status_service import (
    mark_stale_devices_offline,
)
from app.database.session import create_db_and_tables
from app.models.device import Device
from app.models.telemetry import Telemetry
from app.schemas.telemetry import TelemetryMessage
from app.services.telemetry_service import (
    DeviceNotFoundError,
    save_telemetry,
)


# 每个测试使用独立的内存数据库
@pytest.fixture
def telemetry_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # 开启 SQLite 外键约束
    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    create_db_and_tables(test_engine)

    try:
        with Session(test_engine) as session:
            yield session
    finally:
        test_engine.dispose()


# 创建一台已经注册的测试设备
def create_test_device(session):
    device = Device(
        device_code="TEMP-001",
        name="测试温湿度传感器",
        device_type="temperature_humidity",
    )

    session.add(device)
    session.commit()
    session.refresh(device)

    return device


# 构造一条合法的遥测消息
def create_test_message(**overrides):
    payload = {
        "message_id": str(uuid4()),
        "device_code": "TEMP-001",
        "sequence": 1,
        "temperature": 26.5,
        "humidity": 55.2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    payload.update(overrides)

    return TelemetryMessage.model_validate(payload)


# 测试一：正常消息能够保存
def test_save_telemetry_success(telemetry_session):
    device = create_test_device(telemetry_session)
    message = create_test_message()

    result = save_telemetry(
        telemetry_session,
        message,
    )

    assert result is True

    records = telemetry_session.exec(
        select(Telemetry)
    ).all()

    assert len(records) == 1
    assert records[0].device_id == device.id
    assert records[0].message_id == str(message.message_id)
    assert records[0].temperature == 26.5
    assert records[0].humidity == 55.2

    # 检查设备状态是否更新
    updated_device = telemetry_session.get(Device, device.id)

    assert updated_device.status == "online"
    assert updated_device.last_seen is not None


# 测试二：重复消息不能重复入库
def test_duplicate_message_not_saved_twice(telemetry_session):
    create_test_device(telemetry_session)
    message = create_test_message()

    first_result = save_telemetry(
        telemetry_session,
        message,
    )

    second_result = save_telemetry(
        telemetry_session,
        message,
    )

    assert first_result is True
    assert second_result is False

    records = telemetry_session.exec(
        select(Telemetry)
    ).all()

    assert len(records) == 1


# 测试三：未注册设备不能上报数据
def test_unknown_device_rejected(telemetry_session):
    message = create_test_message(
        device_code="UNKNOWN-001"
    )

    with pytest.raises(DeviceNotFoundError):
        save_telemetry(
            telemetry_session,
            message,
        )

    records = telemetry_session.exec(
        select(Telemetry)
    ).all()

    assert len(records) == 0


# 测试四：温度和湿度不能超出规定范围
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("temperature", 101),
        ("humidity", 101),
    ],
)
def test_invalid_sensor_values_rejected(field, value):
    payload = {
        "message_id": str(uuid4()),
        "device_code": "TEMP-001",
        "sequence": 1,
        "temperature": 26.5,
        "humidity": 55.2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    payload[field] = value

    with pytest.raises(ValidationError):
        TelemetryMessage.model_validate(payload)
# 测试：长时间未通信的设备自动离线
def test_stale_device_marked_offline(telemetry_session):
    device = create_test_device(telemetry_session)

    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)

    device.status = "online"
    device.last_seen = now - timedelta(seconds=60)

    telemetry_session.add(device)
    telemetry_session.commit()

    changed = mark_stale_devices_offline(
        telemetry_session,
        timeout_seconds=30,
        now=now,
    )

    telemetry_session.refresh(device)

    assert changed == 1
    assert device.status == "offline"


# 测试：近期仍有通信的设备不能被误判离线
def test_recent_device_remains_online(telemetry_session):
    device = create_test_device(telemetry_session)

    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)

    device.status = "online"
    device.last_seen = now - timedelta(seconds=5)

    telemetry_session.add(device)
    telemetry_session.commit()

    changed = mark_stale_devices_offline(
        telemetry_session,
        timeout_seconds=30,
        now=now,
    )

    telemetry_session.refresh(device)

    assert changed == 0
    assert device.status == "online"
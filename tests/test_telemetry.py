from types import SimpleNamespace
from unittest.mock import Mock

from sqlalchemy.exc import IntegrityError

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


# ==============================
# 遥测数据边界值测试
# ==============================

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("temperature", -50),
        ("temperature", 100),
        ("humidity", 0),
        ("humidity", 100),
    ]
)
def test_sensor_boundary_values_accepted(field, value):
    """
    测试温度和湿度的合法边界值。
    """
    message = create_test_message(**{field: value})

    assert getattr(message, field) == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("temperature", -51),
        ("temperature", 101),
        ("humidity", -1),
        ("humidity", 101),
    ]
)
def test_sensor_values_out_of_range_rejected(field, value):
    """
    测试温度和湿度超出合法范围时是否拒绝。
    """
    with pytest.raises(ValidationError):
        create_test_message(**{field: value})


@pytest.mark.parametrize(
    "sequence",
    [0, -1]
)
def test_invalid_sequence_rejected(sequence):
    """
    测试设备消息序号不能小于 1。
    """
    with pytest.raises(ValidationError):
        create_test_message(sequence=sequence)


def test_sequence_minimum_value_accepted():
    """
    测试消息序号最小合法值。
    """
    message = create_test_message(sequence=1)

    assert message.sequence == 1


# ==============================
# 遥测消息格式校验测试
# ==============================

@pytest.mark.parametrize(
    "message_id",
    [
        "not-a-uuid",
        "",
    ]
)
def test_invalid_message_id_rejected(message_id):
    """
    测试非法 UUID 是否被拒绝。
    """
    with pytest.raises(ValidationError):
        create_test_message(message_id=message_id)


@pytest.mark.parametrize(
    "timestamp",
    [
        "not-a-timestamp",
        "2026-12-20T10:00:00",
    ]
)
def test_invalid_timestamp_rejected(timestamp):
    """
    测试非法时间格式和缺少时区的时间是否被拒绝。
    """
    with pytest.raises(ValidationError):
        create_test_message(timestamp=timestamp)


def test_timezone_aware_timestamp_normalized_to_utc():
    """
    测试带时区的时间是否统一转换为 UTC。
    """
    message = create_test_message(
        timestamp="2026-12-20T18:00:00+08:00"
    )

    assert message.timestamp.utcoffset() == timedelta(0)
    assert message.timestamp.hour == 10


def test_extra_fields_rejected():
    """
    测试消息中是否拒绝未定义字段。
    """
    message = create_test_message()
    payload = message.model_dump()

    payload["unexpected_field"] = "unexpected_value"

    with pytest.raises(ValidationError):
        TelemetryMessage.model_validate(payload)


# ==============================
# 数据库完整性异常测试
# ==============================


def test_integrity_error_duplicate_race_returns_false():
    """
    模拟并发消息竞争：

    第一次查询没有发现重复消息，
    但提交时数据库发现唯一约束冲突。
    回滚后重新查询，发现消息已经存在。
    """

    message = create_test_message()

    device = SimpleNamespace(
        id=1,
        status="offline",
        last_seen=None
    )

    existing_telemetry = object()

    session = Mock()

    session.exec.side_effect = [
        Mock(first=Mock(return_value=None)),
        Mock(first=Mock(return_value=device)),
        Mock(first=Mock(return_value=existing_telemetry)),
    ]

    session.commit.side_effect = IntegrityError(
        "INSERT INTO telemetry",
        {},
        Exception("unique constraint violation")
    )

    result = save_telemetry(session, message)

    assert result is False
    session.commit.assert_called_once()
    session.rollback.assert_called_once()
    assert session.exec.call_count == 3


def test_integrity_error_without_duplicate_is_raised():
    """
    模拟其他数据库完整性异常：

    提交失败，回滚后仍然没有发现重复消息。
    此时必须继续抛出异常，不能误判为重复消息。
    """

    message = create_test_message()

    device = SimpleNamespace(
        id=1,
        status="offline",
        last_seen=None
    )

    session = Mock()

    session.exec.side_effect = [
        Mock(first=Mock(return_value=None)),
        Mock(first=Mock(return_value=device)),
        Mock(first=Mock(return_value=None)),
    ]

    session.commit.side_effect = IntegrityError(
        "INSERT INTO telemetry",
        {},
        Exception("database integrity error")
    )

    with pytest.raises(IntegrityError):
        save_telemetry(session, message)

    session.commit.assert_called_once()
    session.rollback.assert_called_once()
    assert session.exec.call_count == 3


# ==============================
# 设备状态监控参数边界测试
# ==============================


@pytest.mark.parametrize(
    "timeout_seconds",
    [0, -1]
)
def test_invalid_timeout_rejected(
    telemetry_session,
    timeout_seconds
):
    """
    超时时间必须大于 0。
    """

    with pytest.raises(
        ValueError,
        match="timeout_seconds must be positive"
    ):
        mark_stale_devices_offline(
            telemetry_session,
            timeout_seconds=timeout_seconds
        )


def test_naive_current_time_rejected(telemetry_session):
    """
    当前时间必须包含时区信息。
    """

    naive_now = datetime(2026, 12, 20, 10, 0)

    with pytest.raises(
        ValueError,
        match="now must include timezone information"
    ):
        mark_stale_devices_offline(
            telemetry_session,
            timeout_seconds=30,
            now=naive_now
        )
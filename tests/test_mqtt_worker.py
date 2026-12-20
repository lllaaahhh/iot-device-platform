import pytest
import json
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import paho.mqtt.client as mqtt

from scripts import mqtt_worker


def valid_payload():
    """构造一条合法的 MQTT 遥测消息。"""
    return {
        "message_id": "81d0eb1e-ffe3-4586-b8ba-f81080ff5c66",
        "device_code": "TEMP-001",
        "sequence": 1,
        "temperature": 26.5,
        "humidity": 55.2,
        "timestamp": "2026-12-20T10:00:00Z"
    }


def create_message(payload=None, topic=None, qos=1):
    """构造模拟 MQTT Message。"""

    if isinstance(payload, bytes):
        raw_payload = payload
    else:
        if payload is None:
            payload = valid_payload()

        raw_payload = json.dumps(payload).encode("utf-8")

    if topic is None:
        topic = "iot/devices/TEMP-001/telemetry"

    return SimpleNamespace(
        payload=raw_payload,
        topic=topic,
        qos=qos,
        mid=123
    )


def create_client():
    """构造模拟 MQTT Client。"""
    client = Mock()
    client.ack.return_value = mqtt.MQTT_ERR_SUCCESS
    return client


def mock_database_session(monkeypatch):
    """
    模拟数据库 Session，避免测试连接真实数据库。
    """
    session = object()

    @contextmanager
    def fake_session(database_engine):
        yield session

    monkeypatch.setattr(
        mqtt_worker,
        "Session",
        fake_session
    )

    return session


def test_invalid_json_message_acknowledged():
    """MQTT-001：非法 JSON 消息被拒绝并确认。"""

    client = create_client()

    message = create_message(
        payload=b"{invalid-json"
    )

    mqtt_worker.on_message(client, None, message)

    client.ack.assert_called_once_with(123, 1)


def test_invalid_schema_message_acknowledged():
    """MQTT-002：缺少必要字段的消息被拒绝并确认。"""

    client = create_client()

    payload = valid_payload()
    payload.pop("humidity")

    message = create_message(payload)

    mqtt_worker.on_message(client, None, message)

    client.ack.assert_called_once_with(123, 1)


def test_topic_device_code_mismatch_rejected(monkeypatch):
    """MQTT-003：Topic 与设备编号不一致时拒绝处理。"""

    client = create_client()

    save_mock = Mock()

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message(
        topic="iot/devices/TEMP-002/telemetry"
    )

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_not_called()

    client.ack.assert_called_once_with(123, 1)


def test_unknown_device_message_acknowledged(monkeypatch):
    """MQTT-004：未注册设备消息被拒绝并确认。"""

    client = create_client()

    session = mock_database_session(monkeypatch)

    save_mock = Mock(
        side_effect=mqtt_worker.DeviceNotFoundError(
            "Device not found"
        )
    )

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message()

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_called_once()

    assert save_mock.call_args.args[0] is session

    client.ack.assert_called_once_with(123, 1)


def test_valid_message_saved_and_acknowledged(monkeypatch):
    """MQTT-005：合法消息保存成功并确认。"""

    client = create_client()

    session = mock_database_session(monkeypatch)

    save_mock = Mock(return_value=True)

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message()

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_called_once()

    assert save_mock.call_args.args[0] is session

    client.ack.assert_called_once_with(123, 1)


def test_duplicate_message_acknowledged(monkeypatch):
    """MQTT-006：重复消息不重复入库，但仍然确认。"""

    client = create_client()

    mock_database_session(monkeypatch)

    save_mock = Mock(return_value=False)

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message()

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_called_once()

    client.ack.assert_called_once_with(123, 1)


def test_database_exception_not_acknowledged(monkeypatch):
    """MQTT-007：数据库异常时不确认消息。"""

    client = create_client()

    mock_database_session(monkeypatch)

    save_mock = Mock(
        side_effect=RuntimeError("Database unavailable")
    )

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message()

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_called_once()

    client.ack.assert_not_called()


def test_qos_zero_message_not_acknowledged(monkeypatch):
    """MQTT-008：QoS 0 消息不执行手动确认。"""

    client = create_client()

    mock_database_session(monkeypatch)

    save_mock = Mock(return_value=True)

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message(qos=0)

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_called_once()

    client.ack.assert_not_called()

# ==============================
# MQTT Worker 异常处理补充测试
# ==============================

def test_invalid_utf8_message_acknowledged():
    """MQTT-009：非法 UTF-8 消息被拒绝并确认。"""

    client = create_client()

    message = create_message(
        payload=b"\xff\xfe\xfa"
    )

    mqtt_worker.on_message(client, None, message)

    client.ack.assert_called_once_with(123, 1)


def test_malformed_topic_rejected(monkeypatch):
    """MQTT-010：Topic 格式错误时拒绝处理。"""

    client = create_client()

    save_mock = Mock()

    monkeypatch.setattr(
        mqtt_worker,
        "save_telemetry",
        save_mock
    )

    message = create_message(
        topic="iot/devices/TEMP-001"
    )

    mqtt_worker.on_message(client, None, message)

    save_mock.assert_not_called()

    client.ack.assert_called_once_with(123, 1)


def test_ack_failure_logged(caplog):
    """MQTT-011：ACK 失败时记录错误日志。"""

    client = create_client()

    client.ack.return_value = -1

    message = create_message()

    with caplog.at_level(
        "ERROR",
        logger="mqtt-worker"
    ):
        mqtt_worker.acknowledge_message(
            client,
            message
        )

    client.ack.assert_called_once_with(123, 1)

    assert "Failed to acknowledge message" in caplog.text


def test_on_connect_subscribes_to_topic():
    """MQTT-012：连接成功后订阅遥测 Topic。"""

    client = create_client()

    mqtt_worker.on_connect(
        client,
        None,
        None,
        0,
        None
    )

    client.subscribe.assert_called_once_with(
        mqtt_worker.TOPIC,
        qos=1
    )


def test_on_connect_failure_does_not_subscribe():
    """MQTT-013：连接失败时不执行订阅。"""

    client = create_client()

    mqtt_worker.on_connect(
        client,
        None,
        None,
        5,
        None
    )

    client.subscribe.assert_not_called()



# ==============================
# MQTT Worker 生命周期测试
# ==============================


def test_main_starts_worker_and_disconnects(monkeypatch):
    """
    MQTT-014：验证 Worker 正常启动和退出。
    """
    database_init = Mock()
    client = Mock()
    client_factory = Mock(return_value=client)

    monkeypatch.setattr(
        mqtt_worker,
        "create_db_and_tables",
        database_init
    )

    monkeypatch.setattr(
        mqtt_worker.mqtt,
        "Client",
        client_factory
    )

    mqtt_worker.main()

    # 验证数据库初始化
    database_init.assert_called_once_with(mqtt_worker.engine)

    # 验证 MQTT Client 配置
    client_factory.assert_called_once_with(
        callback_api_version=mqtt.MQTTv5 and mqtt.CallbackAPIVersion.VERSION2,
        client_id="iot-platform-worker",
        clean_session=False,
        manual_ack=True
    )

    # 验证回调函数注册
    assert client.on_connect is mqtt_worker.on_connect
    assert client.on_message is mqtt_worker.on_message

    # 验证连接和消息循环
    client.connect.assert_called_once_with(
        mqtt_worker.BROKER_HOST,
        mqtt_worker.BROKER_PORT,
        keepalive=60
    )

    client.loop_forever.assert_called_once()

    # 验证退出时释放连接
    client.disconnect.assert_called_once()


def test_main_keyboard_interrupt_disconnects(
    monkeypatch,
    caplog
):
    """
    MQTT-015：收到 Ctrl+C 时正确关闭 Worker。
    """
    client = Mock()
    client.loop_forever.side_effect = KeyboardInterrupt

    monkeypatch.setattr(
        mqtt_worker,
        "create_db_and_tables",
        Mock()
    )

    monkeypatch.setattr(
        mqtt_worker.mqtt,
        "Client",
        Mock(return_value=client)
    )

    with caplog.at_level(
        "INFO",
        logger="mqtt-worker"
    ):
        mqtt_worker.main()

    assert "MQTT Worker stopping" in caplog.text

    client.disconnect.assert_called_once()


def test_main_connection_error_disconnects(monkeypatch):
    """
    MQTT-016：Broker 连接失败时仍然释放客户端资源。
    """
    client = Mock()

    client.connect.side_effect = OSError(
        "Broker unavailable"
    )

    monkeypatch.setattr(
        mqtt_worker,
        "create_db_and_tables",
        Mock()
    )

    monkeypatch.setattr(
        mqtt_worker.mqtt,
        "Client",
        Mock(return_value=client)
    )

    with pytest.raises(OSError, match="Broker unavailable"):
        mqtt_worker.main()

    client.loop_forever.assert_not_called()

    client.disconnect.assert_called_once()
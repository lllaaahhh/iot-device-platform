import json
import os
import subprocess
import threading
import time

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx
import paho.mqtt.client as mqtt
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]

API_URL = os.getenv(
    "IOT_API_URL",
    "http://127.0.0.1:18000"
)

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "11883"))

COMPOSE_PROJECT = "iot-device-platform-integration"


# ==============================
# 测试环境准备
# ==============================

@pytest.fixture(scope="module")
def api_client():
    """
    连接真实的集成测试 API。
    """

    with httpx.Client(
        base_url=API_URL,
        timeout=5.0
    ) as client:

        response = client.get("/health")

        assert response.status_code == 200

        yield client


@pytest.fixture(scope="module")
def mqtt_publisher():
    """
    创建真实 MQTT Publisher。

    通过本机映射端口连接 Mosquitto。
    """

    connected = threading.Event()
    connection_errors = []

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"integration-test-{uuid4().hex}",
    )

    def on_connect(
        client,
        userdata,
        flags,
        reason_code,
        properties
    ):
        if reason_code == 0:
            connected.set()
        else:
            connection_errors.append(str(reason_code))
            connected.set()

    client.on_connect = on_connect

    client.connect(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=30
    )

    client.loop_start()

    if not connected.wait(timeout=10):
        client.loop_stop()
        pytest.fail("MQTT Broker connection timed out")

    if connection_errors:
        client.loop_stop()
        pytest.fail(
            f"MQTT connection failed: {connection_errors}"
        )

    yield client

    client.disconnect()
    client.loop_stop()


# ==============================
# 辅助函数
# ==============================

def create_device(api_client):
    """
    通过真实 API 注册一台集成测试设备。
    """

    device_code = f"INT-{uuid4().hex[:12].upper()}"

    response = api_client.post(
        "/devices",
        json={
            "device_code": device_code,
            "name": "MQTT 集成测试设备",
            "device_type": "temperature_humidity"
        }
    )

    assert response.status_code == 201, response.text

    device_id = response.json()["id"]

    return device_id, device_code


def create_payload(device_code):
    """
    构造合法的 MQTT 遥测消息。
    """

    return {
        "message_id": str(uuid4()),
        "device_code": device_code,
        "sequence": 1,
        "temperature": 26.5,
        "humidity": 55.2,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


def publish_message(client, device_code, payload):
    """
    通过真实 MQTT Client 发布 QoS 1 消息。
    """

    topic = f"iot/devices/{device_code}/telemetry"

    result = client.publish(
        topic,
        json.dumps(payload),
        qos=1
    )

    assert result.rc == mqtt.MQTT_ERR_SUCCESS

    result.wait_for_publish(timeout=10)

    assert result.is_published()


def get_worker_logs():
    """
    获取集成测试环境中的 Worker 日志。
    """

    result = subprocess.run(
        [
            "docker",
            "compose",
            "-p",
            COMPOSE_PROJECT,
            "-f",
            "docker-compose.integration.yml",
            "logs",
            "--since",
            "2m",
            "--no-color",
            "mqtt-worker"
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Failed to read MQTT Worker logs: {result.stderr}"
        )

    return result.stdout


def wait_for_worker_log(keyword, timeout=10):
    """
    等待 Worker 处理消息并产生对应日志。

    这样可以确认消息不仅到达 Broker，
    而且已经被 Worker 实际处理。
    """

    deadline = time.monotonic() + timeout
    last_logs = ""

    while time.monotonic() < deadline:

        last_logs = get_worker_logs()

        if keyword in last_logs:
            return

        time.sleep(0.2)

    raise AssertionError(
        f"Worker log not found: {keyword}\n"
        f"Last logs:\n{last_logs}"
    )


def get_device_telemetry(api_client, device_id):
    """
    通过真实 FastAPI 查询遥测记录。
    """

    response = api_client.get(
        f"/devices/{device_id}/telemetry",
        params={
            "offset": 0,
            "limit": 100
        }
    )

    assert response.status_code == 200, response.text

    return response.json()


# ==============================
# MQTT 集成测试
# ==============================

def test_valid_mqtt_message_is_saved(
    api_client,
    mqtt_publisher
):
    """
    INT-001：
    合法 MQTT 消息经过 Broker 和 Worker 后成功入库。
    """

    device_id, device_code = create_device(api_client)

    payload = create_payload(device_code)

    publish_message(
        mqtt_publisher,
        device_code,
        payload
    )

    wait_for_worker_log(
        f"message_id={payload['message_id']}"
    )

    records = get_device_telemetry(
        api_client,
        device_id
    )

    assert len(records) == 1

    assert records[0]["message_id"] == payload["message_id"]
    assert records[0]["temperature"] == 26.5
    assert records[0]["humidity"] == 55.2
    assert records[0]["device_id"] == device_id


def test_invalid_mqtt_message_is_rejected(
    api_client,
    mqtt_publisher
):
    """
    INT-002：
    非法消息经过真实 MQTT 链路后被拒绝。
    """

    device_id, device_code = create_device(api_client)

    payload = create_payload(device_code)

    # 使用非法 UUID，触发 Pydantic 校验失败
    invalid_marker = f"INVALID-{uuid4().hex}"

    payload["message_id"] = invalid_marker

    publish_message(
        mqtt_publisher,
        device_code,
        payload
    )

    wait_for_worker_log(invalid_marker)

    records = get_device_telemetry(
        api_client,
        device_id
    )

    assert records == []


def test_duplicate_mqtt_message_is_not_saved_twice(
    api_client,
    mqtt_publisher
):
    """
    INT-003：
    相同 message_id 重复发布时只保存一次。
    """

    device_id, device_code = create_device(api_client)

    payload = create_payload(device_code)

    # 第一次发布
    publish_message(
        mqtt_publisher,
        device_code,
        payload
    )

    wait_for_worker_log(
        f"Telemetry saved: device={device_code}"
    )

    # 第二次发布完全相同的消息
    publish_message(
        mqtt_publisher,
        device_code,
        payload
    )

    wait_for_worker_log(
        f"Duplicate message ignored: "
        f"message_id={payload['message_id']}"
    )

    records = get_device_telemetry(
        api_client,
        device_id
    )

    assert len(records) == 1

    assert records[0]["message_id"] == payload["message_id"]

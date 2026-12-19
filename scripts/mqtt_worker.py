import json
import logging
import os
import paho.mqtt.client as mqtt

from pydantic import ValidationError
from sqlmodel import Session

from app.database.session import engine, create_db_and_tables
from app.schemas.telemetry import TelemetryMessage
from app.services.telemetry_service import (
    DeviceNotFoundError,
    save_telemetry,
)


# MQTT Broker 配置
# MQTT Broker 配置
BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))

# 订阅所有设备的遥测数据
TOPIC = "iot/devices/+/telemetry"

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("mqtt-worker")


def acknowledge_message(client, message):
    """
    手动确认 MQTT 消息。

    只有 QoS 大于 0 时才需要 ACK。
    """

    if message.qos > 0:
        result = client.ack(message.mid, message.qos)

        if result != mqtt.MQTT_ERR_SUCCESS:
            logger.error(
                "Failed to acknowledge message: mid=%s",
                message.mid
            )


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        logger.info("Connected to MQTT broker.")

        client.subscribe(TOPIC, qos=1)

        logger.info("Subscribed to %s", TOPIC)

    else:
        logger.error(
            "MQTT connection failed: %s",
            reason_code
        )


def on_message(client, userdata, message):

    # 1. 解析 JSON 并验证数据格式
    try:
        raw_data = message.payload.decode("utf-8")
        payload = json.loads(raw_data)

        telemetry_message = TelemetryMessage.model_validate(
            payload
        )

    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        ValidationError
    ) as exc:

        logger.warning(
            "Invalid telemetry message: %s",
            exc
        )

        # 无效消息属于无法正常处理的消息，这里记录并丢弃
        acknowledge_message(client, message)
        return

    # 2. 验证 MQTT Topic 与消息中的设备编号是否一致
    topic_parts = message.topic.split("/")

    if (
        len(topic_parts) != 4
        or topic_parts[0] != "iot"
        or topic_parts[1] != "devices"
        or topic_parts[3] != "telemetry"
        or topic_parts[2] != telemetry_message.device_code
    ):

        logger.warning(
            "Topic and device_code mismatch: %s",
            message.topic
        )

        acknowledge_message(client, message)
        return

    # 3. 使用独立数据库 Session 保存数据
    try:

        with Session(engine) as session:

            saved = save_telemetry(
                session,
                telemetry_message
            )

    except DeviceNotFoundError as exc:

        logger.warning("%s", exc)

        # 未注册设备视为业务拒绝，记录后丢弃
        acknowledge_message(client, message)
        return

    except Exception:

        logger.exception(
            "Database processing failed. "
            "Message remains unacknowledged."
        )

        # 不 ACK，让 Broker 保留未确认消息。
        # 重新连接后可以重新投递。
        return

    # 4. 数据库操作完成后确认消息
    acknowledge_message(client, message)

    if saved:

        logger.info(
            "Telemetry saved: device=%s, message_id=%s",
            telemetry_message.device_code,
            telemetry_message.message_id
        )

    else:

        logger.info(
            "Duplicate message ignored: message_id=%s",
            telemetry_message.message_id
        )


def main():

    # 启动前确保数据库表已经注册和创建
    create_db_and_tables(engine)

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="iot-platform-worker",
        clean_session=False,
        manual_ack=True
    )

    client.on_connect = on_connect
    client.on_message = on_message

    try:

        logger.info("Starting MQTT Worker...")

        client.connect(
            BROKER_HOST,
            BROKER_PORT,
            keepalive=60
        )

        client.loop_forever()

    except KeyboardInterrupt:

        logger.info("MQTT Worker stopping...")

    finally:

        client.disconnect()


if __name__ == "__main__":
    main()
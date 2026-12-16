
import json

import paho.mqtt.client as mqtt


BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1883

TOPIC = "iot/devices/+/telemetry"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connected to MQTT broker.")

        client.subscribe(TOPIC, qos=1)

        print(f"Subscribed to: {TOPIC}")
    else:
        print(f"Connection rejected: {reason_code}")


def on_message(client, userdata, message):
    try:
        payload = json.loads(message.payload.decode("utf-8"))

        print("\n========== MQTT MESSAGE ==========")
        print(f"Topic: {message.topic}")
        print(f"Message ID: {payload['message_id']}")
        print(f"Device: {payload['device_code']}")
        print(f"Temperature: {payload['temperature']}")
        print(f"Humidity: {payload['humidity']}")
        print(f"Sequence: {payload['sequence']}")
        print(f"Timestamp: {payload['timestamp']}")

    except (UnicodeDecodeError, json.JSONDecodeError, KeyError) as exc:
        print(f"Invalid MQTT message: {exc}")


def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="iot-platform-subscriber"
    )

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(
        BROKER_HOST,
        BROKER_PORT,
        keepalive=60
    )

    print("Waiting for device messages...")

    client.loop_forever()


if __name__ == "__main__":
    main()

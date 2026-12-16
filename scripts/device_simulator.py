
import argparse
import json
import random
import time
import uuid
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1883


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("MQTT broker connected successfully.")
    else:
        print(f"MQTT connection failed: {reason_code}")


def main():
    parser = argparse.ArgumentParser(
        description="IoT device telemetry simulator"
    )

    parser.add_argument(
        "--device-code",
        default="TEMP-001",
        help="Unique device code"
    )

    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="Number of messages to publish"
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=5,
        help="Seconds between messages"
    )

    args = parser.parse_args()

    if args.count < 1 or args.interval < 0:
        parser.error("count must be positive and interval cannot be negative")

    topic = f"iot/devices/{args.device_code}/telemetry"

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"simulator-{args.device_code}"
    )

    client.on_connect = on_connect

    try:
        client.connect(
            BROKER_HOST,
            BROKER_PORT,
            keepalive=60
        )

        client.loop_start()

        for sequence in range(1, args.count + 1):

            payload = {
                "message_id": str(uuid.uuid4()),
                "device_code": args.device_code,
                "sequence": sequence,
                "temperature": round(
                    random.uniform(20, 35), 2
                ),
                "humidity": round(
                    random.uniform(30, 80), 2
                ),
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            message = json.dumps(payload)

            result = client.publish(
                topic,
                message,
                qos=1
            )

            result.wait_for_publish(timeout=10)

            if not result.is_published():
                raise TimeoutError("MQTT publish timeout")

            print(f"Published: {message}")

            if sequence < args.count:
                time.sleep(args.interval)

    except (OSError, TimeoutError) as exc:
        print(f"Device simulator error: {exc}")
        raise

    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()

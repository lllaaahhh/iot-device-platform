
import json
import random
from pathlib import Path

from locust import HttpUser, between, task


# 加载性能测试设备 ID
MANIFEST_PATH = Path(__file__).with_name("device_ids.json")

if not MANIFEST_PATH.exists():
    raise FileNotFoundError(
        "Device ID manifest not found. "
        "Run: python -m scripts.seed_performance_devices"
    )

DEVICE_IDS = json.loads(
    MANIFEST_PATH.read_text(encoding="utf-8")
)

if not DEVICE_IDS:
    raise RuntimeError("Device ID list is empty")


class DeviceAPIUser(HttpUser):

    wait_time = between(1, 2)

    @task(3)
    def list_devices(self):
        """
        随机分页查询，每页读取 100 台性能测试设备。
        """

        offset = random.randint(1, 901)

        with self.client.get(
            f"/devices?offset={offset}&limit=100",
            name="GET /devices (paginated)",
            catch_response=True
        ) as response:

            if response.status_code != 200:
                response.failure(
                    f"Unexpected status: {response.status_code}"
                )
                return

            try:
                data = response.json()
            except ValueError:
                response.failure("Invalid JSON response")
                return

            if not isinstance(data, list) or len(data) != 100:
                response.failure(
                    "Expected exactly 100 devices"
                )
                return

            if not all(
                item.get("device_code", "").startswith("PERF-")
                for item in data
            ):
                response.failure(
                    "Unexpected device in performance dataset"
                )

    @task(1)
    def get_device(self):
        """
        随机访问一台性能测试设备。
        """

        device_id = random.choice(DEVICE_IDS)

        with self.client.get(
            f"/devices/{device_id}",
            name="GET /devices/{id}",
            catch_response=True
        ) as response:

            if response.status_code != 200:
                response.failure(
                    f"Unexpected status: {response.status_code}"
                )
                return

            try:
                data = response.json()
            except ValueError:
                response.failure("Invalid JSON response")
                return

            if data.get("id") != device_id:
                response.failure("Unexpected device ID")
                return

            if not data.get("device_code", "").startswith("PERF-"):
                response.failure("Unexpected device")

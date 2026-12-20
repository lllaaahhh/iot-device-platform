
import argparse
import json
from pathlib import Path

from sqlalchemy import delete, func
from sqlmodel import Session, select

from app.database.session import engine, create_db_and_tables
from app.models.device import Device
from app.models.telemetry import Telemetry


PREFIX = "PERF"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 保存性能测试设备 ID 清单
DEVICE_IDS_FILE = (
    PROJECT_ROOT / "tests" / "performance" / "device_ids.json"
)


def seed_devices(count: int):
    """创建性能测试设备，并导出设备 ID。"""

    expected_codes = [
        f"{PREFIX}-{i:06d}"
        for i in range(1, count + 1)
    ]

    with Session(engine) as session:

        existing_codes = set(
            session.exec(
                select(Device.device_code).where(
                    Device.device_code.in_(expected_codes)
                )
            ).all()
        )

        new_devices = []

        for i, code in enumerate(expected_codes, start=1):
            if code not in existing_codes:
                new_devices.append(
                    Device(
                        device_code=code,
                        name=f"Performance Test Device {i:06d}",
                        device_type="load_test_sensor",
                    )
                )

        session.add_all(new_devices)
        session.commit()

        device_ids = session.exec(
            select(Device.id)
            .where(Device.device_code.in_(expected_codes))
            .order_by(Device.id)
        ).all()

        if len(device_ids) != count:
            raise RuntimeError(
                f"Expected {count} devices, found {len(device_ids)}"
            )

        # 导出真实数据库 ID
        DEVICE_IDS_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        DEVICE_IDS_FILE.write_text(
            json.dumps(device_ids, indent=2),
            encoding="utf-8"
        )

        total = session.exec(
            select(func.count())
            .select_from(Device)
            .where(Device.device_code.like(f"{PREFIX}-%"))
        ).one()

        print(f"New devices created: {len(new_devices)}")
        print(f"Performance devices found: {total}")
        print(f"Device IDs exported: {DEVICE_IDS_FILE}")
        print(f"Minimum device ID: {min(device_ids)}")
        print(f"Maximum device ID: {max(device_ids)}")


def cleanup_devices():
    """删除性能测试设备及其遥测记录。"""

    pattern = f"{PREFIX}-%"

    with Session(engine) as session:

        device_ids = select(Device.id).where(
            Device.device_code.like(pattern)
        )

        telemetry_result = session.exec(
            delete(Telemetry).where(
                Telemetry.device_id.in_(device_ids)
            )
        )

        device_result = session.exec(
            delete(Device).where(
                Device.device_code.like(pattern)
            )
        )

        session.commit()

        print(
            "Telemetry records deleted:",
            telemetry_result.rowcount
        )

        print(
            "Performance devices deleted:",
            device_result.rowcount
        )

    # 删除过期的 ID 清单
    if DEVICE_IDS_FILE.exists():
        DEVICE_IDS_FILE.unlink()
        print("Device ID manifest removed.")


def main():
    parser = argparse.ArgumentParser(
        description="Manage IoT performance test devices"
    )

    parser.add_argument(
        "--count",
        type=int,
        default=1000
    )

    parser.add_argument(
        "--cleanup",
        action="store_true"
    )

    args = parser.parse_args()

    if args.count < 1:
        parser.error("count must be positive")

    create_db_and_tables(engine)

    if args.cleanup:

        confirmation = input(
            "Delete all PERF-* devices and their telemetry? "
            "Type DELETE to confirm: "
        )

        if confirmation != "DELETE":
            print("Cleanup cancelled.")
            return

        cleanup_devices()

    else:
        seed_devices(args.count)


if __name__ == "__main__":
    main()

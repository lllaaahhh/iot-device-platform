import argparse
import logging
import time

from sqlmodel import Session

from app.database.session import engine, create_db_and_tables
from app.services.device_status_service import (
    mark_stale_devices_offline,
)


# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("device-status-monitor")


def main():
    parser = argparse.ArgumentParser(
        description="IoT device status monitor"
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=5,
        help="Seconds between status checks"
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Seconds before a device is considered offline"
    )

    args = parser.parse_args()

    if args.interval <= 0 or args.timeout <= 0:
        parser.error("interval and timeout must be positive")

    # 确保数据库表已经创建
    create_db_and_tables(engine)

    logger.info(
        "Device status monitor started. "
        "Interval=%s seconds, timeout=%s seconds",
        args.interval,
        args.timeout
    )

    try:
        while True:

            try:
                # 每次检查都创建独立 Session
                with Session(engine) as session:

                    changed = mark_stale_devices_offline(
                        session,
                        timeout_seconds=args.timeout
                    )

                if changed:
                    logger.warning(
                        "Marked %s device(s) offline",
                        changed
                    )

                else:
                    logger.debug(
                        "No stale devices found"
                    )

            except Exception:
                logger.exception(
                    "Device status check failed"
                )

            time.sleep(args.interval)

    except KeyboardInterrupt:
        logger.info("Device status monitor stopped.")


if __name__ == "__main__":
    main()
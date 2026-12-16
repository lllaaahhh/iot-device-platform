from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.models.device import Device


def mark_stale_devices_offline(
    session: Session,
    timeout_seconds: int = 30,
    now: datetime | None = None,
) -> int:
    """
    将超过指定时间未通信的在线设备标记为离线。

    返回：
        本次被更新为 offline 的设备数量。
    """

    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    current_time = now or datetime.now(timezone.utc)

    if current_time.tzinfo is None or current_time.utcoffset() is None:
        raise ValueError("now must include timezone information")

    cutoff_time = current_time - timedelta(
        seconds=timeout_seconds
    )

    statement = select(Device).where(
        Device.status == "online",
        Device.last_seen.is_not(None),
        Device.last_seen < cutoff_time,
    )

    stale_devices = session.exec(statement).all()

    for device in stale_devices:
        device.status = "offline"
        session.add(device)

    if stale_devices:
        session.commit()

    return len(stale_devices)
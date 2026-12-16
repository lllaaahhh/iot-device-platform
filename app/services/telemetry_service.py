from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models.device import Device
from app.models.telemetry import Telemetry
from app.schemas.telemetry import TelemetryMessage


class DeviceNotFoundError(Exception):
    """设备尚未注册。"""


def save_telemetry(
    session: Session,
    message: TelemetryMessage
) -> bool:
    """
    保存设备遥测数据。

    返回：
        True：成功新增记录
        False：消息已经处理过，不重复入库

    异常：
        DeviceNotFoundError：设备不存在
    """

    message_id = str(message.message_id)

    # 1. 检查消息是否已经处理过
    existing = session.exec(
        select(Telemetry).where(
            Telemetry.message_id == message_id
        )
    ).first()

    if existing is not None:
        return False

    # 2. 根据设备编号查询设备
    device = session.exec(
        select(Device).where(
            Device.device_code == message.device_code
        )
    ).first()

    if device is None:
        raise DeviceNotFoundError(
            f"Device not found: {message.device_code}"
        )

    # 3. 生成遥测记录
    received_at = datetime.now(timezone.utc)

    telemetry = Telemetry(
        device_id=device.id,
        message_id=message_id,
        sequence=message.sequence,
        temperature=message.temperature,
        humidity=message.humidity,
        recorded_at=message.timestamp,
        received_at=received_at
    )

    # 4. 更新设备状态
    device.status = "online"
    device.last_seen = received_at

    # 5. 在同一个事务中保存遥测数据和设备状态
    session.add(telemetry)
    session.add(device)

    try:
        session.commit()

    except IntegrityError:
        session.rollback()

        # 处理并发情况下，同一消息同时到达的情况
        existing = session.exec(
            select(Telemetry).where(
                Telemetry.message_id == message_id
            )
        ).first()

        if existing is not None:
            return False

        raise

    return True
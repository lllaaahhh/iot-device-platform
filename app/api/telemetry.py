from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.database.session import get_session
from app.models.device import Device
from app.models.telemetry import Telemetry
from app.schemas.telemetry import TelemetryRead


router = APIRouter(
    tags=["Telemetry"]
)


# 查询指定设备的历史遥测数据
@router.get(
    "/devices/{device_id}/telemetry",
    response_model=list[TelemetryRead]
)
def list_device_telemetry(
    device_id: int,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    session: Session = Depends(get_session)
):
    # 1. 检查设备是否存在
    device = session.get(Device, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    # 2. 查询该设备的遥测记录
    statement = (
        select(Telemetry)
        .where(Telemetry.device_id == device_id)
        .order_by(
            Telemetry.recorded_at.desc(),
            Telemetry.id.desc()
        )
        .offset(offset)
        .limit(limit)
    )

    return session.exec(statement).all()
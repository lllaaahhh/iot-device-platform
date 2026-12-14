from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status
)

from sqlmodel import Session, select

from app.database.session import get_session
from app.models.device import Device
from app.schemas.device import (
    DeviceCreate,
    DeviceRead,
    DeviceUpdate
)


router = APIRouter(
    prefix="/devices",
    tags=["Devices"]
)


# 1. 注册设备
@router.post(
    "",
    response_model=DeviceRead,
    status_code=status.HTTP_201_CREATED
)
def create_device(
    device_data: DeviceCreate,
    session: Session = Depends(get_session)
):
    existing_device = session.exec(
        select(Device).where(
            Device.device_code == device_data.device_code
        )
    ).first()

    if existing_device:
        raise HTTPException(
            status_code=409,
            detail="Device code already exists"
        )

    device = Device(**device_data.model_dump())

    session.add(device)
    session.commit()
    session.refresh(device)

    return device


# 2. 获取设备列表
@router.get(
    "",
    response_model=list[DeviceRead]
)
def list_devices(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    session: Session = Depends(get_session)
):
    statement = (
        select(Device)
        .order_by(Device.id)
        .offset(offset)
        .limit(limit)
    )

    return session.exec(statement).all()


# 3. 获取设备详情
@router.get(
    "/{device_id}",
    response_model=DeviceRead
)
def get_device(
    device_id: int,
    session: Session = Depends(get_session)
):
    device = session.get(Device, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    return device


# 4. 修改设备
@router.put(
    "/{device_id}",
    response_model=DeviceRead
)
def update_device(
    device_id: int,
    device_data: DeviceUpdate,
    session: Session = Depends(get_session)
):
    device = session.get(Device, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    device.name = device_data.name
    device.device_type = device_data.device_type

    session.add(device)
    session.commit()
    session.refresh(device)

    return device


# 5. 删除设备
@router.delete(
    "/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_device(
    device_id: int,
    session: Session = Depends(get_session)
):
    device = session.get(Device, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    session.delete(device)
    session.commit()

    return Response(status_code=204)

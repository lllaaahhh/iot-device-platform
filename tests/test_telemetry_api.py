import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlmodel import Session

from app.models.telemetry import Telemetry


def create_device(client, device_code="TEMP-001"):
    response = client.post(
        "/devices",
        json={
            "device_code": device_code,
            "name": "温度监测终端",
            "device_type": "temperature"
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


def add_telemetry(test_engine, device_id, sequence, recorded_at):
    telemetry = Telemetry(
        device_id=device_id,
        message_id=str(uuid4()),
        sequence=sequence,
        temperature=20.0 + sequence,
        humidity=50.0 + sequence,
        recorded_at=recorded_at
    )

    with Session(test_engine) as session:
        session.add(telemetry)
        session.commit()


def test_list_device_telemetry(client, test_engine):
    device_id = create_device(client, "TEMP-001")
    other_device_id = create_device(client, "TEMP-002")

    base_time = datetime(
        2026, 12, 19, 10, 0,
        tzinfo=timezone.utc
    )

    for sequence in range(1, 4):
        add_telemetry(
            test_engine,
            device_id,
            sequence,
            base_time + timedelta(minutes=sequence)
        )

    add_telemetry(
        test_engine,
        other_device_id,
        100,
        base_time
    )

    response = client.get(
        f"/devices/{device_id}/telemetry"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 3
    assert all(item["device_id"] == device_id for item in data)
    assert [item["sequence"] for item in data] == [3, 2, 1]


def test_list_device_telemetry_pagination(client, test_engine):
    device_id = create_device(client)

    base_time = datetime(
        2026, 12, 19, 10, 0,
        tzinfo=timezone.utc
    )

    for sequence in range(1, 4):
        add_telemetry(
            test_engine,
            device_id,
            sequence,
            base_time + timedelta(minutes=sequence)
        )

    response = client.get(
        f"/devices/{device_id}/telemetry?offset=1&limit=1"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["sequence"] == 2


def test_list_telemetry_of_missing_device(client):
    response = client.get("/devices/9999/telemetry")

    assert response.status_code == 404
    assert response.json()["detail"] == "Device not found"


def test_list_device_telemetry_empty(client):
    device_id = create_device(client)

    response = client.get(
        f"/devices/{device_id}/telemetry"
    )

    assert response.status_code == 200
    assert response.json() == []


# ==============================
# 遥测历史查询分页边界测试
# ==============================

@pytest.mark.parametrize(
    ("offset", "limit"),
    [
        (-1, 1),
        (0, 0),
        (0, 101),
    ]
)
def test_invalid_telemetry_pagination_parameters(
    client, offset, limit
):
    """
    测试非法遥测分页参数是否被拒绝。
    """
    device_id = create_device(client)

    response = client.get(
        f"/devices/{device_id}/telemetry"
        f"?offset={offset}&limit={limit}"
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "limit",
    [1, 100]
)
def test_valid_telemetry_limit_boundaries(
    client, test_engine, limit
):
    """
    测试 limit 最小值和最大值。
    """
    device_id = create_device(client)

    base_time = datetime(
        2026, 12, 20, 10, 0,
        tzinfo=timezone.utc
    )

    for sequence in range(1, 3):
        add_telemetry(
            test_engine,
            device_id,
            sequence,
            base_time + timedelta(minutes=sequence)
        )

    response = client.get(
        f"/devices/{device_id}/telemetry"
        f"?offset=0&limit={limit}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == min(limit, 2)


def test_telemetry_offset_exceeds_total_records(
    client, test_engine
):
    """
    测试 offset 超过遥测记录总数时返回空数组。
    """
    device_id = create_device(client)

    base_time = datetime(
        2026, 12, 20, 10, 0,
        tzinfo=timezone.utc
    )

    for sequence in range(1, 3):
        add_telemetry(
            test_engine,
            device_id,
            sequence,
            base_time + timedelta(minutes=sequence)
        )

    response = client.get(
        f"/devices/{device_id}/telemetry?offset=2&limit=10"
    )

    assert response.status_code == 200
    assert response.json() == []
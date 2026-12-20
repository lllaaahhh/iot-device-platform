
import pytest


def create_device(client, device_code="TEMP-001"):
    return client.post(
        "/devices",
        json={
            "device_code": device_code,
            "name": "温度监测终端",
            "device_type": "temperature"
        }
    )


def test_create_device(client):
    response = create_device(client)

    assert response.status_code == 201

    data = response.json()

    assert data["device_code"] == "TEMP-001"
    assert data["name"] == "温度监测终端"
    assert data["status"] == "offline"
    assert data["id"] is not None


def test_duplicate_device_code(client):
    first = create_device(client)
    second = create_device(client)

    assert first.status_code == 201
    assert second.status_code == 409
    response = client.get("/devices")

    assert response.status_code == 200
    assert len(response.json()) == 1

    # 冲突之后，数据库仍然可以正常写入
    third = create_device(client, "TEMP-002")

    assert third.status_code == 201

def test_list_devices(client):
    create_device(client, "TEMP-001")
    create_device(client, "TEMP-002")

    response = client.get("/devices")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_devices_pagination(client):
    create_device(client, "TEMP-001")
    create_device(client, "TEMP-002")
    create_device(client, "TEMP-003")

    response = client.get("/devices?offset=1&limit=1")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_device(client):
    created = create_device(client)
    device_id = created.json()["id"]

    response = client.get(f"/devices/{device_id}")

    assert response.status_code == 200
    assert response.json()["device_code"] == "TEMP-001"


def test_get_missing_device(client):
    response = client.get("/devices/9999")

    assert response.status_code == 404


def test_update_device(client):
    created = create_device(client)
    device_id = created.json()["id"]

    response = client.put(
        f"/devices/{device_id}",
        json={
            "name": "仓库温度监测终端",
            "device_type": "temperature"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "仓库温度监测终端"

    # 再次查询，检查数据是否真正保存
    check = client.get(f"/devices/{device_id}")

    assert check.json()["name"] == "仓库温度监测终端"


def test_update_missing_device(client):
    response = client.put(
        "/devices/9999",
        json={
            "name": "不存在的设备",
            "device_type": "temperature"
        }
    )

    assert response.status_code == 404


def test_delete_device(client):
    created = create_device(client)
    device_id = created.json()["id"]

    response = client.delete(f"/devices/{device_id}")

    assert response.status_code == 204

    check = client.get(f"/devices/{device_id}")

    assert check.status_code == 404


def test_delete_missing_device(client):
    response = client.delete("/devices/9999")

    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {
            "device_code": "",
            "name": "测试设备",
            "device_type": "temperature"
        },
        {
            "device_code": "TEMP-002",
            "device_type": "temperature"
        },
        {
            "device_code": "T" * 65,
            "name": "测试设备",
            "device_type": "temperature"
        }
    ]
)
def test_invalid_device_data(client, payload):
    response = client.post("/devices", json=payload)

    assert response.status_code == 422

# ==============================
# 设备列表分页边界值测试
# ==============================

@pytest.mark.parametrize(
    ("offset", "limit"),
    [
        (-1, 1),
        (0, 0),
        (0, 101),
    ]
)
def test_invalid_pagination_parameters(client, offset, limit):
    """
    测试非法分页参数是否被拒绝。
    """
    response = client.get(
        f"/devices?offset={offset}&limit={limit}"
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "limit",
    [1, 100]
)
def test_valid_pagination_limit_boundaries(client, limit):
    """
    测试 limit 最小值和最大值是否被接受。
    """
    create_device(client)

    response = client.get(
        f"/devices?offset=0&limit={limit}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_pagination_offset_exceeds_total_records(client):
    """
    测试 offset 超过数据总量时是否返回空数组。
    """
    create_device(client, "TEMP-001")
    create_device(client, "TEMP-002")

    response = client.get(
        "/devices?offset=2&limit=10"
    )

    assert response.status_code == 200
    assert response.json() == []

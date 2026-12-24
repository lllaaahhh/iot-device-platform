# IoT Device Management Platform

**IoT 设备管理与自动化测试平台**

一个基于 Python、FastAPI 和 MQTT 的 IoT 设备管理项目，实现设备注册管理、遥测数据采集、数据持久化、设备状态监控、历史数据查询，以及自动化测试和容器化部署。

[![CI](https://github.com/lllaaahhh/iot-device-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/lllaaahhh/iot-device-platform/actions/workflows/ci.yml)

## 1. 项目简介

本项目模拟一个小型 IoT 设备管理平台。

设备通过 MQTT 协议向平台上报温湿度数据，平台由 MQTT Worker 接收并校验消息，将有效数据保存到 SQLite 数据库，同时更新设备在线状态。

用户可以通过 FastAPI 提供的 REST API 管理设备、查询设备状态以及获取历史遥测数据。

项目重点不仅是实现业务功能，还包括自动化测试、性能测试、Docker 部署和持续集成。

## 2. 核心功能

| 模块 | 实现内容 |
|---|---|
| 设备管理 | 设备注册、列表查询、详情查询、修改和删除 |
| MQTT 消息处理 | 接收设备遥测消息、数据校验、未知设备拒绝 |
| 数据持久化 | 使用 SQLite 保存设备信息和遥测记录 |
| 消息去重 | 使用 message_id 避免重复消息重复入库 |
| 状态监控 | 根据设备最后上报时间更新在线状态 |
| 历史数据查询 | 支持指定设备查询、时间倒序和分页 |
| 自动化测试 | 使用 pytest 和 FastAPI TestClient |
| 性能测试 | 使用 Locust 模拟 HTTP API 用户请求 |
| 容器化部署 | 使用 Docker Compose 编排多个服务 |
| 持续集成 | 使用 GitHub Actions 自动运行测试 |

## 3. 系统架构

```mermaid
flowchart TD
    A[IoT Device Simulator] -->|MQTT Publish| B[Mosquitto Broker]
    B -->|Subscribe| C[MQTT Worker]
    C --> D[Telemetry Validation]
    D --> E[Telemetry Service]
    E --> F[(SQLite Database)]

    G[Device Status Monitor] --> F

    H[API Client / Swagger] --> I[FastAPI]
    I --> J[Device API]
    I --> K[Telemetry API]
    J --> F
    K --> F

    L[pytest] --> I
    M[Locust] --> I

    N[GitHub Actions] --> L
```

### 服务说明

- **FastAPI**：提供设备管理、遥测查询和健康检查接口。
- **Mosquitto**：MQTT 消息代理，负责接收设备发布的消息。
- **MQTT Worker**：订阅遥测主题，完成消息校验、去重和数据库写入。
- **Device Status Monitor**：定期检查设备最后上报时间，更新设备在线状态。
- **SQLite**：保存设备和遥测数据。
- **pytest**：验证接口和业务逻辑。
- **Locust**：模拟用户访问 HTTP API，观察系统响应情况。
- **GitHub Actions**：在代码推送或 Pull Request 时自动执行测试。

## 4. 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.10 | 主要开发语言 |
| FastAPI | REST API |
| SQLModel | 数据模型和数据库交互 |
| SQLite | 数据持久化 |
| Pydantic | 请求数据校验 |
| MQTT / Mosquitto | 设备消息通信 |
| Paho MQTT | Python MQTT 客户端 |
| pytest | 自动化测试 |
| pytest-cov | 测试覆盖率统计 |
| Locust | 性能测试 |
| Docker | 应用容器化 |
| Docker Compose | 多服务编排 |
| GitHub Actions | CI 持续集成 |

## 5. 项目目录

```text
iot-device-platform/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── api/
│   │   ├── devices.py
│   │   └── telemetry.py
│   ├── database/
│   │   ├── init_db.py
│   │   └── session.py
│   ├── models/
│   │   ├── device.py
│   │   └── telemetry.py
│   ├── schemas/
│   │   ├── device.py
│   │   └── telemetry.py
│   ├── services/
│   │   ├── device_status_service.py
│   │   └── telemetry_service.py
│   └── main.py
├── deploy/
│   └── mosquitto/
│       └── mosquitto.conf
├── scripts/
│   ├── device_simulator.py
│   ├── device_status_monitor.py
│   ├── mqtt_subscriber.py
│   ├── mqtt_worker.py
│   └── seed_performance_devices.py
├── tests/
│   ├── performance/
│   │   └── locustfile.py
│   ├── test_devices.py
│   ├── test_health.py
│   ├── test_telemetry.py
│   └── test_telemetry_api.py
├── reports/
│   └── performance/
├── docker-compose.yml
├── dockerfile
├── requirements.txt
├── requirements-dev.txt
└── pytest.ini
```

## 6. 环境准备

### 基础环境

- Python 3.10
- pip
- Git

如需使用完整容器化部署，还需要：

- Docker
- Docker Compose

### 安装项目依赖

```bash
git clone https://github.com/lllaaahhh/iot-device-platform.git

cd iot-device-platform

python -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

python -m pip install -r requirements-dev.txt
```

## 7. 本地运行

### 7.1 启动 FastAPI

```bash
python -m uvicorn app.main:app --reload
```

默认访问地址：

- API： http://localhost:8000
- Swagger： http://localhost:8000/docs
- 健康检查： http://localhost:8000/health

### 7.2 启动 MQTT Broker

确保本机已安装 Mosquitto，然后运行：

```bash
mosquitto -v
```

### 7.3 启动 MQTT Worker

```bash
python -m scripts.mqtt_worker
```

### 7.4 启动设备状态监控

```bash
python -m scripts.device_status_monitor --interval 5 --timeout 30
```

### 7.5 注册测试设备

先通过 Swagger 的 `POST /devices` 注册设备，例如：

```json
{
  "device_code": "TEMP-001",
  "name": "测试温湿度传感器",
  "device_type": "temperature_humidity"
}
```

### 7.6 启动设备模拟器

```bash
python -m scripts.device_simulator \
  --device-code TEMP-001 \
  --count 10 \
  --interval 2
```

模拟器将通过 MQTT 发布温湿度数据。

MQTT Worker 接收消息后进行校验，并将有效记录写入数据库。

## 8. API 接口

| Method | Endpoint | 说明 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/devices` | 注册设备 |
| GET | `/devices` | 查询设备列表 |
| GET | `/devices/{device_id}` | 查询设备详情 |
| PUT | `/devices/{device_id}` | 修改设备 |
| DELETE | `/devices/{device_id}` | 删除设备 |
| GET | `/devices/{device_id}/telemetry` | 查询设备历史遥测数据 |

### 遥测历史查询

请求示例：

```http
GET /devices/2/telemetry?offset=0&limit=10
```

支持：

- 按设备 ID 查询遥测记录。
- 按采集时间倒序排列。
- 支持 offset 和 limit 分页。
- 不存在的设备返回 404。
- 没有遥测记录的设备返回空数组。

## 9. 自动化测试

本项目使用 pytest 测试 API 和核心业务逻辑。

运行全部测试：

```bash
python -m pytest -v
```

生成覆盖率报告：

```bash
python -m pytest -v \
  --cov=app \
  --cov=scripts.mqtt_worker \
  --cov-report=term-missing
```

### 测试覆盖范围

- 设备 CRUD 接口及分页参数边界。
- 设备请求数据校验和异常处理。
- 遥测温度、湿度边界值测试。
- 消息 UUID、时间戳和时区校验。
- 遥测序号及额外字段校验。
- MQTT Worker JSON 解析和消息校验。
- MQTT Topic 与设备编号一致性检查。
- MQTT 消息 ACK 确认机制。
- 重复消息和数据库完整性异常处理。
- MQTT Worker 启动、连接及退出流程。
- 设备在线状态监控及参数校验。
- 遥测历史查询、数据隔离及分页边界。
- 基础健康检查和首页接口。

### 当前测试结果

最近一次本地自动化测试结果：

| 指标 | 结果 |
|---|---:|
| 常规 pytest 测试实例 | 76 |
| 常规测试通过 | 76 |
| 常规测试失败 | 0 |
| 真实 MQTT 集成测试 | 3 |
| MQTT 集成测试通过 | 3 |
| 本地代码覆盖率 | 98% |

覆盖率统计范围：
- app/
- scripts/mqtt_worker.py

以上为当前开发环境的一次测试结果，后续代码变更可能使结果发生变化。

### 真实 MQTT 集成测试

除了使用 Mock 的单元测试，项目还包含真实 MQTT 集成测试。

集成测试使用独立的 Docker Compose 环境，避免影响开发环境中的设备和遥测数据。

#### 测试环境

| 服务 | 地址 |
|---|---|
| FastAPI | http://localhost:18000 |
| Mosquitto | localhost:11883 |
| MQTT Worker | Docker 容器内部 |
| SQLite | 独立 Docker 数据卷 |

#### 启动集成测试环境

```bash
docker compose -p iot-device-platform-integration \
  -f docker-compose.integration.yml up -d --build

也就是三个反引号，单独占一行。

保存并退出 nano：

1. `Ctrl + O`
2. 回车
3. `Ctrl + X`

## 第二步：检查 README

执行：

```bash
sed -n '315,330p' README.md

## 10. 性能测试

使用 Locust 对设备管理 HTTP API 进行负载测试。

### 测试范围

- GET /devices：分页查询。
- GET /devices/{id}：设备详情查询。
- 测试数据集：1000 台性能测试设备。
- 模拟用户：20 和 50 个虚拟用户。
- 分页查询与详情查询任务权重：3:1。


### 基准测试结果

| 指标 | 20 用户 | 50 用户 |
|---|---:|---:|
| 请求总数 | 877 | 2171 |
| 失败请求 | 0 | 0 |
| 吞吐量 | 12.69 req/s | 31.42 req/s |
| 平均响应时间 | 9.35 ms | 9.17 ms |
| P95 | 14 ms | 14 ms |
| P99 | 19 ms | 130 ms |

测试结果来自当前开发环境，不代表生产环境的性能保证。

本次 Locust 测试针对 HTTP 查询接口，不代表 1000 台设备同时通过 MQTT 上报数据的压力测试。

详细统计结果及历史数据见：

`reports/performance/`

## 11. Docker 部署

使用 Docker Compose 启动服务：

```bash
docker compose up -d --build
```

检查容器状态：

```bash
docker compose ps
```

查看 MQTT Worker 日志：

```bash
docker compose logs -f mqtt-worker
```

查看 API 日志：

```bash
docker compose logs -f api
```

当前 Compose 包含四个服务：

| 服务 | 用途 |
|---|---|
| api | FastAPI 接口服务 |
| mosquitto | MQTT Broker |
| mqtt-worker | MQTT 消息处理 |
| device-status-monitor | 设备状态监控 |

数据使用 Docker 命名卷持久化。

停止服务：

```bash
docker compose down
```

## 12. GitHub Actions CI

项目使用 GitHub Actions 实现持续集成。

触发条件：

- Push 到 main 分支。
- Pull Request 指向 main 分支。
- 手动触发 workflow_dispatch。

CI 自动执行：

1. 拉取代码。
2. 配置 Python 3.10 环境。
3. 安装项目依赖。
4. 执行 pytest 自动化测试。
5. 输出代码覆盖率统计。

工作流配置：

`.github/workflows/ci.yml`

## 13. 已知局限与后续改进

当前项目主要用于学习、工程实践和功能验证，尚不属于生产级 IoT 平台。

目前仍有以下改进方向：

- MQTT Broker 增加认证和 TLS 加密。
- API 增加身份认证和权限控制。
- SQLite 后续可根据部署规模迁移到 PostgreSQL。
- 增加真实 MQTT 消息链路的集成测试。
- 增加更全面的异常场景和并发测试。
- 完善服务健康检查和启动就绪机制。
- 增加持续监控、日志和指标采集。
- 完善性能测试环境记录和可复现性。

特别说明：当前 Mosquitto 配置使用匿名访问，适合本地开发验证，不应直接作为公网生产部署配置。


## 14. 项目地址

GitHub：

https://github.com/lllaaahhh/iot-device-platform

欢迎查看项目代码、自动化测试和性能测试记录。

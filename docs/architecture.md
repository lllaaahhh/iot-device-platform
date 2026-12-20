# IoT Device Management Platform — System Architecture

## 1. Architecture Overview

This project implements a small IoT device management platform.

The system uses MQTT for device-to-platform communication and FastAPI to provide REST APIs.

The main runtime components are:

- FastAPI Application
- Mosquitto MQTT Broker
- MQTT Worker
- Device Status Monitor
- SQLite Database

The platform supports device management, telemetry ingestion, data validation, telemetry persistence, device status monitoring and historical data queries.

## 2. System Architecture

```mermaid
flowchart TB
    subgraph Device_Layer["Device Layer"]
        SIM["IoT Device Simulator"]
    end

    subgraph Messaging_Layer["Messaging Layer"]
        MQTT["Mosquitto MQTT Broker"]
    end

    subgraph Application_Layer["Application Layer"]
        WORKER["MQTT Worker"]
        VALIDATOR["Pydantic Validation"]
        SERVICE["Telemetry Service"]
        MONITOR["Device Status Monitor"]
        API["FastAPI Application"]
        DEVICE_API["Device Management API"]
        TELEMETRY_API["Telemetry History API"]
    end

    subgraph Storage_Layer["Storage Layer"]
        DB[("SQLite Database")]
    end

    SIM -->|"MQTT Publish"| MQTT
    MQTT -->|"MQTT Subscribe"| WORKER
    WORKER --> VALIDATOR
    VALIDATOR --> SERVICE
    SERVICE -->|"Insert telemetry and update device"| DB

    MONITOR -->|"Check device activity"| DB

    API --> DEVICE_API
    API --> TELEMETRY_API
    DEVICE_API --> DB
    TELEMETRY_API --> DB
```

## 3. Component Responsibilities

### 3.1 IoT Device Simulator

File: `scripts/device_simulator.py`

Responsibilities:

- Simulates IoT devices.
- Generates temperature and humidity readings.
- Generates unique message IDs.
- Publishes JSON messages through MQTT.

MQTT topic format:

```text
iot/devices/{device_code}/telemetry
```

### 3.2 Mosquitto MQTT Broker

Configuration: `deploy/mosquitto/mosquitto.conf`

Responsibilities:

- Receives MQTT messages from device clients.
- Routes messages to subscribed clients.
- Provides the messaging layer between devices and the MQTT Worker.

### 3.3 MQTT Worker

File: `scripts/mqtt_worker.py`

Responsibilities:

- Connects to the MQTT Broker.
- Subscribes to `iot/devices/+/telemetry`.
- Parses incoming JSON messages.
- Validates message fields using Pydantic.
- Rejects invalid messages.
- Calls the telemetry service to persist valid messages.

### 3.4 Telemetry Service

File: `app/services/telemetry_service.py`

Responsibilities:

- Checks whether the reported device exists.
- Detects duplicate messages using `message_id`.
- Saves telemetry records.
- Updates device online status and last-seen time.
- Handles database integrity errors.

### 3.5 Device Status Monitor

File: `scripts/device_status_monitor.py`

Responsibilities:

- Periodically checks device activity.
- Marks devices offline when their last report exceeds the configured timeout.
- Preserves the last-seen timestamp.

Current development settings:

- Check interval: 5 seconds.
- Offline timeout: 30 seconds.

### 3.6 FastAPI Application

File: `app/main.py`

The application provides two main API modules.

**Device Management API**

File: `app/api/devices.py`

- Register devices.
- List devices with pagination.
- Retrieve device details.
- Update device information.
- Delete devices.

**Telemetry History API**

File: `app/api/telemetry.py`

- Retrieve telemetry records for a specified device.
- Support offset and limit pagination.
- Return records ordered by collection time in descending order.
- Return HTTP 404 when the requested device does not exist.

### 3.7 Database Layer

Models:

- `app/models/device.py`
- `app/models/telemetry.py`

The database stores:

- Device identifiers and metadata.
- Device online status and last-seen timestamps.
- Telemetry message IDs and sequence numbers.
- Temperature and humidity readings.
- Device collection timestamps.
- Platform receive timestamps.

## 4. MQTT Telemetry Data Flow

```mermaid
sequenceDiagram
    participant SIM as Device Simulator
    participant MQTT as Mosquitto
    participant WORKER as MQTT Worker
    participant VALIDATOR as Pydantic
    participant SERVICE as Telemetry Service
    participant DB as SQLite

    SIM->>MQTT: Publish telemetry JSON
    MQTT->>WORKER: Deliver subscribed message
    WORKER->>VALIDATOR: Validate payload

    alt Invalid message
        VALIDATOR-->>WORKER: Validation error
        WORKER-->>WORKER: Reject message
    else Valid message
        VALIDATOR-->>WORKER: Validated data
        WORKER->>SERVICE: Save telemetry
        SERVICE->>DB: Check device and duplicate message
        SERVICE->>DB: Insert telemetry and update device
        DB-->>SERVICE: Commit transaction
        SERVICE-->>WORKER: Return save result
    end
```

## 5. Telemetry Query Flow

```mermaid
sequenceDiagram
    participant CLIENT as API Client
    participant API as FastAPI
    participant ROUTER as Telemetry Router
    participant DB as SQLite

    CLIENT->>API: GET /devices/{id}/telemetry
    API->>ROUTER: Route request
    ROUTER->>DB: Check device existence

    alt Device not found
        DB-->>ROUTER: No device
        ROUTER-->>CLIENT: 404 Not Found
    else Device exists
        ROUTER->>DB: Query telemetry with pagination
        DB-->>ROUTER: Ordered telemetry records
        ROUTER-->>CLIENT: 200 OK + JSON records
    end
```

## 6. Docker Deployment Architecture

The platform uses Docker Compose to manage four runtime services.

| Container | Responsibility | Port |
|---|---|---|
| `iot-api` | REST API | 8000 |
| `iot-mosquitto` | MQTT Broker | 1883 |
| `iot-mqtt-worker` | MQTT message processing | Internal |
| `iot-status-monitor` | Device status monitoring | Internal |

### Persistent Volumes

- `iot_data`: Shared SQLite database storage used by the API, MQTT Worker and status monitor.
- `mosquitto_data`: Persistent Mosquitto data.

### Service Communication

Inside Docker Compose, the MQTT Worker connects to Mosquitto through the service name:

```text
MQTT_BROKER_HOST=mosquitto
MQTT_BROKER_PORT=1883
```

Containers communicate through the Compose network.

## 7. Testing and Continuous Integration

The project includes the following testing components:

| Tool | Responsibility |
|---|---|
| pytest | Automated functional tests |
| FastAPI TestClient | API testing |
| SQLite in-memory database | Test data isolation |
| pytest-cov | Code coverage measurement |
| Locust | HTTP API load testing |
| GitHub Actions | Automated CI execution |

The CI workflow is defined in:

```text
.github/workflows/ci.yml
```

It runs automated tests on pushes to the `main` branch and pull requests targeting `main`.

## 8. Current Architecture Limitations

This architecture is intended for development and engineering practice, not production deployment.

Known limitations:

- Mosquitto currently allows anonymous access.
- MQTT communication does not currently enforce TLS.
- API authentication and authorization are not implemented.
- SQLite is used as the database.
- Docker Compose does not yet include comprehensive service readiness checks.
- Centralized logging and monitoring are not implemented.

These limitations provide directions for future development.


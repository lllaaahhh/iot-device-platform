# IoT Device Management Platform — Test Plan

## 1. 测试概述

### 1.1 测试目标

验证 IoT Device Management Platform 的核心业务功能和接口行为，确保设备管理、MQTT 遥测数据处理、设备状态监控和历史数据查询功能符合预期。

重点验证：

- REST API 的正确性。
- 请求参数校验和异常处理。
- 遥测数据的正确存储。
- 重复消息处理。
- 设备在线状态更新。
- 历史数据查询和分页。
- 系统在一定 HTTP 并发负载下的表现。

### 1.2 测试范围

本次测试覆盖：

1. 设备管理模块。
2. 遥测数据处理模块。
3. 遥测历史查询 API。
4. 健康检查和首页接口。
5. HTTP API 性能测试。
6. 自动化测试和持续集成流程。

### 1.3 不在本次自动化测试范围内

- 真实硬件设备兼容性测试。
- MQTT Broker 高并发压力测试。
- 完整的 MQTT 故障恢复自动化测试。
- API 身份认证和权限测试。
- 公网部署安全测试。

这些项目作为后续测试扩展方向。

## 2. 测试环境

| 项目 | 配置 |
|---|---|
| 操作系统 | Ubuntu 22.04 / WSL2 |
| Python | 3.10.12 |
| Web 框架 | FastAPI |
| 数据库 | SQLite |
| ORM | SQLModel |
| 自动化测试 | pytest |
| API 测试客户端 | FastAPI TestClient |
| 覆盖率工具 | pytest-cov |
| 性能测试工具 | Locust |
| 容器环境 | Docker / Docker Compose |
| CI 平台 | GitHub Actions |

### 2.1 测试数据库

API 测试使用 SQLite 内存数据库，通过独立测试引擎隔离测试数据。

遥测业务测试使用独立 SQLite 测试数据库，并开启 SQLite 外键约束。

### 2.2 测试执行命令

执行全部测试：

```bash
python -m pytest -v
```

执行覆盖率统计：

```bash
python -m pytest -v --cov=app --cov-report=term-missing
```

## 3. 测试策略

### 3.1 功能测试

验证 API 和业务逻辑是否符合预期。

### 3.2 参数校验测试

使用等价类划分和边界值分析，检查输入数据的合法性。

### 3.3 异常测试

模拟设备不存在、重复消息、非法数据等异常场景，检查系统能否正确处理。

### 3.4 数据一致性测试

检查数据写入后能否正确查询，以及重复消息是否造成重复数据。

### 3.5 性能测试

使用 Locust 模拟 HTTP 用户请求，观察接口响应时间、吞吐量和失败率。

### 3.6 持续集成测试

通过 GitHub Actions 自动执行 pytest，确保代码变更不会破坏现有测试。

## 4. 已实现测试用例

当前 pytest 共收集 76 个测试实例，覆盖以下模块。

说明：下表按照测试场景归类，参数化测试会产生多个 pytest 测试实例，因此表格行数不等于 pytest 实际收集数量。

### 4.1 设备管理模块

| 编号 | 测试场景 | 输入条件 | 预期结果 |
|---|---|---|---|
| DEV-001 | 注册合法设备 | 合法设备编号和信息 | HTTP 201 |
| DEV-002 | 重复设备编号 | 注册相同编号两次 | 第二次返回 409 |
| DEV-003 | 冲突后继续注册 | 冲突后注册其他设备 | 注册成功 |
| DEV-004 | 查询设备列表 | 存在多台设备 | HTTP 200 |
| DEV-005 | 正常分页查询 | offset=1，limit=1 | 返回一条记录 |
| DEV-006 | 查询存在的设备 | 合法 device_id | HTTP 200 |
| DEV-007 | 查询不存在的设备 | 不存在的 device_id | HTTP 404 |
| DEV-008 | 修改设备信息 | 修改名称和类型 | HTTP 200，数据保存 |
| DEV-009 | 修改不存在的设备 | 不存在的 device_id | HTTP 404 |
| DEV-010 | 删除存在的设备 | 合法 device_id | HTTP 204 |
| DEV-011 | 删除不存在的设备 | 不存在的 device_id | HTTP 404 |
| DEV-012 | 设备请求数据异常 | 空编号、缺少名称、编号超长 | HTTP 422 |
| DEV-013 | 非法分页参数 | offset=-1、limit=0、limit=101 | HTTP 422 |
| DEV-014 | 合法分页边界 | limit=1、limit=100 | HTTP 200 |
| DEV-015 | offset 超过数据量 | offset 大于记录数量 | HTTP 200，返回空数组 |

本模块共 19 个 pytest 测试实例。

### 4.2 遥测业务模块

| 编号 | 测试场景 | 输入条件 | 预期结果 |
|---|---|---|---|
| TEL-001 | 合法遥测消息入库 | 已注册设备及合法消息 | 新增一条遥测记录 |
| TEL-002 | 设备状态更新 | 收到合法消息 | 状态变为 online，更新 last_seen |
| TEL-003 | 重复消息处理 | 相同 message_id 再次提交 | 不重复入库 |
| TEL-004 | 未注册设备上报 | device_code 不存在 | 抛出 DeviceNotFoundError |
| TEL-005 | 温度和湿度超过上限 | 对应字段为 101 | ValidationError |
| TEL-006 | 设备超时离线 | 超过离线阈值未上报 | 状态变为 offline |
| TEL-007 | 设备近期有通信 | 最近仍有上报 | 保持 online |
| TEL-008 | 传感器合法边界值 | 温度 -50、100；湿度 0、100 | 校验通过 |
| TEL-009 | 传感器越界值 | 温度 -51、101；湿度 -1、101 | 校验失败 |
| TEL-010 | 非法消息序号 | sequence=0 或 -1 | 校验失败 |
| TEL-011 | 合法最小消息序号 | sequence=1 | 校验通过 |
| TEL-012 | 非法 UUID | 非法 UUID 字符串或空字符串 | 校验失败 |
| TEL-013 | 非法时间戳 | 格式错误或缺少时区 | 校验失败 |
| TEL-014 | 时区标准化 | 输入带 +08:00 的时间 | 转换为 UTC |
| TEL-015 | 未定义额外字段 | 消息包含 unexpected_field | 校验失败 |
| TEL-016 | 并发重复消息冲突 | 提交时发生唯一约束冲突，重新查询发现记录 | 回滚并返回 False |
| TEL-017 | 其他完整性异常 | IntegrityError 后未发现重复记录 | 继续抛出异常 |
| TEL-018 | 非法离线超时时间 | timeout_seconds=0 或 -1 | 抛出 ValueError |
| TEL-019 | 无时区的当前时间 | now 不包含时区 | 抛出 ValueError |

本模块共 29 个 pytest 测试实例。

数据库完整性异常测试使用 Mock 模拟提交冲突，用于验证异常处理逻辑，不等同于真实多线程并发压力测试。

### 4.3 遥测历史查询 API

| 编号 | 测试场景 | 输入条件 | 预期结果 |
|---|---|---|---|
| API-001 | 查询设备历史数据 | 指定存在的设备 ID | HTTP 200 |
| API-002 | 多设备数据隔离 | 多台设备均有遥测记录 | 仅返回目标设备记录 |
| API-003 | 历史记录排序 | 多条不同时间的记录 | 最新记录优先 |
| API-004 | 正常分页查询 | offset=1，limit=1 | 返回指定分页数据 |
| API-005 | 查询不存在的设备 | 不存在的 device_id | HTTP 404 |
| API-006 | 查询空历史 | 设备存在但没有记录 | HTTP 200，返回 [] |
| API-007 | 非法分页参数 | offset=-1、limit=0、limit=101 | HTTP 422 |
| API-008 | limit 合法边界 | limit=1、limit=100 | HTTP 200 |
| API-009 | offset 超过记录数量 | offset=2，数据库只有两条记录 | HTTP 200，返回 [] |

本模块共 10 个 pytest 测试实例。

### 4.4 基础接口模块

| 编号 | 测试场景 | 预期结果 |
|---|---|---|
| BASIC-001 | GET /health | HTTP 200，返回正常状态 |
| BASIC-002 | GET / | HTTP 200，返回欢迎信息 |

本模块共 2 个 pytest 测试实例。

### 4.5 MQTT Worker 模块

本模块通过 Mock 模拟 MQTT Client 和数据库 Session，对 Worker 消息处理及生命周期进行单元测试。

| 编号 | 测试场景 | 预期结果 |
|---|---|---|
| MQTT-001 | 非法 JSON 消息 | 拒绝处理并 ACK |
| MQTT-002 | 消息缺少必要字段 | 校验失败并 ACK |
| MQTT-003 | Topic 与设备编号不一致 | 拒绝处理并 ACK |
| MQTT-004 | 未注册设备消息 | 拒绝入库并 ACK |
| MQTT-005 | 合法消息 | 调用保存服务并 ACK |
| MQTT-006 | 重复消息 | 不重复入库并 ACK |
| MQTT-007 | 数据库处理异常 | 不 ACK，允许重新投递 |
| MQTT-008 | QoS 0 消息 | 不执行手动 ACK |
| MQTT-009 | 非法 UTF-8 消息 | 拒绝处理并 ACK |
| MQTT-010 | 错误的 MQTT Topic 格式 | 拒绝处理并 ACK |
| MQTT-011 | ACK 调用失败 | 记录 ERROR 日志 |
| MQTT-012 | Broker 连接成功 | 订阅遥测 Topic |
| MQTT-013 | Broker 连接失败 | 不执行订阅 |
| MQTT-014 | Worker 正常启动 | 初始化数据库、配置 Client、连接和启动消息循环，最终断开连接 |
| MQTT-015 | Worker 收到 KeyboardInterrupt | 记录停止日志并断开连接 |
| MQTT-016 | Broker 连接异常 | 传播异常并断开连接 |

本模块共 16 个 pytest 测试实例。

注意：本模块属于 Mock 单元测试，不代表已经完成真实 MQTT Broker 的自动化集成测试。

### 4.6 真实 MQTT 集成测试

本模块使用真实 Mosquitto Broker、MQTT Publisher、MQTT Worker、SQLite 和 FastAPI，验证各模块组合后的实际行为。

与 Mock 单元测试不同，本模块通过真实网络连接发布 MQTT 消息，并通过 API 验证最终数据。

测试环境：

| 项目 | 配置 |
|---|---|
| MQTT Broker | Mosquitto |
| MQTT 地址 | localhost:11883 |
| API 地址 | http://localhost:18000 |
| 消息处理 | Docker MQTT Worker |
| 数据库 | 独立 SQLite 数据卷 |
| MQTT QoS | 1 |

#### 集成测试用例

| 编号 | 测试场景 | 测试步骤 | 预期结果 |
|---|---|---|---|
| INT-001 | 合法消息入库 | 注册设备，发布合法温湿度消息，通过 API 查询 | 数据成功入库，字段正确 |
| INT-002 | 非法消息拒绝 | 发布包含非法 UUID 的消息，查询设备历史数据 | Worker 拒绝消息，返回空记录 |
| INT-003 | 重复消息去重 | 使用相同 message_id 发布两次，查询历史数据 | 数据库仅存在一条记录 |

#### 当前执行结果

| 测试编号 | 结果 |
|---|---|
| INT-001 | PASSED |
| INT-002 | PASSED |
| INT-003 | PASSED |
| 合计 | 3 PASSED |

测试文件：

`integration_tests/test_mqtt_integration.py`

集成环境配置：

`docker-compose.integration.yml`

执行命令：

```bash
docker compose -p iot-device-platform-integration \
  -f docker-compose.integration.yml up -d --build

python -m pytest integration_tests/test_mqtt_integration.py -v
```

停止环境：

```bash
docker compose -p iot-device-platform-integration \
  -f docker-compose.integration.yml down
```

注意：当前集成测试使用真实 MQTT Broker 和数据库，但尚未覆盖 Broker 故障恢复、未确认消息重新投递等完整可靠性场景。MQTT Publisher 的 QoS 1 发布确认也不等同于验证 Worker 的消费 ACK 已被 Broker 正确处理。

### 4.7 常规pytest测试实例分布

| 测试文件 | pytest 测试实例 |
|---|---:|
| test_devices.py | 19 |
| test_health.py | 2 |
| test_mqtt_worker.py | 16 |
| test_telemetry.py | 29 |
| test_telemetry_api.py | 10 |
| **合计** | **76** |

## 5. 待补充测试用例

以下场景目前还没有对应的自动化测试，属于后续测试计划，不代表已实现或已通过。

### 5.1 设备管理模块

- 合法 device_code 长度边界测试。
- 修改设备后对 device_type 进行独立持久化验证。
- offset 和 limit 默认值行为测试。
- 删除关联遥测记录的设备时的外键约束行为。

### 5.2 遥测业务模块

- temperature 和 humidity 的 NaN、Infinity 等非有限数值测试。
- device_code 长度、空白字符和特殊字符测试。
- 不同类型的 sequence 非法输入测试。
- 重复消息并发投递的真实数据库集成测试。

### 5.3 遥测历史查询 API

- 多条记录采集时间完全相同时的稳定排序测试。
- 默认分页参数测试。
- 响应字段完整性和数据类型测试。

### 5.4 MQTT Worker 和消息链路

- MQTT Worker 断开后自动重新连接测试。
- Broker 重新投递未确认消息的集成验证。
- 不同异常 Topic 格式的组合测试。
- ACK 失败后的消息恢复行为验证。
- QoS 1 消息的真实 ACK 和重投递验证。

### 5.5 设备状态监控

- last_seen 为空的在线设备处理。
- last_seen 恰好等于离线阈值的边界行为。
- 已离线设备不应被重复统计为状态更新。

## 6. 当前测试结果

最近一次本地自动化测试结果：

| 项目 | 结果 |
|---|---:|
| 常规 pytest 测试实例 | 76 |
| 常规测试通过 | 76 |
| 常规测试失败 | 0 |
| 真实 MQTT 集成测试 | 3 |
| 集成测试通过 | 3 |
| 集成测试失败 | 0 |
| 本地代码覆盖率 | 98% |

常规自动化测试与真实 MQTT 集成测试分开执行。
76 个常规 pytest 测试实例和 3 个真实 MQTT 集成测试场景均已通过。

覆盖率统计范围：

- app/
- scripts/mqtt_worker.py

执行命令：

```bash
python -m pytest -v \
  --cov=app \
  --cov=scripts.mqtt_worker \
  --cov-report=term-missing
```

测试环境：

- Python 3.10.12
- pytest 9.2.0
- SQLite 测试数据库
- FastAPI TestClient
- Mock MQTT Client

测试结果来自当前本地开发环境。后续代码变化可能导致测试数量和覆盖率发生变化。

GitHub Actions 已有此前成功运行记录；本次新增的测试和覆盖率配置仍需推送后重新验证。

性能测试结果单独存储于：

`reports/performance/`

性能测试属于独立测试活动，不计入上述 76 个 pytest 测试实例。

## 8. 测试记录维护

每次新增测试场景时，建议记录：

- 测试用例编号。
- 测试版本或 Git Commit。
- 测试环境。
- 输入数据。
- 预期结果。
- 实际结果。
- 测试状态。
- 缺陷编号（如存在）。

确保测试文档与实际代码保持一致。


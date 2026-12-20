# IoT Device Platform - Performance Test Report

## 1. Test Scope

Performance testing is performed using Locust.

Test dataset:
- 1,000 performance test devices.

Tested APIs:
- GET /devices: paginated device list query.
- GET /devices/{id}: device detail query.

Locust configuration:
- Virtual users: 20 and 50.
- Wait time: 1–2 seconds.
- Task weight: device list 3, device detail 1.
- Device list page size: 100.

## 2. Test Results

Response time unit: milliseconds.

| Scenario | Users | Requests | Failures | Requests/s | Average | Median | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 20 | 877 | 0 | 12.69 | 9.35 | 9 | 14 | 19 | 173 |
| Baseline | 50 | 2171 | 0 | 31.42 | 9.17 | 5 | 14 | 130 | 312 |
| Monitor | 50 | 2160 | 0 | 31.18 | 20.44 | 16 | 50 | 80 | 112 |
| Restart | 50 | 2142 | 0 | 30.97 | 18.01 | 13 | 39 | 140 | 400 |
| Resource | 50 | 2160 | 0 | 31.20 | 25.14 | 15 | 51 | 370 | 560 |
| Profile | 50 | 2109 | 0 | 30.45 | 34.97 | 17 | 71 | 590 | 800 |

## 3. Observations

- All recorded scenarios reported zero request failures.
- Increasing virtual users from 20 to 50 increased throughput from
  approximately 12.69 to 31.42 requests per second.
- Baseline average response time remained around 10 ms.
- Some scenarios showed higher tail latency, especially the profile
  and resource runs.
- P95 and P99 should be considered alongside average response time.

## 4. Limitations

- These tests cover HTTP read APIs only.
- MQTT message ingestion and telemetry history queries are not
  included in this Locust test.
- 1,000 devices refers to database test records, not 1,000
  simultaneously publishing MQTT clients.
- Hardware specifications, test duration, spawn rate and detailed
  scenario conditions should be recorded for reproducible comparisons.

## 5. Raw Results

The corresponding stats and stats_history CSV files are stored
in this directory.
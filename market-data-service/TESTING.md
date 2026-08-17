# Market Data Service - Test Documentation

This document outlines the test cases for verifying the stability and fault tolerance of the Market Data Service.

## 1. Integrated Test Suite
Run the comprehensive test suite to check health, price fetching, and live updates.

**Command:**
```bash
# Ensure service is running first
.\venv\Scripts\python.exe tests\integrated_test_suite.py
```

### Test Scenarios Covered:
*   **Health Check:** Verifies if the service is up and reports Redis connectivity.
*   **Cache Fallback (Fault Tolerance):**
    *   If Redis is **Connected**: Source should report `redis`.
    *   If Redis is **Disconnected**: Source should report `l1_cache` (In-memory).
*   **Symbol Validation:** Checks for 200 OK on valid indices and 404 on invalid symbols.
*   **Staleness Logic:** Monitors data age. If the background fetcher stops, you will see `stale: True` after 30 seconds.
*   **Circuit Breaker:** If data age exceeds 300s, the API should return `503 Service Unavailable`.

## 2. Manual Fault Tolerance Scenarios

### Scenario A: Redis Outage
1.  Stop the Redis service/container.
2.  Run `tests\integrated_test_suite.py`.
3.  **Expected:** Health status is `degraded`, but prices are still fetched successfully from `l1_cache`.

### Scenario B: NSE API Failure
1.  Disconnect internet or simulate a failure in `fetcher.py`.
2.  Wait 40 seconds.
3.  **Expected:** Prices are still returned, but `stale` field becomes `true`.

### Scenario C: Total Data Loss
1.  Stop the service and restart it while Redis is offline and NSE is unreachable.
2.  **Expected:** Service returns `404 Not Found` for symbols until the first successful fetch occurs.

## 3. Utility Scripts
*   `test_nse_proper.py`: Verifies direct connectivity to NSE without the microservice.
*   `test_fault_tolerance.py`: Lightweight script for rapid connectivity checks.

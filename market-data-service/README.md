# Market Data Service

This service provides real-time (2-second refresh) market data for major indices and stocks using the **NSEPython** library and **Redis** caching.

## Architecture

1.  **FastAPI Application**: Exposes a simple REST API to fetch current prices.
2.  **Background Fetcher**: A dedicated task that polls the NSE every 10 seconds.
3.  **Redis Cache**: Stores the latest prices with a TTL (Time-To-Live). This ensures that even if millions of users ask for a price, our system only makes one request to the NSE, preventing IP blocks.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/market/price/{symbol}` | Get the latest price for a symbol (e.g., `NIFTY_50`). |
| `GET` | `/health` | Check if the service is running. |

## How to Run

### Step 1: Start Redis
Ensure Redis is running (part of the root `docker-compose.yaml`).

### Step 2: Setup Python
```powershell
cd market-data-service
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3: Run Service
**Option A: Simple (Recommended)**
```powershell
python main.py
```

**Option B: Direct Uvicorn (Manual)**
```powershell
uvicorn main:app --reload --port 8002

## Features & Fault Tolerance

1.  **Dual-Layer Caching**:
    *   **L2 (Redis)**: Primary cache for high-speed access.
    *   **L1 (In-Memory)**: Fallback dictionary that survives Redis outages.
2.  **Intelligent Polling**: Uses exponential backoff to avoid rate limits or IP bans if the NSE API becomes unstable.
3.  **Data Quality Protection**:
    *   **Staleness Marker**: Responses include a `stale: true` flag if data is > 30s old.
    *   **Circuit Breaker**: Returns `503 Service Unavailable` if data is > 5 minutes old, preventing unsafe trades.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/market/price/{symbol}` | Returns `{price, stale, age_seconds, source}`. |
| `GET` | `/health` | Returns health status and cache sizes. |

## How to Run

1.  **Start Redis**: Ensure the Docker container is running.
2.  **Install Dependencies**: `pip install -r requirements.txt`
3.  **Run Service**: `python main.py` (Runs on port 8002 by default).

## Testing

We provide an integrated test suite to verify both functionality and fault tolerance.

### 1. Run Automated Suite
```powershell
.\venv\Scripts\python.exe tests\integrated_test_suite.py
```

### 2. Manual Verification
*   **Test Redis Fallback**: Stop Redis and run the test suite. The `source` field should change from `redis` to `l1_cache`.
*   **Test Staleness**: Stop the service (which stops the background fetcher), then wait 40 seconds and request a price. The `stale` flag will be `true`.

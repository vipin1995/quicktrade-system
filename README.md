# QuickTrade Stock Simulator Microservices Project

QuickTrade is a microservices-based stock trading simulator designed to teach and demonstrate the fundamentals of **Asynchronous Processing (Message Queues)**, **Multi-Layer Caching**, and **Microservices Architecture** using real-time Indian Stock Market (NSE) indices.

---

## 🏗️ Architecture & Component Diagram

```text
               +-------------------------------------------+
               |            API GATEWAY / CLIENT           |
               +-------------------------------------------+
                 /                     |                 \
     (JWT Authorization)       (Fetch Price)         (Create Order)
               /                       |                   \
              v                        v                    v
    +------------------+     +------------------+     +------------------+
    |   AUTH SERVICE   |     |   MARKET DATA    |     |   ORDER SERVICE  |
    |   (Port 8001)    |     |   (Port 8002)    |     |   (Port 8003)    |
    +------------------+     +------------------+     +------------------+
        |          |             |          |             |          |
    (Postgres)  (Redis)      (In-Memory) (Redis)      (Postgres)  (Redis)
        |          |             |          |             |          |
        v          v             v          v             v          v
    +------------------+     +------------------+     +------------------+
    |  PostgreSQL DB   |     |   L1 L2 Caches   |     |  PostgreSQL DB   |
    |  (Port 5432)     |     |   (Circuit)      |     |  (Port 5432)     |
    +------------------+     +------------------+     +------------------+
                                                                 |
                                                          (Publish Order)
                                                                 |
                                                                 v
                                                      +---------------------+
                                                      |      RABBITMQ       |
                                                      |     (Port 5672)     |
                                                      +---------------------+
                                                                 |
                                                          (Consume Order)
                                                                 |
                                                                 v
                                                      +---------------------+
                                                      |  EXECUTION SERVICE  |
                                                      |  (Bg Consumer Wkr)  |
                                                      +---------------------+
```

---

## 🛠️ Active Services Registry

| Service | Port | Endpoint URL | Swagger Docs | Status |
| :--- | :---: | :--- | :--- | :---: |
| **Auth Service** | `8001` | `http://localhost:8001` | [docs](http://localhost:8001/docs) | 🟢 Active |
| **Market Data** | `8002` | `http://localhost:8002` | [docs](http://localhost:8002/docs) | 🟢 Active |
| **Order Service** | `8003` | `http://localhost:8003` | [docs](http://localhost:8003/docs) | 🟢 Active |
| **Execution Service** | `8004` | `http://localhost:8004` | [docs](http://localhost:8004/docs) | 🟢 Active |
| **Mock Broker Service** | `8005` | `http://localhost:8005` | [docs](http://localhost:8005/docs) | 🟢 Active |



---

## 🔑 Default Infrastructure Credentials

### PostgreSQL Database & Adminer UI
*   **System:** Select `PostgreSQL` from the Adminer dropdown.
*   **Adminer Panel:** [http://localhost:8080](http://localhost:8080)
*   **Server Host:** `db` (within Docker) or `localhost` (direct connections)
*   **Port:** `5432`
*   **Username:** `user`
*   **Password:** `password`
*   **Database:** `quicktrade`

### RabbitMQ Message Broker
*   **Management Dashboard:** [http://localhost:15672](http://localhost:15672)
*   **Port:** `5672` (AMQP communication)
*   **Username:** `user`
*   **Password:** `password`

---

## 🚀 Startup Instructions

You can run the entire QuickTrade ecosystem either via Docker (recommended) or manually service-by-service.

### Method A: Single Command Docker Startup (Recommended)
Ensure your **Docker Desktop** daemon is running. Navigate to the root directory `D:\quicktrade-system` and run:
```powershell
docker-compose up -d --build
```
This single command automatically compiles, builds, and launches the entire ecosystem in one go:
1. **Unified Image Compilation:** Builds all local Docker images (for the 7 Python microservices, the UDP log server, and the Node React frontend) simultaneously.
2. **Container Orchestration:** Orchestrates and launches all 12 containers: Postgres, Redis, RabbitMQ, Adminer, Log Server, API Gateway, Auth, Market Data, Order, Execution, Mock Broker, Portfolio, and Frontend in the background.
3. **Application Access:** Serves the React Dashboard at **`http://localhost:5173`** and the API Gateway at **`http://localhost:8000`**.

To view central logs in real-time, run:
```powershell
docker-compose logs -f
```

To stop all services:
```powershell
docker-compose down
```

---

### Method B: Manual Startup (Developer Mode)
If you wish to run/debug individual microservices locally without containers:

1. **Start Backing Services:**
   ```powershell
   docker-compose up -d db redis rabbitmq adminer
   ```
2. **Start Python Microservices:** (Run in separate terminal windows using each service's virtual environment)
   * **Log Server:** `cd logs && python log_server.py` (Port 9999)
   * **Auth Service:** `cd auth-service && .\venv\Scripts\activate && python main.py` (Port 8001)
   * **Market Data Service:** `cd market-data-service && .\venv\Scripts\activate && python main.py` (Port 8002)
   * **Order Service:** `cd order-service && .\venv\Scripts\activate && python main.py` (Port 8003)
   * **Execution Service:** `cd execution-service && .\venv\Scripts\activate && python main.py` (Port 8004)
   * **Mock Broker Service:** `cd mock-broker-service && .\venv\Scripts\activate && python main.py` (Port 8005)
   * **Portfolio Service:** `cd portfolio-service && .\venv\Scripts\activate && python main.py` (Port 8006)
   * **API Gateway:** `cd api-gateway && .\venv\Scripts\activate && python main.py` (Port 8000)
3. **Start Frontend Client:**
   * **React Dashboard:** `cd frontend && npm run dev` (Port 5173)

---

## 📌 Endpoint Quick Reference

### 🔐 Auth Service (`Port 8001`)
*   `POST /auth/register` - Registers a new user account.
*   `POST /auth/login` - Generates short-lived Access tokens (15 mins) and rotatable Refresh tokens (7 days).
*   `POST /auth/refresh` - Rotates expired access tokens.
*   `POST /auth/logout` - Blacklists current token `jti` in Redis and drops refresh database session.
*   `GET /auth/me` - Profile overview of authenticated user.

### 📈 Market Data Service (`Port 8002`)
*   `GET /market/price/{symbol}` - Returns normalized price ticks (e.g. `NIFTY_50`, `NIFTY_BANK`) from multi-layer caches (L1 memory, L2 Redis). Shows age and staleness circuit-breaker status.

### ⚙️ Order Service (`Port 8003`)
*   `POST /orders/buy` - Place a market buy order. Checks user cash balance. Creates a `PENDING` database record and publishes a RabbitMQ event.
*   `POST /orders/sell` - Place a market sell order. Checks user stock holdings. Creates a `PENDING` database record and publishes a RabbitMQ event.
*   `GET /orders` - Fetch all orders for current user.
*   `GET /orders/{order_id}` - Query details of a specific order.

### ⚙️ Execution Service (`Port 8004`)
*   `GET /health` - Health check.

### 🏦 Mock Broker Service (`Port 8005`)
*   `POST /orders` - Place mock trade order. Simulates market charges, taxes, latency, and returns exchange ID.
*   `GET /health` - Health check.

### 💼 Portfolio Service (`Port 8006`)
*   `GET /portfolio/balance` - Retrieve cash balance.
*   `GET /portfolio/holdings` - Retrieve current index/stock holdings list.
*   `GET /portfolio/history` - Retrieve chronological order execution logs.

---

## 🧪 Testing the Services

To run verification test suites, ensure active services are running and run the following commands:

*   **Auth Service Integration Suite:**
    ```powershell
    cd D:\quicktrade-system\auth-service
    .\venv\Scripts\python.exe -m pytest tests\test_auth.py
    ```
*   **Market Data Fault Tolerance Suite:**
    ```powershell
    cd D:\quicktrade-system\market-data-service
    .\venv\Scripts\activate
    python tests\integrated_test_suite.py
    ```
*   **Full End-to-End Integration Suite:**
    Ensure all services are running, and run from the root directory:
    ```powershell
    cd D:\quicktrade-system
    python tests\e2e_integration_test.py
    ```


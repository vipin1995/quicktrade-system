# QuickTrade System Technical Specification

## 1. Overview
QuickTrade is a microservices-based stock trading simulator designed to teach the fundamentals of **Caching**, **Message Queues**, and **Microservices Architecture** using the Indian Stock Market (NSE) as the data source.

---

## 2. Tech Stack & Dependencies
- **Language:** Python 3.10+
- **Framework:** FastAPI (High performance, async support)
- **Primary Database (SQL):** PostgreSQL 15 (Using **SQLAlchemy 2.0** + **Alembic** for migrations)
- **Caching & Blacklist:** Redis 7 (Using **redis-py** / **aioredis**)
- **Message Queue:** RabbitMQ 3.12 (Using **aio-pika** for async AMQP)
- **Containerization:** Docker & Docker Compose
- **Security & Auth:**
    - **python-jose**: For JWT signing and verification.
    - **bcrypt**: For secure password hashing (Direct implementation, replacing passlib).
    - **pydantic-settings**: For secure environment variable management.

---

## 3. System Architecture & Services

### A. Auth Service (Identity Provider)
- **Role:** Manages user registration, login, and token issuance.
- **Implementation Details:**
    - **Stateless Validation:** Every service decodes the JWT using a shared `JWT_SECRET`.
    - **Distributed Revocation:** On logout, the `jti` is stored in Redis. Middleware in every service must check Redis if the token is "stateless but revoked".
- **Database Tables:** `users`

### B. Market Data Service (Caching Focus)
- **Role:** Provides near real-time stock prices for NSE stocks.
- **Implementation Details:**
    - **Concurrency:** Uses `asyncio.gather` for fetching multiple symbols.
    - **Resiliency:** Implements exponential backoff if NSE website rate-limits requests.
- **Endpoints:** `GET /market/price/{symbol}`

### C. Order Service (MQ Producer)
- **Role:** Entry point for placing buy/sell orders.
- **Responsibilities:**
    - **Security:** Decode JWT locally and verify `jti` is NOT in the Redis Blacklist.
    - Receive order request (Symbol, Quantity, Side).
    - Validate user balance (query Portfolio/DB).
    - Create order as `PENDING`.
    - **Produce** order message to RabbitMQ exchange `order_exchange`.
- **Database Tables:** `orders` (Initial entry)

### D. Execution Service (MQ Consumer)
- **Role:** The "Engine" that processes trades asynchronously.
- **Responsibilities:**
    - **Consume** messages from RabbitMQ `order_queue`.
    - Fetch current market price from Redis/Market Service.
    - Execute trade logic (deduct balance, add to portfolio).
    - Update order status to `COMPLETED` or `FAILED`.
- **Database Tables:** `orders`, `portfolios`, `users`

### E. Portfolio Service (Read Model)
- **Role:** Read-heavy service for user data.
- **Responsibilities:**
    - **Security:** Verify JWT and check Redis Blacklist.
    - Fetch user's current holdings and transaction history.
- **Database Tables:** `portfolios`, `orders`

---

## 4. Authentication Flow & Security Diagram

```text
[Client]                      [Auth Service]                     [Redis]
   |                               |                                |
   |--- 1. Login (User/Pass) ----->|                                |
   |                               |--- 2. Verify Credentials       |
   |                               |--- 3. Generate JWT (15m TTL)   |
   |<-- 4. Return JWT -------------|                                |
   |                               |                                |
   |--- 5. Logout / Threat ------->|                                |
   |                               |--- 6. Add JTI to Blacklist --->| (TTL: 15m)
```

---

## 5. Trading Flow (The Happy Path)

```text
[Client]         [Order Service]        [RabbitMQ]        [Execution Service]        [Postgres]
   |                    |                    |                     |                     |
   |-- 1. POST /buy --->|                    |                     |                     |
   |   (Bearer JWT)     |-- 2. Verify JWT &  |                     |                     |
   |                    |      Redis Check   |                     |                     |
   |                    |-- 3. Check Balance |                     |                     |
   |                    |-- 4. Save PENDING  |                     |-------------------->|
   |                    |-- 5. Publish Msg ->|                     |                     |
   |<-- 6. "Pending" ---|                    |                     |                     |
   |                    |                    |-- 7. Consume Msg -->|                     |
   |                    |                    |                     |-- 8. Get Price      |
   |                    |                    |                     |-- 9. Update Bal/Ptf |
   |                    |                    |                     |-------------------->|
   |                    |                    |                     |-- 10. Mark Complete |
   |                    |                    |                     |-------------------->|
```

---

## 6. Data Models (SQL Schema)

### Users
- `id` (UUID, PK)
- `username` (String, Unique)
- `password_hash` (String)
- `balance` (Decimal) - Available cash.

### Orders
- `id` (UUID, PK)
- `user_id` (FK -> Users)
- `symbol` (String) - e.g., "RELIANCE"
- `side` (Enum: BUY, SELL)
- `quantity` (Integer)
- `price_at_order` (Decimal)
- `status` (Enum: PENDING, COMPLETED, FAILED)
- `created_at` (Timestamp)

### Portfolio
- `id` (UUID, PK)
- `user_id` (FK -> Users)
- `symbol` (String)
- `quantity` (Integer) - Total shares held.

---

## 7. Implementation Roadmap

- **Phase 1: Infrastructure**
  - Setup `docker-compose.yaml` (PostgreSQL, Redis, RabbitMQ).
- **Phase 2: Auth Service & Security Base**
  - Implement User Registration and Login.
  - Implement 15-min JWT issuance.
  - Implement Redis Blacklist logic for logout.
- **Phase 3: Market Data Service**
  - Integrate `nsepython`.
  - Implement Redis Cache-Aside pattern.
- **Phase 4: Order & Execution (Trading Engine)**
  - Setup RabbitMQ Producer in Order Service.
  - Setup RabbitMQ Consumer in Execution Service.
  - Implement core trading transaction logic.
- **Phase 5: Portfolio & Integration**
  - Expose endpoints to view holdings.
  - End-to-end testing of the full flow.
- **Phase 6: API Gateway & Security Hardening**
  - Consolidate JWT validation and request routing at the Gateway level.
  - Add API rate-limiting.
- **Phase 7: Real-Time Frontend Web UI**
  - Build responsive Web UI dashboard using HTML, CSS, JavaScript, and Chart.js/ApexCharts.
  - Display live indices charts, interactive buy/sell controls, portfolio trackers, and auth state management.


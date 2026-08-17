# QuickTrade Execution Service

The **Execution Service** is the trading processing engine. It runs as a private background worker (FastAPI-wrapped daemon) that consumes order events from the RabbitMQ `order_queue` and executes transactions atomically.

---

## ⚙️ How it Works

1.  **Consume:** Listens to `order_queue` (RabbitMQ). When a message arrives (e.g. `trader_abc` wants to `BUY` 5 shares of `NIFTY_50`), it begins processing.
2.  **Fetch Price:** Calls the Market Data Service (`GET /market/price/{symbol}`) to get the latest cached market price.
3.  **Validate & Lock:** Begins a database transaction and requests row-level locks (`SELECT FOR UPDATE` / `.with_for_update()`) on the `User` and `Order` records in PostgreSQL. This prevents parallel execution race conditions.
4.  **Execute Transaction:**
    *   **BUY side:** Deducts `quantity * current_price` from the User's balance. Inserts or updates the quantity in the `portfolios` table.
    *   **SELL side:** Verifies the user owns enough shares. Deducts shares from the `portfolios` table and adds the sale proceeds to the User's balance.
    *   **Final Status:** Updates the `Order` record status to `COMPLETED` and registers the actual execution price.
5.  **Requeue or Acknowledge:**
    *   If processing completes successfully (or fails due to business validations like insufficient balance), the order is committed, and an `ack` is sent to RabbitMQ (deleting the message).
    *   If a database or network connection error occurs, the transaction is rolled back, the locks are released, and the message is **requeued** in RabbitMQ to be retried automatically.

---

## 📂 File Structure

*   `config.py` - Manages environments variables (ports, database URLs, queues, credentials).
*   `database.py` - Sets up async SQLAlchemy connection pool.
*   `models.py` - Mapped objects for `User`, `Order`, and `Portfolio` tables.
*   `redis_client.py` - Redis client configuration (used for health checks).
*   `consumer.py` - Background worker loop using `aio-pika`. Contains trade execution calculations and lock logic.
*   `main.py` - FastAPI application container. Manages the lifecycle startup and shutdown tasks.

---

## 🔑 Environment Configuration (`.env`)

Create a `.env` file in this directory with the following variables:

```env
PORT=8004
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/quicktrade
REDIS_URL=redis://localhost:6379/0
RABBITMQ_URL=amqp://user:password@localhost:5672/
JWT_SECRET=supersecretkey-change-me-in-production
JWT_ALGORITHM=HS256
MARKET_DATA_SERVICE_URL=http://localhost:8002
```

---

## 🚀 Running the Service

To start the Execution Service, ensure your virtual environment is active, and run:

```powershell
.\venv\Scripts\activate
python main.py
```

*   **API URL:** `http://localhost:8004`
*   **Health Check:** `GET http://localhost:8004/health`
*   **Swagger Documentation:** `http://localhost:8004/docs` (served locally for offline environments)

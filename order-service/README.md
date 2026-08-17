# QuickTrade Order Service

The **Order Service** manages order entry and pre-trade validations. It runs on port `8003` and exposes REST endpoints for placing equity and index market trades.

---

## ⚙️ How it Works

1.  **Validate JWT:** Receives the request and validates the user's JSON Web Token (JWT) locally. It also cross-checks the token's unique ID (`jti`) against the Redis blacklist.
2.  **Pre-Trade Validation:**
    *   **BUY side:** Queries the user's cash balance in PostgreSQL. Checks if it is sufficient to buy the requested quantity of the stock at the latest cached price (fetched from Redis/Market Data Service).
    *   **SELL side:** Queries the user's portfolio holdings in PostgreSQL. Checks if the user actually owns at least the requested quantity of the stock.
3.  **Insert Order:** If validation passes, it writes a new record to the `orders` table in PostgreSQL with a status of `PENDING`.
4.  **Publish Event:** Publishes a JSON transaction event to the RabbitMQ exchange `order_exchange` with routing key `order`. This event will be consumed asynchronously by the **Execution Service**.

---

## 📂 File Structure

*   `config.py` - Loads configuration variables.
*   `database.py` - Sets up async database connection pool for SQLAlchemy.
*   `models.py` - SQLAlchemy models mapping `User`, `Order`, and `Portfolio` tables.
*   `redis_client.py` - Connects to Redis.
*   `rabbitmq_client.py` - Publishes order events to RabbitMQ. Sets up durable queues and exchanges on startup.
*   `security.py` - JWT authentication and Redis token revocation verification.
*   `schemas.py` - Pydantic request and response models.
*   `orders.py` - API routes and business logic.
*   `main.py` - Application entry point. Mounts static files and registers lifespan handlers.

---

## 🔑 Environment Configuration (`.env`)

Create a `.env` file in this directory with the following variables:

```env
PORT=8003
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/quicktrade
REDIS_URL=redis://localhost:6379/0
RABBITMQ_URL=amqp://user:password@localhost:5672/
JWT_SECRET=supersecretkey-change-me-in-production
JWT_ALGORITHM=HS256
MARKET_DATA_SERVICE_URL=http://localhost:8002
```

---

## 🚀 Running the Service

To start the Order Service, ensure its virtual environment is active, and run:

```powershell
.\venv\Scripts\activate
python main.py
```

*   **API URL:** `http://localhost:8003`
*   **Swagger Documentation:** `http://localhost:8003/docs` (served locally for offline environments)

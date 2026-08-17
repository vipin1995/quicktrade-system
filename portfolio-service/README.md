# QuickTrade Portfolio Service

The **Portfolio Service** handles read-heavy operations regarding user cash balance, current stock holdings, and chronological order transaction history. It runs on port `8006` and connects to the shared PostgreSQL database.

---

## ⚙️ How it Works

*   **Authentication:** Requires JWT Bearer validation against active credentials (cross-referenced with the Redis blacklist).
*   **Balance Queries:** `GET /portfolio/balance` returns the user's current cash balance directly from the `users` table.
*   **Holdings Queries:** `GET /portfolio/holdings` returns a list of active index and stock shares held by the user from the `portfolios` table.
*   **Order History:** `GET /portfolio/history` returns the user's historical transactions, statuses, and executed prices sorted chronologically from the `orders` table.
*   **Observability:** Stream logs dynamically to the Unified Log Server on UDP port `9999` with automatic Trace ID propagation.

---

## 📂 File Structure

*   `config.py` - Manages environment variables.
*   `database.py` - Shared database connection pool configuration.
*   `models.py` - Shared User, Order, and Portfolio SQL schemas.
*   `redis_client.py` - Redis client configuration (checks logouts).
*   `security.py` - HTTPBearer JWT verification wrapper.
*   `schemas.py` - Defines Pydantic payloads for request and response validations.
*   `portfolio.py` - API endpoints and database fetch queries.
*   `main.py` - Service lifespan hooks and local Swagger docs setup.

---

## 🔑 Environment Configuration (`.env`)

Create a `.env` file in this directory with the following variables:

```env
PORT=8006
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/quicktrade
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=supersecretkey-change-me-in-production
JWT_ALGORITHM=HS256
```

---

## 🚀 Running the Service

To start the Portfolio Service, ensure its virtual environment is active, and run:

```powershell
.\venv\Scripts\activate
python main.py
```

*   **API URL:** `http://localhost:8006`
*   **Swagger Documentation:** `http://localhost:8006/docs` (served locally for offline environments)

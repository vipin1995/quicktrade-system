# QuickTrade Mock Broker Service

The **Mock Broker Service** is a decoupled REST microservice that simulates external broker behavior. It runs on port `8005` and exposes trade processing and status simulation endpoints.

---

## ⚙️ How it Works

*   **Network Latency Simulation:** Automatically delays the order response by a random interval between `200ms` and `500ms` (using `asyncio.sleep`) to mimic external API delays.
*   **Indian Stock Market Charge Calculation:** For every trade request, it calculates realistic transaction charges and taxes:
    *   **Brokerage:** `0.03%` of the transaction value, capped at `20.00` INR per trade.
    *   **STT (Securities Transaction Tax):** `0.1%` of trade value.
    *   **Exchange Transaction Charges:** `0.00345%`.
    *   **GST:** `18%` applied on the sum of Brokerage and Exchange Charges.
    *   **SEBI Turnover Fees:** `0.0001%`.
    *   **Stamp Duty:** `0.015%` (on `BUY` side only).
*   **Net Cost Calculation:** Returns the net movement amount (trade value + total charges for `BUY`, trade value - total charges for `SELL`).
*   **Unique Exchange ID:** Generates a mock exchange transaction ID (e.g. `EXG-17834927238`).

---

## 📂 File Structure

*   `config.py` - Loads port configurations.
*   `main.py` - FastAPI application serving `/orders` and `/health` endpoints, with local Swagger UI configuration.

---

## 🚀 Running the Service

To start the Mock Broker Service, ensure its virtual environment is active, and run:

```powershell
.\venv\Scripts\activate
python main.py
```

*   **API URL:** `http://localhost:8005`
*   **Health Check:** `GET http://localhost:8005/health`
*   **Swagger Documentation:** `http://localhost:8005/docs` (served locally for offline environments)

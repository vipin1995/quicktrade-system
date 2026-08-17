# QuickTrade API Gateway

The **API Gateway** acts as the single entry point for all client requests (such as the frontend dashboard UI) on port `8000`. It serves as the secure gatekeeper for downstream microservices.

---

## ⚙️ Core Responsibilities

1.  **Reverse Proxy Routing:** Maps incoming URLs to their respective microservices:
    *   `/auth/*` ➡️ Auth Service (`8001`)
    *   `/market/*` ➡️ Market Data Service (`8002`)
    *   `/orders/*` ➡️ Order Service (`8003`)
    *   `/portfolio/*` ➡️ Portfolio Service (`8006`)
2.  **Consolidated Authentication:** Validates Bearer JWT tokens, decrypts claims payload, and checks the Redis blacklist *once* at the gateway level. Public routes (e.g. login, register, market data price endpoints) are bypassed.
3.  **Header Propagation:** Injects pre-verified user details (`X-User-Id`, `X-User-Name`) and a secure correlation trace ID (`X-Correlation-ID`) downstream.
4.  **Security Hardening (Gateway Secret Check):** Adds a shared security key (`X-Gateway-Secret`) to headers. Downstream services reject any request not containing this key, ensuring clients cannot bypass the gateway.
5.  **Rate Limiting:** Protects endpoints from abuse by limiting IPs to a maximum of **60 requests per minute** using Redis sliding windows.

---

## 🚀 Running the API Gateway

First, initialize its virtual environment and install dependencies:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Then, run the service:

```powershell
python main.py
```

*   **API URL:** `http://localhost:8000`
*   **Central Swagger Docs:** `http://localhost:8000/docs`

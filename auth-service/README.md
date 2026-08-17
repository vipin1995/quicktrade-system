# Auth Service - Technical Deep Dive

Welcome! This guide explains how the **QuickTrade Auth Service** works. It is built using **FastAPI**, **SQLAlchemy (Async)**, and **PostgreSQL**.

---

## 1. Directory Structure

```text
auth-service/
├── .env                # Secret keys and database URLs
├── config.py           # Loads .env and makes them available in Python
├── database.py         # Sets up the connection to PostgreSQL
├── models.py           # Defines the "shape" of our database tables
├── schemas.py          # Defines the "shape" of API requests/responses (Pydantic)
├── security.py         # The "Brain": Hashing passwords and creating JWTs
├── auth.py             # The "Endpoints": The actual API routes (URLs)
└── main.py             # The "Heart": Entry point that starts the server
```

---

## 2. The Core Workflow (How a request travels)

When you send a request (e.g., `POST /auth/register`), it follows this path:

1.  **`main.py`**: Receives the request and routes it to `auth.py`.
2.  **`schemas.py`**: Validates the incoming data (ensures username is a string, etc.).
3.  **`auth.py`**: The logic layer. It talks to:
    *   **`security.py`**: To hash the password.
    *   **`database.py`**: To get a database session.
    *   **`models.py`**: To create a new `User` object.
4.  **Database**: The user is saved to the `users` table.
5.  **Response**: The system sends back a `UserResponse` (defined in `schemas.py`).

---

## 3. Key Concepts & Functions

### A. Security (`security.py`)
*   **`get_password_hash(password)`**: Never store plain text! This uses the `bcrypt` algorithm to turn "pass123" into a long random string.
*   **`create_access_token(data)`**: Creates a **JWT**. This token is like a digital ID card. It contains your username and an expiration date, signed with a secret key.
*   **`get_current_user`**: A **Dependency**. Any endpoint that needs a logged-in user uses this. It reads the token, checks the Redis blacklist, and finds the user in the DB.

### B. Database (`database.py` & `models.py`)
*   **Async Connection**: We use `asyncio`. This means the server doesn't "freeze" while waiting for the database to reply; it can handle other users in the meantime.
*   **Models**: These are Python classes that map to SQL tables.
    *   `User`: Stores username, hashed password, and balance.
    *   `RefreshToken`: Stores long-lived tokens that let you stay logged in.

### C. Token Refresh Flow
1.  **Login**: User gets an **Access Token** (15m) and a **Refresh Token** (7d).
2.  **Refresh**: When the Access Token dies, the app sends the Refresh Token to `/auth/refresh`.
3.  **Validation**: The server checks the DB to see if the Refresh Token is valid. If yes, it gives a brand new set of tokens.

---

## 4. Why did we use these specific tools?

*   **FastAPI**: Very fast and automatically creates the Documentation (`/docs`).
*   **Pydantic**: Ensures that if we expect a number, we don't get a string (prevents crashes).
*   **Redis**: We use this for the "Blacklist". Checking a database for a logged-out token is slow; checking Redis is lightning fast.
*   **Bcrypt**: Unlike older methods, Bcrypt is designed to be slow enough that hackers can't easily guess passwords via "Brute Force".

---

## 5. How to Run (Local Development)

### Step 1: Start Infrastructure
Ensure PostgreSQL and Redis are running via Docker:
```powershell
# From the project root (D:\quicktrade-system)
docker-compose up -d
```

### Step 2: Set up Python Environment
```powershell
cd auth-service
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3: Launch Service
You can launch the service in two ways:

**Option A: Simple (Recommended)**
```powershell
python main.py
```

**Option B: Direct Uvicorn (Manual)**
```powershell
uvicorn main:app --reload --port 8001
```
*(Note: If you use Option B, ensure you are in the `auth-service` directory and your virtual environment is active.)*

The API will be available at `http://localhost:8001`. Visit `/docs` for the interactive UI.

---

## 6. Testing

The service includes a formal test suite using `pytest` and `requests`.

### Prerequisites
Ensure the service is running (`python main.py`) and the infrastructure is up.

### Run All Tests
```powershell
# From the auth-service directory
.\venv\Scripts\pytest.exe tests/test_auth.py
```

The test suite verifies:
- **Registration**: Ensures users can sign up and receive tokens.
- **Login**: Verifies OAuth2 password flow.
- **Profile**: Checks the `/me` endpoint with JWT authentication.
- **Refresh**: Tests token rotation and persistence.
- **Logout**: Confirms token blacklisting in Redis and DB cleanup.

---

## 7. Hosting & Deployment

In a real-world scenario, you don't run `python main.py` on a server. Here is how you host it:

### A. The Modern Way: Docker
You create a `Dockerfile` for this service. This "packages" the code, the libraries, and the OS into a single image that runs anywhere.
*   **Best for:** AWS ECS, Google Cloud Run, DigitalOcean.

### B. The Easy Way: PaaS (Render / Railway)
Platforms like **Render** or **Railway** can connect to your GitHub repo and host your FastAPI app automatically.
*   **Steps:** Link repo -> Set environment variables -> Deploy.

### C. The Pro Way: Kubernetes
For systems with many microservices (like our 5 services), we use Kubernetes to manage them all, handle auto-scaling (adding more servers when busy), and self-healing (restarting if it crashes).

---

## 7. How to Read the Code
*   If you want to see **how data is saved**, look at `models.py`.
*   If you want to see **how a URL is defined**, look at `auth.py`.
*   If you want to see **how tokens are made**, look at `security.py`.

---

**Next Step in the Project:** We will use these same concepts to build the **Market Data Service**, but instead of managing users, it will manage stock prices!

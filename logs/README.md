# QuickTrade Unified Log Server

The **Unified Log Server** collects, aggregates, and writes log events from all QuickTrade microservices into a single, chronological log file. 

---

## ⚙️ How it Works

1.  **Listen:** The server opens a local **UDP Socket** listening on port **`9999`**.
2.  **Unpack:** It receives binary datagram packages from the microservices (sent via Python's standard `DatagramHandler`). It strips the 4-byte length prefix and unpickles the log record objects.
3.  **Unified Format:** Reconstructs the log entries and writes them sequentially using a unified logging format:
    `[<Timestamp>] [<LogLevel>] [<ServiceName>] [<TraceID>] <LogMessage>`
4.  **Log File:** All incoming logs are written to the unified logs file **`combined.log`** inside this directory, making it easy to search by `Trace-ID` (Correlation ID) across the entire request/order lifecycle.

---

## 🚀 Running the Log Server

Since this utility is built entirely on the **Python Standard Library**, it does **NOT** require a virtual environment or any third-party packages to run.

To start the server, open a new command prompt or terminal window, navigate here, and run:

```powershell
python log_server.py
```

*   **UDP Port:** `127.0.0.1:9999`
*   **Central Log File:** `D:\quicktrade-system\logs\combined.log`

import logging
import logging.handlers
import contextvars

# Global ContextVar for Trace ID
trace_id_var = contextvars.ContextVar("trace_id", default="-")

class TraceIdFilter(logging.Filter):
    def filter(self, record):
        # Dynamically inject the context trace_id into the LogRecord
        record.trace_id = trace_id_var.get()
        return True

class TraceIdFormatter(logging.Formatter):
    def format(self, record):
        # Safeguard: dynamically populate trace_id if missing to prevent formatting KeyError
        if not hasattr(record, "trace_id"):
            record.trace_id = trace_id_var.get()
        return super().format(record)

def setup_logger(service_name: str):
    logger = logging.getLogger()
    if logger.handlers:
        logger.handlers.clear()
        
    logger.setLevel(logging.INFO)
    
    # Log format including the service identifier for the console
    log_format = f"[{service_name}] [%(asctime)s] [%(levelname)s] [%(name)s] [%(trace_id)s] %(message)s"
    formatter = TraceIdFormatter(log_format)
    
    trace_filter = TraceIdFilter()
    
    # 1. Console Handler (for local terminal output)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(trace_filter)
    logger.addHandler(console_handler)
    
    # 2. UDP Datagram Handler (sends logs over network to UDP port 9999)
    import os
    try:
        log_server_host = os.getenv("LOG_SERVER_HOST", "127.0.0.1")
        udp_handler = logging.handlers.DatagramHandler(log_server_host, 9999)
        udp_handler.addFilter(trace_filter)
        logger.addHandler(udp_handler)
    except Exception as e:
        print(f"Failed to setup UDP Logging Handler: {e}")
    
    # Clear uvicorn logging handlers and propagate to root settings
    for uvicorn_logger_name in ["uvicorn", "uvicorn.error", "uvicorn.access"]:
        ul = logging.getLogger(uvicorn_logger_name)
        ul.handlers.clear()
        ul.propagate = True

    return logger

import socketserver
import pickle
import logging
import os

class UDPLogHandler(socketserver.BaseRequestHandler):
    def handle(self):
        data = self.request[0]
        try:
            # Skip the 4-byte length prefix prepended by Python's DatagramHandler
            obj = pickle.loads(data[4:])
            record = logging.makeLogRecord(obj)
            
            # Ensure trace_id attribute exists
            if not hasattr(record, "trace_id"):
                record.trace_id = "-"
                
            # Log the record using the local root logger
            logger = logging.getLogger(record.name)
            logger.handle(record)
        except Exception as e:
            # Print to stdout directly if unpickling fails
            print(f"Error handling log packet: {e}")

def main():
    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file_path = os.path.join(log_dir, "combined.log")
    
    # Configure the central logger to write to combined.log and console
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    if logger.handlers:
        logger.handlers.clear()
        
    log_format = "[%(asctime)s] [%(levelname)s] [%(name)s] [%(trace_id)s] %(message)s"
    
    # We define a custom formatter for the log server
    class LogServerFormatter(logging.Formatter):
        def format(self, record):
            if not hasattr(record, "trace_id"):
                record.trace_id = "-"
            return super().format(record)
            
    formatter = LogServerFormatter(log_format)
    
    # Console Handler (Stdout)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File Handler (Writes all services logs to combined.log)
    file_handler = logging.FileHandler(log_file_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Start UDP Log Server on localhost port 9999
    host = os.getenv("LOG_SERVER_BIND_HOST", "0.0.0.0")
    port = int(os.getenv("LOG_SERVER_PORT", 9999))
    print(f"Starting Unified Log Server on {host}:{port}...")
    print(f"Writing all incoming logs to: {log_file_path}")
    
    server = socketserver.UDPServer((host, port), UDPLogHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Unified Log Server...")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()

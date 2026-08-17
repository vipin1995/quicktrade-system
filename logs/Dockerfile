FROM python:3.10-slim

WORKDIR /app

COPY log_server.py .

EXPOSE 9999/udp

CMD ["python", "log_server.py"]

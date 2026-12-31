FROM python:3.12-slim

WORKDIR /app

COPY common/grpc/requirements.txt ./common/grpc/requirements.txt
COPY services/messaging-service/requirements.txt ./services/messaging-service/requirements.txt

RUN pip install --no-cache-dir -r services/messaging-service/requirements.txt

COPY common ./common
COPY proto ./proto
COPY services/messaging-service ./services/messaging-service

ENV PYTHONPATH=/app

WORKDIR /app/services/messaging-service

EXPOSE 8006
EXPOSE 50054

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8006"]

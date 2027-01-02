FROM python:3.11-slim

WORKDIR /app

# Build context is the repository root so the shared gRPC helpers and protobuf
# modules can be copied into the image for the mTLS gRPC server.
COPY user-service/requirements.txt /app/requirements.txt
COPY common/grpc/requirements.txt /app/common/grpc/requirements.txt

RUN pip install --no-cache-dir -r /app/requirements.txt

COPY user-service/app/ /app/app/
COPY common/ /app/common/
COPY proto/ /app/proto/

ENV PYTHONPATH=/app

EXPOSE 8000 50051

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

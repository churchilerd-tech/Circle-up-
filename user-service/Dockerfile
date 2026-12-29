FROM python:3.11-slim

WORKDIR /app

COPY user-service/requirements.txt user-service/requirements.txt
COPY common/grpc/requirements.txt common/grpc/requirements.txt

RUN pip install --no-cache-dir -r user-service/requirements.txt

COPY user-service/app/ user-service/app/
COPY common/ common/
COPY proto/ proto/
RUN mkdir -p /app/user-service/keys \
    && touch /app/user-service/keys/private.pem \
              /app/user-service/keys/public.pem


ENV PYTHONPATH=/app

WORKDIR /app/user-service

EXPOSE 8000 50051

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
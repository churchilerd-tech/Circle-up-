FROM python:3.11-slim

WORKDIR /app

COPY services/collaboration-service/requirements.txt services/collaboration-service/requirements.txt
COPY common/grpc/requirements.txt common/grpc/requirements.txt

RUN pip install --no-cache-dir -r services/collaboration-service/requirements.txt

COPY services/collaboration-service/app/ services/collaboration-service/app/
COPY common/ common/
COPY proto/ proto/

ENV PYTHONPATH=/app

WORKDIR /app/services/collaboration-service

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
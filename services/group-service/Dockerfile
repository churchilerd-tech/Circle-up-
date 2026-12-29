
FROM python:3.12-slim

WORKDIR /app

COPY services/group-service/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY common ./common
COPY proto ./proto
COPY services/group-service ./services/group-service

ENV PYTHONPATH=/app

WORKDIR /app/services/group-service

EXPOSE 8005
EXPOSE 50052

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]

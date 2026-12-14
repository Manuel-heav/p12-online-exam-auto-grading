FROM python:3.11-slim
WORKDIR /app
COPY requirements-runtime.txt .
RUN pip install --no-cache-dir -r requirements-runtime.txt
COPY shared ./shared
COPY services ./services
ARG SERVICE
ENV SERVICE_NAME=${SERVICE} PYTHONPATH=/app DATA_DIR=/data
CMD ["sh", "-c", "uvicorn services.${SERVICE_NAME}:app --host 0.0.0.0 --port 8000"]

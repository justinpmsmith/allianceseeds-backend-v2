FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so this layer is cached across code changes
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Application code, alembic migrations included
COPY . .

EXPOSE 8000

# Migrations run on every start (no-op when the schema is current),
# then the API server takes over as PID 1.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port ${SERVER_PORT:-8000}"]

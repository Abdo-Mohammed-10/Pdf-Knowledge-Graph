# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Expose ports
EXPOSE 8000 8501

# Default command (override in compose)
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
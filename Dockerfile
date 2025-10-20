FROM python:3.11-slim

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Use faster, deterministic installs
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copy dependency files
COPY requirements.txt .

# Install dependencies
RUN pip install -r requirements.txt

# Copy application source
COPY . .

# Cloud Run will send traffic to PORT
ENV PORT=8080

# The FastAPI app is in main:app
EXPOSE 8080

# Add startup check and run with proper configuration
CMD ["sh", "-c", "python startup_check.py && python -m uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1 --timeout-keep-alive 30"]


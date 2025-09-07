# Use Python 3.12 slim image for better performance
FROM python:3.12-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user for security
RUN groupadd -r astrouser && useradd -r -g astrouser astrouser

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories and set permissions
RUN mkdir -p /app/logs /app/charts_data && \
    chown -R astrouser:astrouser /app

# Switch to non-root user
USER astrouser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Expose port
EXPOSE 8000

# Use gunicorn for production with HIGH CONCURRENCY configuration
CMD ["gunicorn", "main:app", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "8", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--worker-connections", "2000", \
     "--max-requests", "5000", \
     "--max-requests-jitter", "500", \
     "--timeout", "120", \
     "--keep-alive", "2", \
     "--preload-app", \
     "--log-level", "info", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]

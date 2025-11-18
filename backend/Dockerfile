# ============================================
# Backend Dockerfile for Spinach Knowledge Bot
# Multi-stage build: development and production
# ============================================

# Base stage with common dependencies
FROM python:3.11-slim AS base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
# Note: Path is relative to docker context (project root)
COPY backend/requirements.txt ./requirements.txt

# ============================================
# Development stage (hot-reload enabled)
# ============================================
FROM base AS development

# Install all dependencies including dev tools
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Install additional dev dependencies
RUN pip install --no-cache-dir watchfiles

# Copy application code (will be overridden by volume mount in docker-compose)
# Note: Paths are relative to docker context (project root)
COPY backend/app ./app
COPY team_quick_actions.json /team_quick_actions.json

# Expose port
EXPOSE 8000

# Run with hot-reload
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ============================================
# Production stage (optimized, smaller size)
# ============================================
FROM base AS production

# Install only production dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/app ./app

# Copy team_quick_actions.json from project root
COPY team_quick_actions.json /team_quick_actions.json

# Create non-root user for security
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/api/v1/health')" || exit 1

# Run the application (no reload in production)
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

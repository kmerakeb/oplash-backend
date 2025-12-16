# ============================================================
# Multi-stage Dockerfile for Production - Enterprise LMS
# ============================================================
# Build optimized Python dependencies in builder stage
# Copy only necessary files to runtime stage
# Run as non-root user for security
# ============================================================

# ==================== Builder Stage ====================
FROM python:3.11-slim as builder

LABEL maintainer="your-team@yourdomain.com"
LABEL description="Language Learning Platform - Production Build"

# Build arguments
ARG BUILD_DATE
ARG VCS_REF
ARG VERSION

# Labels (metadata)
LABEL org.opencontainers.image.created=$BUILD_DATE
LABEL org.opencontainers.image.revision=$VCS_REF
LABEL org.opencontainers.image.version=$VERSION

# Set environment variables for build
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies required for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    make \
    libpq-dev \
    libssl-dev \
    libffi-dev \
    libjpeg-dev \
    libpng-dev \
    zlib1g-dev \
    gettext \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip
RUN pip install --upgrade pip setuptools wheel

# Copy and install Python dependencies
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# ==================== Runtime Stage ====================
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=quiz_app.settings

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    libpq5 \
    gettext \
    curl \
    wget \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Create app user (non-root for security)
RUN groupadd -r appuser && \
    useradd -r -g appuser -u 1000 -m -s /bin/bash appuser

# Create necessary directories
RUN mkdir -p /app /app/staticfiles /app/media /app/logs && \
    chown -R appuser:appuser /app

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=appuser:appuser . .

# Make scripts executable
RUN chmod +x entrypoint.sh wait_for_db.sh entrypoint_celery.sh

# Create log directory with proper permissions
RUN mkdir -p /app/logs && \
    touch /app/logs/django.log && \
    chown -R appuser:appuser /app/logs

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# Set entrypoint
ENTRYPOINT ["./entrypoint.sh"]

# Default command (can be overridden)
CMD ["gunicorn", "quiz_app.wsgi:application", "--config", "gunicorn.conf.py"]


# # Dockerfile
# # ===========
# # Multi-stage production Dockerfile for Quiz App
# # Optimized for size, security, and performance
# #
# # Build: docker build -t quiz-app:latest .
# # Run:   docker-compose up -d
# #
# # Author: Quiz App Team
# # Version: 2.0.0

# # ============ Stage 1: Builder ============
# FROM python:3.11-slim as builder

# # Set build arguments
# ARG PYTHON_VERSION=3.11
# ARG DEBIAN_FRONTEND=noninteractive

# # Set environment variables
# ENV PYTHONUNBUFFERED=1 \
#     PYTHONDONTWRITEBYTECODE=1 \
#     PIP_NO_CACHE_DIR=1 \
#     PIP_DISABLE_PIP_VERSION_CHECK=1

# # Install system dependencies
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     build-essential \
#     libpq-dev \
#     libssl-dev \
#     libffi-dev \
#     git \
#     curl \
#     && rm -rf /var/lib/apt/lists/*

# # Create virtual environment
# RUN python -m venv /opt/venv
# ENV PATH="/opt/venv/bin:$PATH"

# # Copy requirements
# WORKDIR /tmp
# COPY requirements.txt requirements_prod.txt ./

# # Install Python dependencies
# RUN pip install --upgrade pip setuptools wheel && \
#     pip install -r requirements_prod.txt && \
#     pip cache purge

# # ============ Stage 2: Runtime ============
# FROM python:3.11-slim

# # Set environment variables
# ENV PYTHONUNBUFFERED=1 \
#     PYTHONDONTWRITEBYTECODE=1 \
#     PATH="/opt/venv/bin:$PATH" \
#     DJANGO_SETTINGS_MODULE=quiz_app.settings

# # Install runtime dependencies
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     libpq5 \
#     curl \
#     netcat-openbsd \
#     postgresql-client \
#     && rm -rf /var/lib/apt/lists/*

# # Create app user (non-root)
# RUN groupadd -r appuser && \
#     useradd -r -g appuser -d /app -s /sbin/nologin appuser

# # Copy virtual environment from builder
# COPY --from=builder /opt/venv /opt/venv

# # Set working directory
# WORKDIR /app

# # Copy application code
# COPY --chown=appuser:appuser . .

# # Create necessary directories
# RUN mkdir -p /app/staticfiles /app/media /app/logs /app/chroma_db && \
#     chown -R appuser:appuser /app

# # Copy and set permissions for entrypoint scripts
# COPY --chown=appuser:appuser entrypoint.sh /app/entrypoint.sh
# COPY --chown=appuser:appuser entrypoint_celery.sh /app/entrypoint_celery.sh
# RUN chmod +x /app/entrypoint.sh /app/entrypoint_celery.sh

# # Collect static files
# RUN python manage.py collectstatic --noinput || true

# # Switch to non-root user
# USER appuser

# # Expose port
# EXPOSE 8000

# # Health check
# HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
#     CMD curl -f http://localhost:8000/health/ || exit 1

# # Set entrypoint
# ENTRYPOINT ["/app/entrypoint.sh"]

# # Default command (can be overridden)
# CMD ["gunicorn", "quiz_app.wsgi:application", "--bind", "0.0.0.0:8000"]

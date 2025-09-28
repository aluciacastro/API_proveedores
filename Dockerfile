# =====================================================
# MULTI-STAGE BUILD PARA OPTIMIZACIÓN
# =====================================================

# Etapa 1: Builder
FROM python:3.11-slim as builder

# Metadata
LABEL maintainer="your-email@company.com"
LABEL description="Multi-Cloud VM Provisioning System - Builder Stage"

# Variables de entorno para build
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV PYTHONDONTWRITEBYTECODE=1

# Instalar dependencias de build
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libc6-dev \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /build

# Copiar archivos de dependencias
COPY requirements.txt .
COPY setup.py .

# Instalar dependencias Python
RUN pip install --user --no-warn-script-location -r requirements.txt

# =====================================================
# Etapa 2: Runtime
FROM python:3.11-slim as runtime

# Metadata
LABEL maintainer="your-email@company.com"
LABEL description="Multi-Cloud VM Provisioning System"
LABEL version="1.0.0"
LABEL org.opencontainers.image.title="MultiCloud VM API"
LABEL org.opencontainers.image.description="Enterprise Multi-Cloud VM Provisioning System"
LABEL org.opencontainers.image.vendor="Your Company"
LABEL org.opencontainers.image.version="1.0.0"

# Variables de entorno para runtime
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PATH=/home/app/.local/bin:$PATH
ENV ENVIRONMENT=production

# Crear usuario no-root para seguridad
RUN groupadd -r app && useradd -r -g app app

# Instalar dependencias del sistema mínimas
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Crear directorios necesarios
RUN mkdir -p /app /var/log/multicloud && \
    chown -R app:app /app /var/log/multicloud

# Cambiar a usuario app
USER app

# Establecer directorio de trabajo
WORKDIR /app

# Copiar dependencias instaladas desde builder
COPY --from=builder --chown=app:app /root/.local /home/app/.local

# Copiar código de la aplicación
COPY --chown=app:app src/ ./src/
COPY --chown=app:app setup.py .

# Instalar la aplicación
RUN pip install --user --no-deps -e .

# Crear directorio para logs
VOLUME ["/var/log/multicloud"]

# Exponer puertos
EXPOSE 5000 9090

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/api/v1/health || exit 1

# Script de entrada
COPY --chown=app:app scripts/docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Punto de entrada
ENTRYPOINT ["docker-entrypoint.sh"]

# Comando por defecto
CMD ["python", "-m", "src.interfaces.web.app"]
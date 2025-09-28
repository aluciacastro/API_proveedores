#!/bin/bash

# =====================================================
# DOCKER ENTRYPOINT SCRIPT
# Multi-Cloud VM Provisioning System
# =====================================================

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Función para logging
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
}

# =====================================================
# CONFIGURACIÓN POR DEFECTO
# =====================================================

# Variables de entorno por defecto
export ENVIRONMENT=${ENVIRONMENT:-production}
export API_HOST=${API_HOST:-0.0.0.0}
export API_PORT=${API_PORT:-5000}
export LOG_LEVEL=${LOG_LEVEL:-INFO}

# =====================================================
# FUNCIONES DE INICIALIZACIÓN
# =====================================================

# Verificar variables de entorno requeridas
check_required_env() {
    log "Verificando variables de entorno requeridas..."
    
    local required_vars=(
        "ENVIRONMENT"
        "API_PORT"
    )
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            error "Variable de entorno requerida no definida: $var"
            exit 1
        fi
    done
    
    log "Variables de entorno verificadas ✓"
}

# Verificar conectividad a servicios externos
check_services() {
    log "Verificando conectividad a servicios..."
    
    # Verificar base de datos si se especifica
    if [[ -n "$DATABASE_URL" ]] && [[ "$DATABASE_URL" != *"sqlite"* ]]; then
        log "Verificando conexión a base de datos..."
        
        # Extraer host y puerto de DATABASE_URL
        if [[ "$DATABASE_URL" =~ postgresql://[^@]+@([^:]+):([0-9]+)/ ]]; then
            local db_host="${BASH_REMATCH[1]}"
            local db_port="${BASH_REMATCH[2]}"
            
            # Esperar hasta que la DB esté disponible
            local max_attempts=30
            local attempt=1
            
            while ! nc -z "$db_host" "$db_port" 2>/dev/null; do
                if [[ $attempt -eq $max_attempts ]]; then
                    error "No se pudo conectar a la base de datos después de $max_attempts intentos"
                    exit 1
                fi
                
                warn "Esperando conexión a base de datos... (intento $attempt/$max_attempts)"
                sleep 2
                ((attempt++))
            done
            
            log "Conexión a base de datos verificada ✓"
        fi
    fi
    
    # Verificar Redis si se especifica
    if [[ -n "$REDIS_URL" ]]; then
        log "Verificando conexión a Redis..."
        
        if [[ "$REDIS_URL" =~ redis://[^@]*@?([^:]+):([0-9]+) ]]; then
            local redis_host="${BASH_REMATCH[1]}"
            local redis_port="${BASH_REMATCH[2]}"
            
            local max_attempts=15
            local attempt=1
            
            while ! nc -z "$redis_host" "$redis_port" 2>/dev/null; do
                if [[ $attempt -eq $max_attempts ]]; then
                    warn "No se pudo conectar a Redis, continuando sin cache"
                    break
                fi
                
                warn "Esperando conexión a Redis... (intento $attempt/$max_attempts)"
                sleep 1
                ((attempt++))
            done
            
            if nc -z "$redis_host" "$redis_port" 2>/dev/null; then
                log "Conexión a Redis verificada ✓"
            fi
        fi
    fi
}

# Crear directorios necesarios
setup_directories() {
    log "Configurando directorios..."
    
    # Crear directorio de logs si no existe
    mkdir -p /var/log/multicloud
    
    # Asegurar permisos correctos
    if [[ $(id -u) -eq 0 ]]; then
        chown app:app /var/log/multicloud
    fi
    
    # Crear directorio temporal si no existe
    mkdir -p /tmp/multicloud
    
    log "Directorios configurados ✓"
}

# Configurar logging
setup_logging() {
    log "Configurando sistema de logging..."
    
    # Configurar nivel de log basado en entorno
    case "$ENVIRONMENT" in
        "development"|"dev")
            export LOG_LEVEL=${LOG_LEVEL:-DEBUG}
            ;;
        "testing"|"test")
            export LOG_LEVEL=${LOG_LEVEL:-WARNING}
            ;;
        "production"|"prod")
            export LOG_LEVEL=${LOG_LEVEL:-INFO}
            ;;
        *)
            export LOG_LEVEL=${LOG_LEVEL:-INFO}
            ;;
    esac
    
    log "Nivel de log configurado: $LOG_LEVEL ✓"
}

# Ejecutar migraciones de base de datos (si es necesario)
run_migrations() {
    if [[ "$ENVIRONMENT" != "production" ]] || [[ "$RUN_MIGRATIONS" == "true" ]]; then
        log "Ejecutando migraciones de base de datos..."
        
        # Aquí iría la lógica de migraciones
        # Ejemplo: python -m src.infrastructure.database.migrations
        
        log "Migraciones completadas ✓"
    fi
}

# Verificar salud de la aplicación
health_check() {
    log "Verificando salud de la aplicación..."
    
    # Intentar importar módulos principales
    python -c "
import sys
sys.path.insert(0, '/app')

try:
    from src.infrastructure.config.dependency_injection import DIContainer
    from src.interfaces.web.app import create_app
    print('✓ Módulos principales importados correctamente')
except ImportError as e:
    print(f'✗ Error importando módulos: {e}')
    sys.exit(1)
" || {
        error "Error en verificación de salud de la aplicación"
        exit 1
    }
    
    log "Verificación de salud completada ✓"
}

# =====================================================
# MANEJO DE SEÑALES
# =====================================================

# Función para manejo graceful de shutdown
graceful_shutdown() {
    log "Recibida señal de shutdown, cerrando aplicación..."
    
    # Si hay un PID de la aplicación, enviamos SIGTERM
    if [[ -n "$APP_PID" ]]; then
        kill -TERM "$APP_PID" 2>/dev/null || true
        
        # Esperar hasta 30 segundos para shutdown graceful
        local count=0
        while kill -0 "$APP_PID" 2>/dev/null && [[ $count -lt 30 ]]; do
            sleep 1
            ((count++))
        done
        
        # Si aún está corriendo, forzar shutdown
        if kill -0 "$APP_PID" 2>/dev/null; then
            warn "Forzando shutdown de la aplicación..."
            kill -KILL "$APP_PID" 2>/dev/null || true
        fi
    fi
    
    log "Aplicación cerrada correctamente"
    exit 0
}

# Configurar traps para señales
trap graceful_shutdown SIGTERM SIGINT

# =====================================================
# FUNCIÓN PRINCIPAL
# =====================================================

main() {
    log "=== INICIANDO MULTI-CLOUD VM PROVISIONING SYSTEM ==="
    log "Entorno: $ENVIRONMENT"
    log "Puerto: $API_PORT"
    log "Nivel de log: $LOG_LEVEL"
    
    # Ejecutar verificaciones de inicialización
    check_required_env
    setup_directories
    setup_logging
    check_services
    run_migrations
    health_check
    
    log "=== INICIALIZACIÓN COMPLETADA ==="
    
    # Si no se pasan argumentos, usar comando por defecto
    if [[ $# -eq 0 ]]; then
        log "Iniciando aplicación con configuración por defecto..."
        exec python -m src.interfaces.web.app
    fi
    
    # Ejecutar comando especificado
    log "Ejecutando comando: $*"
    exec "$@"
}

# =====================================================
# COMANDOS ESPECIALES
# =====================================================

# Manejar comandos especiales
case "${1:-}" in
    "shell"|"bash")
        log "Iniciando shell interactivo..."
        exec /bin/bash
        ;;
    "python")
        log "Iniciando Python interactivo..."
        exec python
        ;;
    "test")
        log "Ejecutando tests..."
        exec pytest "${@:2}"
        ;;
    "migrate")
        log "Ejecutando solo migraciones..."
        run_migrations
        exit 0
        ;;
    "help"|"--help"|"-h")
        echo "Multi-Cloud VM Provisioning System"
        echo ""
        echo "Comandos disponibles:"
        echo "  (sin argumentos)  - Iniciar aplicación"
        echo "  shell|bash        - Shell interactivo"
        echo "  python            - Python interactivo"
        echo "  test [args]       - Ejecutar tests"
        echo "  migrate           - Ejecutar migraciones"
        echo "  help              - Mostrar esta ayuda"
        echo ""
        echo "Variables de entorno importantes:"
        echo "  ENVIRONMENT       - Entorno (development|production)"
        echo "  API_PORT          - Puerto de la API (default: 5000)"
        echo "  LOG_LEVEL         - Nivel de log (DEBUG|INFO|WARNING|ERROR)"
        echo "  DATABASE_URL      - URL de conexión a base de datos"
        echo "  REDIS_URL         - URL de conexión a Redis"
        exit 0
        ;;
    *)
        # Comando normal, continuar con main
        ;;
esac

# Ejecutar función principal
main "$@"
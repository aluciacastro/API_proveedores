#!/bin/bash

# =====================================================
# DEPLOYMENT SCRIPT - MULTI-CLOUD VM PROVISIONING SYSTEM
# Script para desplegar la aplicación en diferentes entornos
# =====================================================

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

# Variables globales
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VERSION=${VERSION:-$(date +%Y%m%d-%H%M%S)}
ENVIRONMENT=${ENVIRONMENT:-staging}
REGISTRY=${REGISTRY:-localhost:5000}
IMAGE_NAME=${IMAGE_NAME:-multicloud-api}

# =====================================================
# FUNCIONES DE UTILIDAD
# =====================================================

log() {
    echo -e "${GREEN}[DEPLOY] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[DEPLOY] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[DEPLOY] ERROR: $1${NC}"
}

info() {
    echo -e "${BLUE}[DEPLOY] $1${NC}"
}

success() {
    echo -e "${PURPLE}[DEPLOY] ✅ $1${NC}"
}

# =====================================================
# FUNCIONES DE VALIDACIÓN
# =====================================================

validate_environment() {
    log "Validando entorno de deployment: $ENVIRONMENT"
    
    case "$ENVIRONMENT" in
        "development"|"dev")
            warn "Desplegando en entorno de desarrollo"
            ;;
        "staging"|"stage")
            info "Desplegando en entorno de staging"
            ;;
        "production"|"prod")
            warn "⚠️  DESPLEGANDO EN PRODUCCIÓN ⚠️"
            read -p "¿Estás seguro? (yes/no): " -r
            if [[ $REPLY != "yes" ]]; then
                error "Deployment cancelado"
                exit 1
            fi
            ;;
        *)
            error "Entorno no reconocido: $ENVIRONMENT"
            exit 1
            ;;
    esac
    
    success "Entorno validado: $ENVIRONMENT"
}

check_prerequisites() {
    log "Verificando prerequisitos..."
    
    # Verificar Docker
    if ! command -v docker &> /dev/null; then
        error "Docker no está instalado"
        exit 1
    fi
    
    # Verificar Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose no está instalado"
        exit 1
    fi
    
    # Verificar kubectl si es deployment a Kubernetes
    if [[ "$DEPLOYMENT_TYPE" == "kubernetes" ]]; then
        if ! command -v kubectl &> /dev/null; then
            error "kubectl no está instalado (requerido para Kubernetes)"
            exit 1
        fi
    fi
    
    success "Prerequisitos verificados"
}

validate_config() {
    log "Validando configuración..."
    
    # Verificar que existen archivos necesarios
    local required_files=(
        "Dockerfile"
        "docker-compose.yml"
        "requirements.txt"
        "setup.py"
    )
    
    for file in "${required_files[@]}"; do
        if [[ ! -f "$PROJECT_ROOT/$file" ]]; then
            error "Archivo requerido no encontrado: $file"
            exit 1
        fi
    done
    
    # Verificar archivo de configuración de entorno
    local env_file="$PROJECT_ROOT/.env.$ENVIRONMENT"
    if [[ ! -f "$env_file" ]] && [[ "$ENVIRONMENT" != "development" ]]; then
        warn "Archivo de configuración no encontrado: .env.$ENVIRONMENT"
        warn "Usando .env por defecto"
    fi
    
    success "Configuración validada"
}

# =====================================================
# FUNCIONES DE BUILD
# =====================================================

run_tests() {
    log "Ejecutando tests antes del deployment..."
    
    cd "$PROJECT_ROOT"
    
    # Ejecutar tests unitarios
    if [[ -d "tests" ]]; then
        docker run --rm -v "$PWD:/app" -w /app python:3.11-slim bash -c "
            pip install -r requirements.txt && 
            pip install -e . && 
            python -m pytest tests/ -v --tb=short
        "
        success "Tests ejecutados correctamente"
    else
        warn "Directorio de tests no encontrado, saltando tests"
    fi
}

build_image() {
    log "Construyendo imagen Docker..."
    
    cd "$PROJECT_ROOT"
    
    # Build de la imagen
    local image_tag="$REGISTRY/$IMAGE_NAME:$VERSION"
    local latest_tag="$REGISTRY/$IMAGE_NAME:latest"
    
    docker build \
        --build-arg BUILD_DATE="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
        --build-arg VERSION="$VERSION" \
        --build-arg ENVIRONMENT="$ENVIRONMENT" \
        -t "$image_tag" \
        -t "$latest_tag" \
        .
    
    success "Imagen construida: $image_tag"
}

push_image() {
    log "Subiendo imagen al registry..."
    
    local image_tag="$REGISTRY/$IMAGE_NAME:$VERSION"
    local latest_tag="$REGISTRY/$IMAGE_NAME:latest"
    
    # Login al registry si es necesario
    if [[ "$REGISTRY" != "localhost:5000" ]]; then
        log "Iniciando sesión en registry..."
        echo "$REGISTRY_PASSWORD" | docker login "$REGISTRY" -u "$REGISTRY_USERNAME" --password-stdin
    fi
    
    # Push de las imágenes
    docker push "$image_tag"
    docker push "$latest_tag"
    
    success "Imagen subida al registry"
}

# =====================================================
# FUNCIONES DE DEPLOYMENT
# =====================================================

deploy_docker_compose() {
    log "Desplegando con Docker Compose..."
    
    cd "$PROJECT_ROOT"
    
    # Exportar variables para docker-compose
    export VERSION
    export ENVIRONMENT
    export REGISTRY
    export IMAGE_NAME
    
    # Usar archivo de configuración específico del entorno
    local compose_file="docker-compose.yml"
    local env_file=".env"
    
    if [[ -f "docker-compose.$ENVIRONMENT.yml" ]]; then
        compose_file="docker-compose.$ENVIRONMENT.yml"
    fi
    
    if [[ -f ".env.$ENVIRONMENT" ]]; then
        env_file=".env.$ENVIRONMENT"
    fi
    
    # Detener servicios existentes
    log "Deteniendo servicios existentes..."
    docker-compose -f "$compose_file" --env-file "$env_file" down
    
    # Iniciar servicios
    log "Iniciando servicios..."
    docker-compose -f "$compose_file" --env-file "$env_file" up -d
    
    # Verificar que los servicios están corriendo
    sleep 10
    docker-compose -f "$compose_file" --env-file "$env_file" ps
    
    success "Deployment con Docker Compose completado"
}

deploy_kubernetes() {
    log "Desplegando en Kubernetes..."
    
    cd "$PROJECT_ROOT"
    
    # Verificar que existe directorio k8s
    if [[ ! -d "k8s" ]]; then
        error "Directorio k8s/ no encontrado"
        exit 1
    fi
    
    # Aplicar configuraciones
    local k8s_env_dir="k8s/environments/$ENVIRONMENT"
    
    if [[ -d "$k8s_env_dir" ]]; then
        log "Aplicando configuración específica para $ENVIRONMENT..."
        kubectl apply -f "$k8s_env_dir/"
    fi
    
    # Aplicar configuraciones base
    log "Aplicando configuraciones base..."
    kubectl apply -f k8s/base/
    
    # Actualizar imagen en deployment
    kubectl set image deployment/multicloud-api \
        multicloud-api="$REGISTRY/$IMAGE_NAME:$VERSION"
    
    # Esperar a que el rollout complete
    kubectl rollout status deployment/multicloud-api --timeout=300s
    
    success "Deployment en Kubernetes completado"
}

deploy_heroku() {
    log "Desplegando en Heroku..."
    
    # Verificar que heroku CLI está instalado
    if ! command -v heroku &> /dev/null; then
        error "Heroku CLI no está instalado"
        exit 1
    fi
    
    cd "$PROJECT_ROOT"
    
    # Login a Heroku
    heroku auth:whoami || heroku login
    
    # Crear app si no existe
    local app_name="multicloud-api-$ENVIRONMENT"
    if ! heroku apps:info "$app_name" &> /dev/null; then
        log "Creando aplicación Heroku: $app_name"
        heroku create "$app_name"
    fi
    
    # Configurar variables de entorno
    if [[ -f ".env.$ENVIRONMENT" ]]; then
        log "Configurando variables de entorno..."
        while IFS='=' read -r key value; do
            if [[ ! -z "$key" ]] && [[ ! "$key" =~ ^# ]]; then
                heroku config:set "$key=$value" --app "$app_name"
            fi
        done < ".env.$ENVIRONMENT"
    fi
    
    # Deploy
    git push heroku main
    
    success "Deployment en Heroku completado"
}

# =====================================================
# FUNCIONES DE VERIFICACIÓN POST-DEPLOYMENT
# =====================================================

verify_deployment() {
    log "Verificando deployment..."
    
    local health_url
    case "$DEPLOYMENT_TYPE" in
        "docker-compose")
            health_url="http://localhost:5000/api/v1/health"
            ;;
        "kubernetes")
            # Obtener URL del servicio
            local service_ip=$(kubectl get service multicloud-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
            local service_port=$(kubectl get service multicloud-api -o jsonpath='{.spec.ports[0].port}')
            health_url="http://$service_ip:$service_port/api/v1/health"
            ;;
        "heroku")
            health_url="https://multicloud-api-$ENVIRONMENT.herokuapp.com/api/v1/health"
            ;;
        *)
            warn "Tipo de deployment desconocido, saltando verificación"
            return 0
            ;;
    esac
    
    # Intentar conectar al health endpoint
    local max_attempts=30
    local attempt=1
    
    while [[ $attempt -le $max_attempts ]]; do
        if curl -f -s "$health_url" > /dev/null; then
            success "Aplicación respondiendo correctamente en: $health_url"
            return 0
        fi
        
        info "Intento $attempt/$max_attempts - Esperando que la aplicación esté disponible..."
        sleep 10
        ((attempt++))
    done
    
    error "La aplicación no responde después de $max_attempts intentos"
    return 1
}

run_smoke_tests() {
    log "Ejecutando smoke tests..."
    
    local base_url
    case "$DEPLOYMENT_TYPE" in
        "docker-compose")
            base_url="http://localhost:5000"
            ;;
        "kubernetes")
            local service_ip=$(kubectl get service multicloud-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
            local service_port=$(kubectl get service multicloud-api -o jsonpath='{.spec.ports[0].port}')
            base_url="http://$service_ip:$service_port"
            ;;
        "heroku")
            base_url="https://multicloud-api-$ENVIRONMENT.herokuapp.com"
            ;;
        *)
            warn "Saltando smoke tests para deployment type: $DEPLOYMENT_TYPE"
            return 0
            ;;
    esac
    
    # Test health endpoint
    log "Probando health endpoint..."
    if ! curl -f -s "$base_url/api/v1/health" | grep -q '"status":"healthy"'; then
        error "Health check falló"
        return 1
    fi
    
    # Test providers endpoint
    log "Probando providers endpoint..."
    if ! curl -f -s "$base_url/api/v1/providers" | grep -q '"supported_providers"'; then
        error "Providers endpoint falló"
        return 1
    fi
    
    success "Smoke tests completados"
}

# =====================================================
# FUNCIONES DE ROLLBACK
# =====================================================

rollback_deployment() {
    log "Ejecutando rollback..."
    
    case "$DEPLOYMENT_TYPE" in
        "kubernetes")
            kubectl rollout undo deployment/multicloud-api
            kubectl rollout status deployment/multicloud-api
            ;;
        "docker-compose")
            # Obtener la imagen anterior
            local previous_image=$(docker images "$REGISTRY/$IMAGE_NAME" --format "table {{.Tag}}" | sed -n '2p')
            if [[ -n "$previous_image" ]] && [[ "$previous_image" != "latest" ]]; then
                log "Rollback a imagen: $REGISTRY/$IMAGE_NAME:$previous_image"
                export VERSION="$previous_image"
                deploy_docker_compose
            else
                error "No se encontró imagen anterior para rollback"
                return 1
            fi
            ;;
        "heroku")
            heroku releases:rollback --app "multicloud-api-$ENVIRONMENT"
            ;;
        *)
            error "Rollback no implementado para: $DEPLOYMENT_TYPE"
            return 1
            ;;
    esac
    
    success "Rollback completado"
}

# =====================================================
# FUNCIONES PRINCIPALES
# =====================================================

show_banner() {
    echo -e "${BLUE}"
    echo "=================================================="
    echo "  MULTI-CLOUD VM PROVISIONING SYSTEM"
    echo "  Deployment Script"
    echo "=================================================="
    echo -e "${NC}"
    echo "Entorno: $ENVIRONMENT"
    echo "Versión: $VERSION"
    echo "Registry: $REGISTRY"
    echo "Imagen: $IMAGE_NAME"
    echo "Tipo de deployment: $DEPLOYMENT_TYPE"
    echo "=================================================="
}

cleanup() {
    log "Limpiando recursos temporales..."
    
    # Limpiar imágenes Docker no utilizadas
    if [[ "$CLEANUP_IMAGES" == "true" ]]; then
        docker image prune -f
    fi
    
    success "Limpieza completada"
}

main() {
    show_banner
    
    # Validaciones
    validate_environment
    check_prerequisites
    validate_config
    
    # Pre-deployment
    if [[ "$SKIP_TESTS" != "true" ]]; then
        run_tests
    fi
    
    # Build y push de imagen
    if [[ "$SKIP_BUILD" != "true" ]]; then
        build_image
        
        if [[ "$SKIP_PUSH" != "true" ]]; then
            push_image
        fi
    fi
    
    # Deployment
    case "$DEPLOYMENT_TYPE" in
        "docker-compose")
            deploy_docker_compose
            ;;
        "kubernetes")
            deploy_kubernetes
            ;;
        "heroku")
            deploy_heroku
            ;;
        *)
            error "Tipo de deployment no soportado: $DEPLOYMENT_TYPE"
            exit 1
            ;;
    esac
    
    # Post-deployment
    if verify_deployment; then
        run_smoke_tests
        success "🎉 Deployment completado exitosamente!"
    else
        error "Deployment falló en verificación"
        
        if [[ "$AUTO_ROLLBACK" == "true" ]]; then
            warn "Ejecutando rollback automático..."
            rollback_deployment
        fi
        
        exit 1
    fi
    
    # Cleanup
    cleanup
    
    # Mostrar información útil
    echo
    echo -e "${GREEN}=================================================="
    echo "  DEPLOYMENT EXITOSO"
    echo "==================================================${NC}"
    echo "Entorno: $ENVIRONMENT"
    echo "Versión desplegada: $VERSION"
    echo "Health Check: Verificar endpoints de la aplicación"
    echo "Logs: docker-compose logs -f (para docker-compose)"
    echo "Monitoreo: Verificar métricas en Grafana/Prometheus"
    echo
}

# =====================================================
# MANEJO DE ARGUMENTOS
# =====================================================

# Valores por defecto
DEPLOYMENT_TYPE="docker-compose"
SKIP_TESTS=false
SKIP_BUILD=false
SKIP_PUSH=false
AUTO_ROLLBACK=false
CLEANUP_IMAGES=false

# Procesar argumentos
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -v|--version)
            VERSION="$2"
            shift 2
            ;;
        -t|--type)
            DEPLOYMENT_TYPE="$2"
            shift 2
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        --skip-push)
            SKIP_PUSH=true
            shift
            ;;
        --auto-rollback)
            AUTO_ROLLBACK=true
            shift
            ;;
        --cleanup)
            CLEANUP_IMAGES=true
            shift
            ;;
        --rollback)
            log "Ejecutando rollback para $ENVIRONMENT..."
            rollback_deployment
            exit $?
            ;;
        -h|--help)
            echo "Multi-Cloud VM Provisioning System - Deploy Script"
            echo ""
            echo "Uso: $0 [opciones]"
            echo ""
            echo "Opciones:"
            echo "  -e, --environment ENV    Entorno de deployment (dev|staging|prod)"
            echo "  -v, --version VERSION    Versión a desplegar"
            echo "  -t, --type TYPE          Tipo de deployment (docker-compose|kubernetes|heroku)"
            echo "  --skip-tests             Saltar ejecución de tests"
            echo "  --skip-build             Saltar build de imagen"
            echo "  --skip-push              Saltar push al registry"
            echo "  --auto-rollback          Rollback automático en caso de falla"
            echo "  --cleanup                Limpiar imágenes no utilizadas"
            echo "  --rollback               Ejecutar rollback"
            echo "  -h, --help               Mostrar esta ayuda"
            echo ""
            echo "Variables de entorno:"
            echo "  REGISTRY                 Registry de imágenes Docker"
            echo "  IMAGE_NAME               Nombre de la imagen"
            echo "  REGISTRY_USERNAME        Usuario del registry"
            echo "  REGISTRY_PASSWORD        Password del registry"
            echo ""
            exit 0
            ;;
        *)
            error "Opción desconocida: $1"
            exit 1
            ;;
    esac
done

# Ejecutar función principal
main
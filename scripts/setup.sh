#!/bin/bash

# =====================================================
# SETUP SCRIPT - MULTI-CLOUD VM PROVISIONING SYSTEM
# Script para configurar el entorno de desarrollo
# =====================================================

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# =====================================================
# FUNCIONES DE UTILIDAD
# =====================================================

log() {
    echo -e "${GREEN}[SETUP] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[SETUP] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[SETUP] ERROR: $1${NC}"
}

info() {
    echo -e "${BLUE}[SETUP] $1${NC}"
}

success() {
    echo -e "${PURPLE}[SETUP] ✅ $1${NC}"
}

# =====================================================
# VERIFICACIONES DEL SISTEMA
# =====================================================

check_python() {
    log "Verificando instalación de Python..."
    
    if ! command -v python3 &> /dev/null; then
        error "Python 3 no está instalado"
        echo "Por favor instala Python 3.9 o superior"
        exit 1
    fi
    
    # Verificar versión de Python
    local python_version=$(python3 --version | cut -d' ' -f2)
    local major_version=$(echo $python_version | cut -d'.' -f1)
    local minor_version=$(echo $python_version | cut -d'.' -f2)
    
    if [[ $major_version -lt 3 ]] || [[ $major_version -eq 3 && $minor_version -lt 9 ]]; then
        error "Se requiere Python 3.9 o superior. Versión actual: $python_version"
        exit 1
    fi
    
    success "Python $python_version encontrado"
}

check_pip() {
    log "Verificando instalación de pip..."
    
    if ! command -v pip3 &> /dev/null; then
        error "pip3 no está instalado"
        echo "Instalando pip..."
        python3 -m ensurepip --upgrade
    fi
    
    # Actualizar pip
    python3 -m pip install --upgrade pip
    success "pip verificado y actualizado"
}

check_git() {
    log "Verificando instalación de Git..."
    
    if ! command -v git &> /dev/null; then
        warn "Git no está instalado. Se recomienda para desarrollo"
    else
        local git_version=$(git --version)
        success "Git encontrado: $git_version"
    fi
}

check_docker() {
    log "Verificando instalación de Docker..."
    
    if ! command -v docker &> /dev/null; then
        warn "Docker no está instalado. Se recomienda para deployment"
    else
        local docker_version=$(docker --version)
        success "Docker encontrado: $docker_version"
        
        # Verificar si Docker está corriendo
        if ! docker info &> /dev/null; then
            warn "Docker no está corriendo"
        else
            success "Docker está corriendo"
        fi
    fi
}

# =====================================================
# CONFIGURACIÓN DEL ENTORNO VIRTUAL
# =====================================================

setup_virtual_environment() {
    log "Configurando entorno virtual..."
    
    # Verificar si ya existe
    if [[ -d "venv" ]]; then
        warn "El entorno virtual ya existe"
        read -p "¿Deseas recrearlo? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            log "Eliminando entorno virtual existente..."
            rm -rf venv
        else
            info "Usando entorno virtual existente"
            return 0
        fi
    fi
    
    # Crear entorno virtual
    log "Creando entorno virtual..."
    python3 -m venv venv
    
    success "Entorno virtual creado"
}

activate_virtual_environment() {
    log "Activando entorno virtual..."
    
    # Activar entorno virtual
    source venv/bin/activate
    
    # Verificar que está activado
    if [[ "$VIRTUAL_ENV" != "" ]]; then
        success "Entorno virtual activado: $VIRTUAL_ENV"
    else
        error "No se pudo activar el entorno virtual"
        exit 1
    fi
}

# =====================================================
# INSTALACIÓN DE DEPENDENCIAS
# =====================================================

install_dependencies() {
    log "Instalando dependencias de Python..."
    
    # Actualizar pip en el entorno virtual
    pip install --upgrade pip wheel setuptools
    
    # Instalar dependencias principales
    if [[ -f "requirements.txt" ]]; then
        log "Instalando dependencias desde requirements.txt..."
        pip install -r requirements.txt
    else
        error "Archivo requirements.txt no encontrado"
        exit 1
    fi
    
    # Instalar dependencias de desarrollo si existen
    if [[ -f "requirements-dev.txt" ]]; then
        log "Instalando dependencias de desarrollo..."
        pip install -r requirements-dev.txt
    fi
    
    # Instalar el paquete en modo desarrollo
    if [[ -f "setup.py" ]]; then
        log "Instalando paquete en modo desarrollo..."
        pip install -e .
    fi
    
    success "Dependencias instaladas"
}

# =====================================================
# CONFIGURACIÓN DE ARCHIVOS
# =====================================================

setup_environment_files() {
    log "Configurando archivos de entorno..."
    
    # Copiar archivo de ejemplo si no existe
    if [[ ! -f ".env" ]]; then
        if [[ -f ".env.example" ]]; then
            log "Copiando .env.example a .env..."
            cp .env.example .env
            info "Archivo .env creado. Por favor revisa y ajusta la configuración."
        else
            warn "Archivo .env.example no encontrado"
        fi
    else
        info "Archivo .env ya existe"
    fi
    
    success "Archivos de entorno configurados"
}

create_directories() {
    log "Creando directorios necesarios..."
    
    # Crear directorios si no existen
    local directories=(
        "logs"
        "data"
        "tmp"
        "config"
        "docs"
    )
    
    for dir in "${directories[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir"
            info "Directorio creado: $dir"
        fi
    done
    
    success "Directorios creados"
}

# =====================================================
# CONFIGURACIÓN DE HERRAMIENTAS DE DESARROLLO
# =====================================================

setup_pre_commit() {
    log "Configurando pre-commit hooks..."
    
    if command -v pre-commit &> /dev/null; then
        if [[ -f ".pre-commit-config.yaml" ]]; then
            pre-commit install
            success "Pre-commit hooks instalados"
        else
            warn "Archivo .pre-commit-config.yaml no encontrado"
        fi
    else
        warn "pre-commit no está instalado. Instala con: pip install pre-commit"
    fi
}

setup_ide_config() {
    log "Configurando archivos de IDE..."
    
    # Crear configuración básica para VS Code
    if [[ ! -d ".vscode" ]]; then
        mkdir -p .vscode
        
        # Configuración de settings
        cat > .vscode/settings.json << EOF
{
    "python.pythonPath": "./venv/bin/python",
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.linting.mypyEnabled": true,
    "python.formatting.provider": "black",
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"],
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true,
        ".pytest_cache": true,
        ".coverage": true,
        "htmlcov": true
    }
}
EOF
        
        success "Configuración de VS Code creada"
    fi
}

# =====================================================
# VERIFICACIÓN DE LA INSTALACIÓN
# =====================================================

run_tests() {
    log "Ejecutando tests para verificar instalación..."
    
    if command -v pytest &> /dev/null; then
        if [[ -d "tests" ]]; then
            # Ejecutar tests básicos
            pytest tests/ -v --tb=short
            success "Tests ejecutados correctamente"
        else
            warn "Directorio de tests no encontrado"
        fi
    else
        warn "pytest no está instalado"
    fi
}

verify_installation() {
    log "Verificando instalación..."
    
    # Verificar que se pueden importar módulos principales
    python -c "
import sys
sys.path.insert(0, '.')

try:
    from src.domain.entities.virtual_machine import VirtualMachine
    from src.application.use_cases.provision_vm import ProvisionVMUseCase
    from src.infrastructure.config.dependency_injection import DIContainer
    print('✅ Módulos principales importados correctamente')
except ImportError as e:
    print(f'❌ Error importando módulos: {e}')
    sys.exit(1)
" && success "Verificación de módulos completada"
}

# =====================================================
# FUNCIÓN PRINCIPAL
# =====================================================

show_banner() {
    echo -e "${BLUE}"
    echo "=================================================="
    echo "  MULTI-CLOUD VM PROVISIONING SYSTEM"
    echo "  Setup Script - Entorno de Desarrollo"
    echo "=================================================="
    echo -e "${NC}"
}

show_completion_message() {
    echo
    echo -e "${GREEN}=================================================="
    echo "  🎉 SETUP COMPLETADO EXITOSAMENTE"
    echo "==================================================${NC}"
    echo
    echo -e "${YELLOW}Próximos pasos:${NC}"
    echo "1. Activar el entorno virtual:"
    echo -e "   ${BLUE}source venv/bin/activate${NC}"
    echo
    echo "2. Revisar configuración en .env"
    echo
    echo "3. Ejecutar la aplicación:"
    echo -e "   ${BLUE}python -m src.interfaces.web.app${NC}"
    echo
    echo "4. Acceder a la API:"
    echo -e "   ${BLUE}http://localhost:5000/api/v1/health${NC}"
    echo
    echo -e "${YELLOW}Para desarrollo con Docker:${NC}"
    echo -e "   ${BLUE}docker-compose up -d${NC}"
    echo
}

main() {
    show_banner
    
    # Verificar sistema
    check_python
    check_pip
    check_git
    check_docker
    
    # Configurar entorno
    setup_virtual_environment
    activate_virtual_environment
    install_dependencies
    
    # Configurar archivos
    setup_environment_files
    create_directories
    
    # Configurar herramientas de desarrollo
    setup_pre_commit
    setup_ide_config
    
    # Verificar instalación
    verify_installation
    
    # Ejecutar tests si están disponibles
    if [[ "${RUN_TESTS:-true}" == "true" ]]; then
        run_tests
    fi
    
    show_completion_message
}

# =====================================================
# MANEJO DE ARGUMENTOS
# =====================================================

case "${1:-}" in
    "--help"|"-h"|"help")
        echo "Multi-Cloud VM Provisioning System - Setup Script"
        echo ""
        echo "Uso: $0 [opciones]"
        echo ""
        echo "Opciones:"
        echo "  --help, -h     Mostrar esta ayuda"
        echo "  --no-tests     No ejecutar tests durante el setup"
        echo "  --docker-only  Solo verificar Docker"
        echo ""
        exit 0
        ;;
    "--no-tests")
        export RUN_TESTS=false
        main
        ;;
    "--docker-only")
        check_docker
        exit 0
        ;;
    "")
        main
        ;;
    *)
        error "Opción desconocida: $1"
        echo "Usa --help para ver opciones disponibles"
        exit 1
        ;;
esac
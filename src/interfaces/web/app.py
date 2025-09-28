# src/interfaces/web/app.py
"""
Flask Application Setup
"""

import logging
from flask import Flask
from flask_cors import CORS
from infrastructure.config.dependency_injection import DIContainer
from infrastructure.config.settings import Settings
from .controllers.vm_controller import VMController
from .controllers.health_controller import HealthController

def create_app(settings: Settings = None) -> Flask:
    """
    Factory function para crear la aplicación Flask
    Application Factory Pattern
    """
    app = Flask(__name__)
    
    # Configuración
    if settings is None:
        settings = Settings()
    
    app.config['DEBUG'] = settings.api.debug
    app.config['SECRET_KEY'] = settings.security.secret_key
    
    # CORS
    if settings.api.cors_enabled:
        CORS(app, origins=settings.api.cors_origins or "*")
    
    # Configurar logging
    setup_logging(settings.logging)
    
    # Contenedor de dependencias
    container = DIContainer(settings)
    
    # Controladores
    vm_controller = VMController(
        provision_use_case=container.get('provision_vm_use_case'),
        terminate_use_case=container.get('terminate_vm_use_case'),
        get_status_use_case=container.get('get_vm_status_use_case')
    )
    
    health_controller = HealthController(container)
    
    # Registrar rutas
    register_routes(app, vm_controller, health_controller, container)
    
    # Middleware
    register_middleware(app)
    
    return app

def register_routes(
    app: Flask, 
    vm_controller: VMController, 
    health_controller: HealthController,
    container: DIContainer
):
    """Registra todas las rutas de la aplicación"""
    
    # VM Routes
    @app.route('/api/v1/vms/provision/<provider>', methods=['POST'])
    def provision_vm(provider):
        return vm_controller.provision_vm(provider)
    
    @app.route('/api/v1/vms/<vm_id>/terminate', methods=['DELETE'])
    def terminate_vm(vm_id):
        return vm_controller.terminate_vm(vm_id)
    
    @app.route('/api/v1/vms/<vm_id>', methods=['GET'])
    def get_vm_status(vm_id):
        return vm_controller.get_vm_status(vm_id)
    
    # Health Routes
    @app.route('/api/v1/health', methods=['GET'])
    def health_check():
        return health_controller.health_check()
    
    @app.route('/api/v1/health/detailed', methods=['GET'])
    def detailed_health():
        return health_controller.detailed_health()
    
    # Provider Routes
    @app.route('/api/v1/providers', methods=['GET'])
    def get_providers():
        try:
            factory = container.get('cloud_provider_factory')
            return {
                'success': True,
                'data': {
                    'supported_providers': factory.get_supported_providers(),
                    'total_count': len(factory.get_supported_providers())
                }
            }, 200
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }, 500
    
    @app.route('/api/v1/providers/<provider>/info', methods=['GET'])
    def get_provider_info(provider):
        try:
            factory = container.get('cloud_provider_factory')
            info = factory.get_provider_info(provider)
            return {
                'success': True,
                'data': info
            }, 200
        except ValueError as e:
            return {
                'success': False,
                'error': str(e)
            }, 404
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }, 500

def register_middleware(app: Flask):
    """Registra middleware de la aplicación"""
    
    @app.before_request
    def log_request():
        """Log de requests entrantes"""
        logger = logging.getLogger('request')
        logger.info(f"{request.method} {request.path} - {request.remote_addr}")
    
    @app.after_request
    def log_response(response):
        """Log de responses"""
        logger = logging.getLogger('response')
        logger.info(f"{request.method} {request.path} - {response.status_code}")
        return response
    
    @app.errorhandler(404)
    def not_found(error):
        return {
            'success': False,
            'error': 'Endpoint no encontrado',
            'error_type': 'not_found'
        }, 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return {
            'success': False,
            'error': 'Método no permitido',
            'error_type': 'method_not_allowed'
        }, 405
    
    @app.errorhandler(500)
    def internal_error(error):
        return {
            'success': False,
            'error': 'Error interno del servidor',
            'error_type': 'internal_error'
        }, 500

def setup_logging(logging_config):
    """Configura el sistema de logging"""
    logging.basicConfig(
        level=getattr(logging, logging_config.level),
        format=logging_config.format
    )
    
    # Si se especifica archivo de log
    if logging_config.file_path:
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            logging_config.file_path,
            maxBytes=logging_config.max_file_size,
            backupCount=logging_config.backup_count
        )
        file_handler.setFormatter(logging.Formatter(logging_config.format))
        
        # Agregar handler a logger root
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)

def main():
    """Punto de entrada principal"""
    settings = Settings()
    app = create_app(settings)
    
    logging.info(f"Iniciando aplicación en {settings.api.host}:{settings.api.port}")
    logging.info(f"Entorno: {settings.environment}")
    logging.info(f"Debug: {settings.api.debug}")
    
    app.run(
        host=settings.api.host,
        port=settings.api.port,
        debug=settings.api.debug
    )

if __name__ == '__main__':
    main()

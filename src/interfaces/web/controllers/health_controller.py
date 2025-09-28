# src/interfaces/web/controllers/health_controller.py
"""
Health Check Controller
"""

import logging
from typing import Dict, Any, Tuple
from datetime import datetime
from infrastructure.config.dependency_injection import DIContainer

class HealthController:
    """Controlador para health checks y monitoreo"""
    
    def __init__(self, container: DIContainer):
        self._container = container
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def health_check(self) -> Tuple[Dict[str, Any], int]:
        """Health check básico"""
        try:
            # Verificar servicios críticos
            vm_repository = self._container.get('vm_repository')
            cloud_factory = self._container.get('cloud_provider_factory')
            
            health_status = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'version': '1.0.0',
                'environment': self._container.get('settings').environment,
                'services': {
                    'vm_repository': 'healthy',
                    'cloud_providers': 'healthy'
                },
                'supported_providers': cloud_factory.get_supported_providers()
            }
            
            return health_status, 200
            
        except Exception as e:
            self._logger.error(f"Health check falló: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }, 503
    
    def detailed_health(self) -> Tuple[Dict[str, Any], int]:
        """Health check detallado"""
        try:
            container_info = self._container.get_container_info()
            vm_repository = self._container.get('vm_repository')
            
            # Estadísticas del repositorio
            if hasattr(vm_repository, 'get_statistics'):
                repo_stats = vm_repository.get_statistics()
            else:
                repo_stats = {'note': 'Statistics not available'}
            
            # Validar proveedores
            cloud_factory = self._container.get('cloud_provider_factory')
            provider_validation = cloud_factory.validate_all_providers()
            
            return {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'container': container_info,
                'repository_stats': repo_stats,
                'provider_validation': provider_validation,
                'memory_usage': self._get_memory_usage()
            }, 200
            
        except Exception as e:
            self._logger.error(f"Detailed health check falló: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }, 503
    
    def _get_memory_usage(self) -> Dict[str, Any]:
        """Obtiene información de uso de memoria"""
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            
            return {
                'rss_mb': memory_info.rss / 1024 / 1024,
                'vms_mb': memory_info.vms / 1024 / 1024,
                'percent': process.memory_percent()
            }
        except ImportError:
            return {'note': 'psutil not available'}
        except Exception as e:
            return {'error': str(e)}

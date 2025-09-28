# src/infrastructure/gateways/base_adapter.py
"""
Base Cloud Provider Adapter - Template Method Pattern
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from datetime import datetime
import time
import uuid

from application.ports.gateways import CloudProviderGateway, ProviderError

class BaseCloudProviderAdapter(CloudProviderGateway):
    """
    Adaptador base para proveedores cloud
    Implementa Template Method Pattern
    """
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self._logger = logging.getLogger(f"{self.__class__.__name__}")
        self._is_available = True
        self._rate_limit_delay = 0.1  # 100ms delay between calls
    
    def provision_vm(self, config: Dict[str, Any]) -> str:
        """Template Method para aprovisionamiento"""
        try:
            self._logger.info(f"Iniciando aprovisionamiento en {self.provider_name}")
            
            # 1. Pre-validación
            self._validate_availability()
            self._apply_rate_limiting()
            
            # 2. Validar configuración específica
            self.validate_config(config)
            
            # 3. Pre-procesamiento
            processed_config = self._preprocess_config(config)
            
            # 4. Crear VM (método específico del proveedor)
            vm_id = self._create_vm_instance(processed_config)
            
            # 5. Post-procesamiento
            self._postprocess_vm(vm_id, processed_config)
            
            self._logger.info(f"VM {vm_id} aprovisionada exitosamente en {self.provider_name}")
            return vm_id
            
        except Exception as e:
            self._logger.error(f"Error aprovisionando en {self.provider_name}: {e}")
            raise ProviderError(str(e), self.provider_name)
    
    def _validate_availability(self):
        """Valida que el proveedor esté disponible"""
        if not self._is_available:
            raise ProviderError(f"Proveedor {self.provider_name} no disponible", self.provider_name)
    
    def _apply_rate_limiting(self):
        """Aplica rate limiting para evitar sobrecargar APIs"""
        time.sleep(self._rate_limit_delay)
    
    def _preprocess_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-procesamiento común de configuración"""
        return {
            **config,
            'timestamp': datetime.now().isoformat(),
            'request_id': str(uuid.uuid4())
        }
    
    @abstractmethod
    def _create_vm_instance(self, config: Dict[str, Any]) -> str:
        """Método específico para crear la instancia - debe implementarse en subclases"""
        pass
    
    def _postprocess_vm(self, vm_id: str, config: Dict[str, Any]) -> None:
        """Post-procesamiento común"""
        self._logger.debug(f"Post-procesando VM {vm_id}")
        
        # Simular configuración adicional
        time.sleep(0.1)
    
    def get_vm_status(self, provider_vm_id: str) -> str:
        """Obtiene el estado de una VM"""
        self._logger.debug(f"Consultando estado de VM {provider_vm_id}")
        return "running"  # Simulado
    
    def terminate_vm(self, provider_vm_id: str) -> bool:
        """Termina una VM"""
        self._logger.info(f"Terminando VM {provider_vm_id} en {self.provider_name}")
        time.sleep(0.2)  # Simular operación
        return True
    
    def start_vm(self, provider_vm_id: str) -> bool:
        """Inicia una VM"""
        self._logger.info(f"Iniciando VM {provider_vm_id} en {self.provider_name}")
        return True
    
    def stop_vm(self, provider_vm_id: str) -> bool:
        """Detiene una VM"""
        self._logger.info(f"Deteniendo VM {provider_vm_id} en {self.provider_name}")
        return True
    
    def get_vm_metrics(self, provider_vm_id: str) -> Dict[str, Any]:
        """Obtiene métricas de una VM"""
        return {
            'cpu_utilization': 45.2,
            'memory_utilization': 60.8,
            'network_in': 1024,
            'network_out': 2048,
            'timestamp': datetime.now().isoformat()
        }
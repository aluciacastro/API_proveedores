# src/application/ports/gateways.py
"""
Gateway Ports (Interfaces) for External Services
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class CloudProviderGateway(ABC):
    """Puerto para comunicación con proveedores cloud"""
    
    @abstractmethod
    def provision_vm(self, config: Dict[str, Any]) -> str:
        """
        Aprovisiona una VM en el proveedor
        
        Args:
            config: Configuración específica del proveedor
            
        Returns:
            str: ID de la VM en el proveedor
            
        Raises:
            ProviderError: Si hay error en el aprovisionamiento
        """
        pass
    
    @abstractmethod
    def get_vm_status(self, provider_vm_id: str) -> str:
        """Obtiene el estado de una VM en el proveedor"""
        pass
    
    @abstractmethod
    def terminate_vm(self, provider_vm_id: str) -> bool:
        """Termina una VM en el proveedor"""
        pass
    
    @abstractmethod
    def start_vm(self, provider_vm_id: str) -> bool:
        """Inicia una VM en el proveedor"""
        pass
    
    @abstractmethod
    def stop_vm(self, provider_vm_id: str) -> bool:
        """Detiene una VM en el proveedor"""
        pass
    
    @abstractmethod
    def get_vm_metrics(self, provider_vm_id: str) -> Dict[str, Any]:
        """Obtiene métricas de una VM"""
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Valida la configuración antes del aprovisionamiento"""
        pass
    
    @abstractmethod
    def get_available_regions(self) -> List[str]:
        """Obtiene regiones disponibles del proveedor"""
        pass
    
    @abstractmethod
    def get_available_instance_types(self, region: str) -> List[str]:
        """Obtiene tipos de instancia disponibles"""
        pass

class ProviderError(Exception):
    """Excepción base para errores de proveedor"""
    def __init__(self, message: str, provider: str, error_code: str = None):
        self.provider = provider
        self.error_code = error_code
        super().__init__(message)

class ProviderUnavailableError(ProviderError):
    """Proveedor no disponible"""
    pass

class ProviderConfigurationError(ProviderError):
    """Error de configuración del proveedor"""
    pass

class ProviderQuotaExceededError(ProviderError):
    """Cuota del proveedor excedida"""
    pass

# src/infrastructure/gateways/azure_adapter.py
"""
Azure Cloud Provider Adapter
"""

import uuid
from typing import Dict, Any, List
from .base_adapter import BaseCloudProviderAdapter
from application.ports.gateways import ProviderConfigurationError

class AzureCloudAdapter(BaseCloudProviderAdapter):
    """Adaptador específico para Microsoft Azure"""
    
    def __init__(self):
        super().__init__("Azure")
        self._available_regions = [
            'eastus', 'westus2', 'westeurope', 'southeastasia'
        ]
        self._available_vm_sizes = [
            'Standard_B1s', 'Standard_B1ms', 'Standard_B2s',
            'Standard_D2s_v3', 'Standard_D4s_v3', 'Standard_D8s_v3'
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Valida configuración específica de Azure"""
        required_fields = ['vmSize', 'resourceGroup', 'image', 'virtualNetwork']
        
        for field in required_fields:
            if field not in config:
                raise ProviderConfigurationError(
                    f"Campo requerido faltante para Azure: {field}",
                    self.provider_name
                )
        
        # Validar tamaño de VM
        if config['vmSize'] not in self._available_vm_sizes:
            raise ProviderConfigurationError(
                f"Tamaño de VM Azure no soportado: {config['vmSize']}",
                self.provider_name
            )
        
        return True
    
    def _create_vm_instance(self, config: Dict[str, Any]) -> str:
        """Crea una VM en Azure"""
        self._logger.info(
            f"Creando VM Azure {config['vmSize']} en {config['resourceGroup']}"
        )
        
        # Simular llamada a Azure API
        import time
        time.sleep(0.4)
        
        # Generar ID de VM Azure
        vm_id = f"vm-{uuid.uuid4().hex[:8]}"
        
        self._logger.info(f"VM Azure creada: {vm_id}")
        return vm_id
    
    def get_available_regions(self) -> List[str]:
        """Obtiene regiones disponibles de Azure"""
        return self._available_regions.copy()
    
    def get_available_instance_types(self, region: str) -> List[str]:
        """Obtiene tamaños de VM disponibles"""
        return self._available_vm_sizes.copy()

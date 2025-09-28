# src/infrastructure/gateways/gcp_adapter.py
"""
Google Cloud Platform Adapter
"""

import uuid
from typing import Dict, Any, List
from .base_adapter import BaseCloudProviderAdapter
from application.ports.gateways import ProviderConfigurationError

class GCPCloudAdapter(BaseCloudProviderAdapter):
    """Adaptador específico para Google Cloud Platform"""
    
    def __init__(self):
        super().__init__("GCP")
        self._available_zones = [
            'us-central1-a', 'us-west1-b', 'europe-west1-c', 'asia-southeast1-a'
        ]
        self._available_machine_types = [
            'f1-micro', 'g1-small', 'n1-standard-1', 'n1-standard-2',
            'n1-standard-4', 'n2-standard-2', 'e2-medium'
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Valida configuración específica de GCP"""
        required_fields = ['machineType', 'zone', 'bootDisk', 'project']
        
        for field in required_fields:
            if field not in config:
                raise ProviderConfigurationError(
                    f"Campo requerido faltante para GCP: {field}",
                    self.provider_name
                )
        
        # Validar zona
        if config['zone'] not in self._available_zones:
            raise ProviderConfigurationError(
                f"Zona GCP no soportada: {config['zone']}",
                self.provider_name
            )
        
        # Validar tipo de máquina
        if config['machineType'] not in self._available_machine_types:
            raise ProviderConfigurationError(
                f"Tipo de máquina GCP no soportado: {config['machineType']}",
                self.provider_name
            )
        
        return True
    
    def _create_vm_instance(self, config: Dict[str, Any]) -> str:
        """Crea una instancia en Google Compute Engine"""
        self._logger.info(
            f"Creando instancia GCE {config['machineType']} en zona {config['zone']}"
        )
        
        # Simular llamada a GCP API
        import time
        time.sleep(0.3)
        
        # Generar ID de instancia GCP
        instance_id = f"instance-{uuid.uuid4().hex[:8]}"
        
        self._logger.info(f"Instancia GCE creada: {instance_id}")
        return instance_id
    
    def get_available_regions(self) -> List[str]:
        """Obtiene zonas disponibles de GCP"""
        return self._available_zones.copy()
    
    def get_available_instance_types(self, region: str) -> List[str]:
        """Obtiene tipos de máquina disponibles"""
        return self._available_machine_types.copy()

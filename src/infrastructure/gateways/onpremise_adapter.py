# src/infrastructure/gateways/onpremise_adapter.py
"""
On-Premise Infrastructure Adapter
"""

import uuid
from typing import Dict, Any, List
from .base_adapter import BaseCloudProviderAdapter
from application.ports.gateways import ProviderConfigurationError

class OnPremiseCloudAdapter(BaseCloudProviderAdapter):
    """Adaptador para infraestructura On-Premise (VMware/KVM)"""
    
    def __init__(self):
        super().__init__("OnPremise")
        self._available_datacenters = [
            'DC-East', 'DC-West', 'DC-Europe', 'DC-Asia'
        ]
        self._available_networks = [
            'VLAN-100', 'VLAN-200', 'VLAN-300', 'DMZ-NET'
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Valida configuración específica de On-Premise"""
        required_fields = ['cpuCores', 'ramGB', 'diskGB', 'datacenter', 'network']
        
        for field in required_fields:
            if field not in config:
                raise ProviderConfigurationError(
                    f"Campo requerido faltante para OnPremise: {field}",
                    self.provider_name
                )
        
        # Validar datacenter
        if config['datacenter'] not in self._available_datacenters:
            raise ProviderConfigurationError(
                f"Datacenter no disponible: {config['datacenter']}",
                self.provider_name
            )
        
        # Validar red
        if config['network'] not in self._available_networks:
            raise ProviderConfigurationError(
                f"Red no disponible: {config['network']}",
                self.provider_name
            )
        
        # Validar recursos
        if config['cpuCores'] > 32:
            raise ProviderConfigurationError(
                "Máximo 32 CPU cores para OnPremise",
                self.provider_name
            )
        
        if config['ramGB'] > 256:
            raise ProviderConfigurationError(
                "Máximo 256 GB RAM para OnPremise",
                self.provider_name
            )
        
        return True
    
    def _create_vm_instance(self, config: Dict[str, Any]) -> str:
        """Crea una VM en infraestructura On-Premise"""
        self._logger.info(
            f"Desplegando VM OnPremise: {config['cpuCores']}vCPU/"
            f"{config['ramGB']}GB en {config['datacenter']}"
        )
        
        # Simular aprovisionamiento en VMware/KVM
        import time
        time.sleep(0.8)  # On-premise suele ser más lento
        
        # Generar ID de VM
        vm_id = f"vm-{uuid.uuid4().hex[:8]}"
        
        self._logger.info(f"VM OnPremise desplegada: {vm_id}")
        return vm_id
    
    def get_available_regions(self) -> List[str]:
        """Obtiene datacenters disponibles"""
        return self._available_datacenters.copy()
    
    def get_available_instance_types(self, region: str) -> List[str]:
        """Para OnPremise, retorna configuraciones típicas"""
        return [
            "2vCPU/4GB", "4vCPU/8GB", "8vCPU/16GB", "16vCPU/32GB"
        ]
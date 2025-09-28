# src/infrastructure/gateways/aws_adapter.py
"""
AWS Cloud Provider Adapter
"""

import uuid
from typing import Dict, Any, List
from .base_adapter import BaseCloudProviderAdapter
from application.ports.gateways import ProviderConfigurationError

class AWSCloudAdapter(BaseCloudProviderAdapter):
    """Adaptador específico para Amazon Web Services"""
    
    def __init__(self):
        super().__init__("AWS")
        self._available_regions = [
            'us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'
        ]
        self._available_instance_types = [
            't2.micro', 't2.small', 't2.medium', 't3.micro', 't3.small',
            't3.medium', 't3.large', 'm5.large', 'm5.xlarge', 'c5.large'
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Valida configuración específica de AWS"""
        required_fields = ['instanceType', 'region', 'ami', 'vpc']
        
        for field in required_fields:
            if field not in config:
                raise ProviderConfigurationError(
                    f"Campo requerido faltante para AWS: {field}",
                    self.provider_name
                )
        
        # Validar región
        if config['region'] not in self._available_regions:
            raise ProviderConfigurationError(
                f"Región AWS no soportada: {config['region']}",
                self.provider_name
            )
        
        # Validar tipo de instancia
        if config['instanceType'] not in self._available_instance_types:
            raise ProviderConfigurationError(
                f"Tipo de instancia AWS no soportado: {config['instanceType']}",
                self.provider_name
            )
        
        return True
    
    def _create_vm_instance(self, config: Dict[str, Any]) -> str:
        """Crea una instancia EC2 en AWS"""
        self._logger.info(
            f"Creando instancia EC2 {config['instanceType']} en región {config['region']}"
        )
        
        # Simular llamada a AWS API
        import time
        time.sleep(0.5)  # Simular latencia de red
        
        # Generar ID de instancia AWS
        instance_id = f"i-{uuid.uuid4().hex[:8]}"
        
        self._logger.info(f"Instancia EC2 creada: {instance_id}")
        return instance_id
    
    def get_available_regions(self) -> List[str]:
        """Obtiene regiones disponibles de AWS"""
        return self._available_regions.copy()
    
    def get_available_instance_types(self, region: str) -> List[str]:
        """Obtiene tipos de instancia disponibles en una región"""
        if region not in self._available_regions:
            return []
        return self._available_instance_types.copy()
# src/interfaces/facade/multicloud_facade.py
"""
Multicloud Facade - Simplified Interface
"""

import logging
from typing import List, Dict, Any
from decimal import Decimal

from infrastructure.config.dependency_injection import DIContainer
from application.dtos.provision_request import ProvisionVMRequest
from domain.value_objects.resource_spec import ResourceSpec
from domain.exceptions.domain_exceptions import ValidationError

class MultiCloudFacade:
    """
    Facade que simplifica las operaciones del sistema
    Implementa Facade Pattern para ocultar la complejidad
    """
    
    def __init__(self, container: DIContainer):
        self._container = container
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def provision_simple_vm(
        self,
        provider: str,
        instance_type: str,
        region: str = "us-east-1",
        requested_by: str = "system"
    ) -> str:
        """Aprovisionamiento simple con configuración por defecto"""
        try:
            # Configuración por defecto según proveedor
            default_configs = {
                'aws': {
                    'instanceType': instance_type,
                    'region': region,
                    'ami': 'ami-12345678',
                    'vpc': 'vpc-default'
                },
                'azure': {
                    'vmSize': instance_type,
                    'resourceGroup': 'rg-default',
                    'image': 'Ubuntu-20.04',
                    'virtualNetwork': 'vnet-default'
                },
                'gcp': {
                    'machineType': instance_type,
                    'zone': region,
                    'bootDisk': 'ubuntu-2004-lts',
                    'project': 'default-project'
                }
            }
            
            config = default_configs.get(provider.lower(), {})
            if not config:
                raise ValidationError(f"Proveedor {provider} no soportado para aprovisionamiento simple")
            
            # Crear request
            request = ProvisionVMRequest(
                provider=provider,
                instance_type=instance_type,
                region=region,
                resource_spec=ResourceSpec(cpu_cores=2, memory_gb=4, storage_gb=50),
                requested_by=requested_by,
                config=config,
                tags={'created_by': 'facade', 'purpose': 'simple_provisioning'}
            )
            
            # Ejecutar
            use_case = self._container.get('provision_vm_use_case')
            response = use_case.execute(request)
            
            self._logger.info(f"VM simple aprovisionada: {response.vm_id}")
            return response.vm_id
            
        except Exception as e:
            self._logger.error(f"Error en aprovisionamiento simple: {e}")
            raise
    
    def get_cost_estimate(
        self,
        provider: str,
        cpu_cores: int = 2,
        memory_gb: int = 4,
        storage_gb: int = 50,
        hours: int = 24
    ) -> Decimal:
        """Obtiene estimación de costos"""
        try:
            cost_calculator = self._container.get('cost_calculator')
            resource_spec = ResourceSpec(cpu_cores, memory_gb, storage_gb)
            
            cost = cost_calculator.calculate_estimated_cost(provider, resource_spec, hours)
            return cost.amount
            
        except Exception as e:
            self._logger.error(f"Error calculando costo: {e}")
            raise
    
    def compare_providers(
        self,
        cpu_cores: int = 2,
        memory_gb: int = 4,
        storage_gb: int = 50,
        hours: int = 720  # 1 mes
    ) -> Dict[str, Decimal]:
        """Compara costos entre todos los proveedores"""
        try:
            cost_calculator = self._container.get('cost_calculator')
            resource_spec = ResourceSpec(cpu_cores, memory_gb, storage_gb)
            
            costs = cost_calculator.compare_provider_costs(resource_spec, hours)
            return {provider: cost.amount for provider, cost in costs.items()}
            
        except Exception as e:
            self._logger.error(f"Error comparando proveedores: {e}")
            raise
    
    def get_cheapest_provider(
        self,
        cpu_cores: int = 2,
        memory_gb: int = 4,
        storage_gb: int = 50,
        hours: int = 720
    ) -> tuple[str, Decimal]:
        """Encuentra el proveedor más económico"""
        try:
            cost_calculator = self._container.get('cost_calculator')
            resource_spec = ResourceSpec(cpu_cores, memory_gb, storage_gb)
            
            return cost_calculator.get_cheapest_provider(resource_spec, hours)
            
        except Exception as e:
            self._logger.error(f"Error encontrando proveedor más barato: {e}")
            raise
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas del sistema"""
        try:
            vm_repository = self._container.get('vm_repository')
            cloud_factory = self._container.get('cloud_provider_factory')
            
            stats = {
                'supported_providers': cloud_factory.get_supported_providers(),
                'total_vms': 0,
                'vms_by_provider': {},
                'vms_by_status': {}
            }
            
            if hasattr(vm_repository, 'get_statistics'):
                repo_stats = vm_repository.get_statistics()
                stats.update(repo_stats)
            
            return stats
            
        except Exception as e:
            self._logger.error(f"Error obteniendo estadísticas: {e}")
            raise
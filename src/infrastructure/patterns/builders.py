# src/infrastructure/patterns/builders.py
"""
Builder Pattern Implementation
"""

from typing import Dict, Any, List
from application.dtos.provision_request import ProvisionVMRequest
from domain.value_objects.resource_spec import ResourceSpec
from domain.exceptions.domain_exceptions import ValidationError

class VMConfigurationBuilder:
    """Builder para configuraciones complejas de VM"""
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reinicia el builder"""
        self._config = {}
        self._resource_spec = None
        self._provider = None
        self._instance_type = None
        self._region = None
        self._requested_by = 'system'
        self._security_groups = []
        self._tags = {}
        self._high_availability = False
        self._backup_enabled = False
        self._monitoring_enabled = True
        self._vm_name = None
        return self
    
    def set_provider(self, provider: str):
        """Establece el proveedor"""
        self._provider = provider
        return self
    
    def set_instance_type(self, instance_type: str):
        """Establece el tipo de instancia"""
        self._instance_type = instance_type
        self._config['instanceType'] = instance_type
        return self
    
    def set_region(self, region: str):
        """Establece la región"""
        self._region = region
        self._config['region'] = region
        return self
    
    def set_resources(self, cpu_cores: int, memory_gb: int, storage_gb: int):
        """Establece los recursos"""
        self._resource_spec = ResourceSpec(cpu_cores, memory_gb, storage_gb)
        return self
    
    def set_requested_by(self, requested_by: str):
        """Establece el usuario solicitante"""
        self._requested_by = requested_by
        return self
    
    def set_vm_name(self, name: str):
        """Establece el nombre de la VM"""
        self._vm_name = name
        return self
    
    def add_security_group(self, security_group: str):
        """Agrega un grupo de seguridad"""
        self._security_groups.append(security_group)
        return self
    
    def add_tag(self, key: str, value: str):
        """Agrega una etiqueta"""
        self._tags[key] = value
        return self
    
    def set_high_availability(self, enabled: bool = True):
        """Configura alta disponibilidad"""
        self._high_availability = enabled
        self._config['highAvailability'] = enabled
        return self
    
    def set_backup_enabled(self, enabled: bool = True):
        """Configura backup automático"""
        self._backup_enabled = enabled
        return self
    
    def set_monitoring_enabled(self, enabled: bool = True):
        """Configura monitoreo"""
        self._monitoring_enabled = enabled
        return self
    
    def with_aws_config(self, ami: str, vpc: str, subnet: str = None):
        """Configuración específica para AWS"""
        if self._provider and self._provider.lower() != 'aws':
            raise ValidationError("Provider debe ser AWS para usar configuración AWS")
        
        self._provider = 'aws'
        self._config.update({
            'ami': ami,
            'vpc': vpc
        })
        if subnet:
            self._config['subnet'] = subnet
        return self
    
    def with_azure_config(self, resource_group: str, image: str, virtual_network: str):
        """Configuración específica para Azure"""
        if self._provider and self._provider.lower() != 'azure':
            raise ValidationError("Provider debe ser Azure para usar configuración Azure")
        
        self._provider = 'azure'
        self._config.update({
            'resourceGroup': resource_group,
            'image': image,
            'virtualNetwork': virtual_network,
            'vmSize': self._instance_type
        })
        return self
    
    def with_gcp_config(self, project: str, boot_disk: str, zone: str = None):
        """Configuración específica para GCP"""
        if self._provider and self._provider.lower() not in ['gcp', 'google']:
            raise ValidationError("Provider debe ser GCP para usar configuración GCP")
        
        self._provider = 'gcp'
        self._config.update({
            'project': project,
            'bootDisk': boot_disk,
            'machineType': self._instance_type
        })
        if zone:
            self._config['zone'] = zone
            self._region = zone
        return self
    
    def build(self) -> ProvisionVMRequest:
        """Construye la configuración final"""
        # Validaciones
        if not self._provider:
            raise ValidationError("Proveedor es requerido")
        if not self._instance_type:
            raise ValidationError("Tipo de instancia es requerido")
        if not self._region:
            raise ValidationError("Región es requerida")
        if not self._resource_spec:
            raise ValidationError("Especificaciones de recursos son requeridas")
        
        # Configuración específica por proveedor
        if self._provider.lower() == 'aws':
            self._config['securityGroups'] = self._security_groups
        elif self._provider.lower() == 'azure':
            self._config['networkSecurityGroups'] = self._security_groups
        elif self._provider.lower() in ['gcp', 'google']:
            self._config['firewallRules'] = self._security_groups
        
        # Agregar tags
        self._config['tags'] = self._tags
        
        return ProvisionVMRequest(
            provider=self._provider,
            instance_type=self._instance_type,
            region=self._region,
            resource_spec=self._resource_spec,
            requested_by=self._requested_by,
            config=self._config,
            vm_name=self._vm_name,
            tags=self._tags,
            high_availability=self._high_availability,
            backup_enabled=self._backup_enabled,
            monitoring_enabled=self._monitoring_enabled
        )

class VMConfigurationDirector:
    """Director para construcción de configuraciones predefinidas"""
    
    def __init__(self, builder: VMConfigurationBuilder):
        self._builder = builder
    
    def build_development_vm(self, provider: str, requested_by: str) -> ProvisionVMRequest:
        """Construye VM para desarrollo"""
        return (self._builder
                .reset()
                .set_provider(provider)
                .set_instance_type('t2.micro' if provider == 'aws' else 'Standard_B1s')
                .set_region('us-east-1' if provider == 'aws' else 'eastus')
                .set_resources(cpu_cores=1, memory_gb=1, storage_gb=20)
                .set_requested_by(requested_by)
                .add_tag('Environment', 'development')
                .add_tag('Purpose', 'testing')
                .set_backup_enabled(False)
                .build())
    
    def build_production_vm(self, provider: str, requested_by: str) -> ProvisionVMRequest:
        """Construye VM para producción"""
        return (self._builder
                .reset()
                .set_provider(provider)
                .set_instance_type('t3.medium' if provider == 'aws' else 'Standard_D2s_v3')
                .set_region('us-east-1' if provider == 'aws' else 'eastus')
                .set_resources(cpu_cores=4, memory_gb=8, storage_gb=100)
                .set_requested_by(requested_by)
                .add_tag('Environment', 'production')
                .add_tag('Criticality', 'high')
                .set_high_availability(True)
                .set_backup_enabled(True)
                .set_monitoring_enabled(True)
                .build())

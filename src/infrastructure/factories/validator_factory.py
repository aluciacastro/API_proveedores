import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Type, List
from domain.exceptions.domain_exceptions import ValidationError

class ParameterValidator(ABC):
    """Estrategia base para validación de parámetros"""
    
    @abstractmethod
    def validate(self, parameters: Dict[str, Any]) -> None:
        """Valida parámetros específicos del proveedor"""
        pass
    
    @abstractmethod
    def get_required_fields(self) -> List[str]:
        """Obtiene lista de campos requeridos"""
        pass
    
    @abstractmethod
    def get_optional_fields(self) -> List[str]:
        """Obtiene lista de campos opcionales"""
        pass

class AWSParameterValidator(ParameterValidator):
    """Validador específico para parámetros de AWS"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        
        # Valores válidos para AWS
        self._valid_instance_types = [
            't2.micro', 't2.small', 't2.medium', 't2.large',
            't3.micro', 't3.small', 't3.medium', 't3.large',
            'm5.large', 'm5.xlarge', 'm5.2xlarge',
            'c5.large', 'c5.xlarge', 'c5.2xlarge',
            'r5.large', 'r5.xlarge', 'r5.2xlarge'
        ]
        
        self._valid_regions = [
            'us-east-1', 'us-east-2', 'us-west-1', 'us-west-2',
            'eu-west-1', 'eu-west-2', 'eu-central-1',
            'ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1'
        ]
    
    def validate(self, parameters: Dict[str, Any]) -> None:
        """Valida parámetros específicos de AWS"""
        # Validar campos requeridos
        required_fields = self.get_required_fields()
        for field in required_fields:
            if field not in parameters:
                raise ValidationError(f"Campo requerido faltante para AWS: {field}")
            
            if not parameters[field]:
                raise ValidationError(f"Campo '{field}' no puede estar vacío para AWS")
        
        # Validaciones específicas
        self._validate_instance_type(parameters.get('instanceType'))
        self._validate_region(parameters.get('region'))
        self._validate_ami(parameters.get('ami'))
        self._validate_vpc(parameters.get('vpc'))
        
        # Validaciones adicionales
        self._validate_security_groups(parameters.get('securityGroups', []))
        self._validate_subnet(parameters.get('subnet'))
        
        self._logger.debug("Validación AWS completada exitosamente")
    
    def get_required_fields(self) -> List[str]:
        """Campos requeridos para AWS"""
        return ['instanceType', 'region', 'ami', 'vpc']
    
    def get_optional_fields(self) -> List[str]:
        """Campos opcionales para AWS"""
        return ['securityGroups', 'subnet', 'keyPair', 'userData', 'tags']
    
    def _validate_instance_type(self, instance_type: str) -> None:
        """Valida el tipo de instancia AWS"""
        if instance_type not in self._valid_instance_types:
            raise ValidationError(
                f"Tipo de instancia AWS inválido: {instance_type}. "
                f"Tipos válidos: {', '.join(self._valid_instance_types[:5])}..."
            )
    
    def _validate_region(self, region: str) -> None:
        """Valida la región AWS"""
        if region not in self._valid_regions:
            raise ValidationError(
                f"Región AWS inválida: {region}. "
                f"Regiones válidas: {', '.join(self._valid_regions[:5])}..."
            )
    
    def _validate_ami(self, ami: str) -> None:
        """Valida el AMI ID"""
        if not ami.startswith('ami-') or len(ami) < 12:
            raise ValidationError(f"AMI ID inválido: {ami}. Debe empezar con 'ami-'")
    
    def _validate_vpc(self, vpc: str) -> None:
        """Valida el VPC ID"""
        if not vpc.startswith('vpc-') or len(vpc) < 12:
            raise ValidationError(f"VPC ID inválido: {vpc}. Debe empezar con 'vpc-'")
    
    def _validate_security_groups(self, security_groups: List[str]) -> None:
        """Valida los grupos de seguridad"""
        if security_groups:
            for sg in security_groups:
                if not sg.startswith('sg-') or len(sg) < 11:
                    raise ValidationError(f"Security Group inválido: {sg}. Debe empezar con 'sg-'")
    
    def _validate_subnet(self, subnet: str) -> None:
        """Valida el subnet ID"""
        if subnet and (not subnet.startswith('subnet-') or len(subnet) < 15):
            raise ValidationError(f"Subnet ID inválido: {subnet}. Debe empezar con 'subnet-'")

class AzureParameterValidator(ParameterValidator):
    """Validador específico para parámetros de Azure"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        
        self._valid_vm_sizes = [
            'Standard_B1s', 'Standard_B1ms', 'Standard_B2s',
            'Standard_D2s_v3', 'Standard_D4s_v3', 'Standard_D8s_v3',
            'Standard_E2s_v3', 'Standard_E4s_v3', 'Standard_E8s_v3'
        ]
        
        self._valid_regions = [
            'eastus', 'eastus2', 'westus', 'westus2',
            'westeurope', 'northeurope', 'southeastasia'
        ]
    
    def validate(self, parameters: Dict[str, Any]) -> None:
        """Valida parámetros específicos de Azure"""
        required_fields = self.get_required_fields()
        for field in required_fields:
            if field not in parameters:
                raise ValidationError(f"Campo requerido faltante para Azure: {field}")
        
        self._validate_vm_size(parameters.get('vmSize'))
        self._validate_resource_group(parameters.get('resourceGroup'))
        self._validate_image(parameters.get('image'))
        self._validate_virtual_network(parameters.get('virtualNetwork'))
        
        self._logger.debug("Validación Azure completada exitosamente")
    
    def get_required_fields(self) -> List[str]:
        return ['vmSize', 'resourceGroup', 'image', 'virtualNetwork']
    
    def get_optional_fields(self) -> List[str]:
        return ['location', 'subnet', 'publicIP', 'nsg', 'tags']
    
    def _validate_vm_size(self, vm_size: str) -> None:
        """Valida el tamaño de VM Azure"""
        if vm_size not in self._valid_vm_sizes:
            raise ValidationError(f"Tamaño de VM Azure inválido: {vm_size}")
    
    def _validate_resource_group(self, resource_group: str) -> None:
        """Valida el resource group"""
        if len(resource_group) < 1 or len(resource_group) > 90:
            raise ValidationError("Resource group debe tener entre 1 y 90 caracteres")
    
    def _validate_image(self, image: str) -> None:
        """Valida la imagen"""
        valid_images = ['Ubuntu-18.04', 'Ubuntu-20.04', 'Windows-2019', 'Windows-2022']
        if image not in valid_images:
            raise ValidationError(f"Imagen Azure inválida: {image}")
    
    def _validate_virtual_network(self, vnet: str) -> None:
        """Valida la red virtual"""
        if len(vnet) < 2 or len(vnet) > 64:
            raise ValidationError("Virtual Network debe tener entre 2 y 64 caracteres")

class GCPParameterValidator(ParameterValidator):
    """Validador específico para parámetros de Google Cloud Platform"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        
        self._valid_machine_types = [
            'f1-micro', 'g1-small',
            'n1-standard-1', 'n1-standard-2', 'n1-standard-4',
            'n2-standard-2', 'n2-standard-4', 'n2-standard-8',
            'e2-micro', 'e2-small', 'e2-medium'
        ]
        
        self._valid_zones = [
            'us-central1-a', 'us-central1-b', 'us-central1-c',
            'us-west1-a', 'us-west1-b', 'us-west1-c',
            'europe-west1-a', 'europe-west1-b', 'europe-west1-c'
        ]
    
    def validate(self, parameters: Dict[str, Any]) -> None:
        """Valida parámetros específicos de GCP"""
        required_fields = self.get_required_fields()
        for field in required_fields:
            if field not in parameters:
                raise ValidationError(f"Campo requerido faltante para GCP: {field}")
        
        self._validate_machine_type(parameters.get('machineType'))
        self._validate_zone(parameters.get('zone'))
        self._validate_boot_disk(parameters.get('bootDisk'))
        self._validate_project(parameters.get('project'))
        
        self._logger.debug("Validación GCP completada exitosamente")
    
    def get_required_fields(self) -> List[str]:
        return ['machineType', 'zone', 'bootDisk', 'project']
    
    def get_optional_fields(self) -> List[str]:
        return ['network', 'subnet', 'serviceAccount', 'labels', 'metadata']
    
    def _validate_machine_type(self, machine_type: str) -> None:
        """Valida el tipo de máquina GCP"""
        if machine_type not in self._valid_machine_types:
            raise ValidationError(f"Tipo de máquina GCP inválido: {machine_type}")
    
    def _validate_zone(self, zone: str) -> None:
        """Valida la zona GCP"""
        if zone not in self._valid_zones:
            raise ValidationError(f"Zona GCP inválida: {zone}")
    
    def _validate_boot_disk(self, boot_disk: str) -> None:
        """Valida el disco de arranque"""
        valid_disks = ['ubuntu-1804-lts', 'ubuntu-2004-lts', 'debian-10', 'centos-7']
        if boot_disk not in valid_disks:
            raise ValidationError(f"Disco de arranque GCP inválido: {boot_disk}")
    
    def _validate_project(self, project: str) -> None:
        """Valida el proyecto GCP"""
        if len(project) < 6 or len(project) > 30:
            raise ValidationError("Proyecto GCP debe tener entre 6 y 30 caracteres")

class OnPremiseParameterValidator(ParameterValidator):
    """Validador específico para parámetros On-Premise"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        
        self._valid_datacenters = ['DC-East', 'DC-West', 'DC-Europe', 'DC-Asia']
        self._valid_networks = ['VLAN-100', 'VLAN-200', 'VLAN-300', 'DMZ-NET']
    
    def validate(self, parameters: Dict[str, Any]) -> None:
        """Valida parámetros específicos On-Premise"""
        required_fields = self.get_required_fields()
        for field in required_fields:
            if field not in parameters:
                raise ValidationError(f"Campo requerido faltante para OnPremise: {field}")
        
        self._validate_resources(parameters)
        self._validate_datacenter(parameters.get('datacenter'))
        self._validate_network(parameters.get('network'))
        
        self._logger.debug("Validación OnPremise completada exitosamente")
    
    def get_required_fields(self) -> List[str]:
        return ['cpuCores', 'ramGB', 'diskGB', 'datacenter', 'network']
    
    def get_optional_fields(self) -> List[str]:
        return ['hypervisor', 'template', 'vlan', 'storage_pool']
    
    def _validate_resources(self, parameters: Dict[str, Any]) -> None:
        """Valida los recursos de hardware"""
        cpu_cores = parameters.get('cpuCores')
        ram_gb = parameters.get('ramGB')
        disk_gb = parameters.get('diskGB')
        
        if not isinstance(cpu_cores, int) or cpu_cores < 1 or cpu_cores > 64:
            raise ValidationError("CPU cores debe ser un entero entre 1 y 64")
        
        if not isinstance(ram_gb, int) or ram_gb < 1 or ram_gb > 512:
            raise ValidationError("RAM debe ser un entero entre 1 y 512 GB")
        
        if not isinstance(disk_gb, int) or disk_gb < 10 or disk_gb > 2000:
            raise ValidationError("Disco debe ser un entero entre 10 y 2000 GB")
    
    def _validate_datacenter(self, datacenter: str) -> None:
        """Valida el datacenter"""
        if datacenter not in self._valid_datacenters:
            raise ValidationError(f"Datacenter inválido: {datacenter}")
    
    def _validate_network(self, network: str) -> None:
        """Valida la red"""
        if network not in self._valid_networks:
            raise ValidationError(f"Red inválida: {network}")

class ValidatorFactory:
    """
    Factory para crear validadores específicos por proveedor
    Implementa Factory Method Pattern + Strategy Pattern
    """
    
    def __init__(self):
        self._validators: Dict[str, Type[ParameterValidator]] = {}
        self._logger = logging.getLogger(self.__class__.__name__)
        self._setup_default_validators()
    
    def _setup_default_validators(self):
        """Configura los validadores por defecto"""
        self.register_validator('aws', AWSParameterValidator)
        self.register_validator('azure', AzureParameterValidator)
        self.register_validator('gcp', GCPParameterValidator)
        self.register_validator('google', GCPParameterValidator)  # Alias
        self.register_validator('onpremise', OnPremiseParameterValidator)
        self.register_validator('on-premise', OnPremiseParameterValidator)  # Alias
        
        self._logger.info(f"ValidatorFactory configurada con {len(self._validators)} validadores")
    
    def create_validator(self, provider_type: str) -> ParameterValidator:
        """
        Factory Method - Crea un validador específico del proveedor
        
        Args:
            provider_type: Tipo de proveedor (aws, azure, gcp, onpremise)
            
        Returns:
            ParameterValidator: Instancia del validador
            
        Raises:
            ValueError: Si el proveedor no está soportado
        """
        provider_key = provider_type.lower().strip()
        
        if provider_key not in self._validators:
            available = ', '.join(self._validators.keys())
            raise ValueError(
                f"Validador para '{provider_type}' no encontrado. "
                f"Validadores disponibles: {available}"
            )
        
        validator_class = self._validators[provider_key]
        validator_instance = validator_class()
        
        self._logger.debug(f"Validador {provider_type} creado exitosamente")
        return validator_instance
    
    def register_validator(
        self, 
        provider_name: str, 
        validator_class: Type[ParameterValidator]
    ) -> None:
        """
        Registra un nuevo validador dinámicamente
        
        Args:
            provider_name: Nombre del proveedor
            validator_class: Clase del validador
        """
        provider_key = provider_name.lower().strip()
        self._validators[provider_key] = validator_class
        self._logger.info(f"Validador '{provider_name}' registrado")
    
    def get_supported_providers(self) -> List[str]:
        """Obtiene la lista de proveedores con validadores"""
        # Filtrar aliases para evitar duplicados
        unique_providers = set()
        aliases = {'google': 'gcp', 'on-premise': 'onpremise'}
        
        for provider in self._validators.keys():
            if provider in aliases:
                unique_providers.add(aliases[provider])
            else:
                unique_providers.add(provider)
        
        return sorted(list(unique_providers))
    
    def validate_parameters(self, provider: str, parameters: Dict[str, Any]) -> None:
        """
        Conveniencia para validar parámetros directamente
        
        Args:
            provider: Nombre del proveedor
            parameters: Parámetros a validar
            
        Raises:
            ValidationError: Si los parámetros no son válidos
        """
        validator = self.create_validator(provider)
        validator.validate(parameters)
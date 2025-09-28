# src/application/dtos/provision_request.py
"""
DTOs for VM Provisioning Requests
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
from domain.value_objects.resource_spec import ResourceSpec

@dataclass(frozen=True)
class ProvisionVMRequest:
    """DTO para solicitud de aprovisionamiento de VM"""
    provider: str
    instance_type: str
    region: str
    resource_spec: ResourceSpec
    requested_by: str
    config: Dict[str, Any]
    vm_name: Optional[str] = None
    tags: Optional[Dict[str, str]] = None
    high_availability: bool = False
    backup_enabled: bool = False
    monitoring_enabled: bool = True
    
    def __post_init__(self):
        # Validaciones básicas
        if not self.provider:
            raise ValueError("Proveedor es requerido")
        if not self.instance_type:
            raise ValueError("Tipo de instancia es requerido")
        if not self.region:
            raise ValueError("Región es requerida")
        if not self.requested_by:
            raise ValueError("Usuario solicitante es requerido")
        if not self.config:
            raise ValueError("Configuración es requerida")

@dataclass(frozen=True)
class TerminateVMRequest:
    """DTO para solicitud de terminación de VM"""
    vm_id: str
    requested_by: str
    reason: str = "User requested termination"
    force: bool = False

@dataclass(frozen=True)
class ScaleVMRequest:
    """DTO para solicitud de escalamiento de VM"""
    vm_id: str
    new_resource_spec: ResourceSpec
    requested_by: str
    apply_immediately: bool = False

@dataclass(frozen=True)
class GetVMStatusRequest:
    """DTO para consulta de estado de VM"""
    vm_id: str
    include_metadata: bool = False
    include_cost_details: bool = False

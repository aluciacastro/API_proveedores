# src/infrastructure/patterns/validators.py
"""
Chain of Responsibility Pattern - Validation Chain
"""

from abc import ABC, abstractmethod
from typing import Optional
from decimal import Decimal

from application.dtos.provision_request import ProvisionVMRequest
from domain.services.cost_calculator import CostCalculatorService
from domain.exceptions.domain_exceptions import ValidationError, CostLimitExceededError

class ValidationHandler(ABC):
    """Handler base para validaciones"""
    
    def __init__(self, next_handler: Optional['ValidationHandler'] = None):
        self._next_handler = next_handler
    
    def handle(self, request: ProvisionVMRequest) -> None:
        """Maneja la validación"""
        self._validate(request)
        if self._next_handler:
            self._next_handler.handle(request)
    
    @abstractmethod
    def _validate(self, request: ProvisionVMRequest) -> None:
        """Implementa la validación específica"""
        pass

class ResourceLimitValidationHandler(ValidationHandler):
    """Validador de límites de recursos"""
    
    def _validate(self, request: ProvisionVMRequest) -> None:
        spec = request.resource_spec
        
        # Límites máximos
        if spec.cpu_cores > 64:
            raise ValidationError("Máximo 64 CPU cores permitidos")
        if spec.memory_gb > 256:
            raise ValidationError("Máximo 256 GB de memoria permitidos")
        if spec.storage_gb > 1000:
            raise ValidationError("Máximo 1000 GB de almacenamiento permitidos")
        
        # Límites mínimos
        if spec.cpu_cores < 1:
            raise ValidationError("Mínimo 1 CPU core requerido")
        if spec.memory_gb < 1:
            raise ValidationError("Mínimo 1 GB de memoria requerido")
        if spec.storage_gb < 10:
            raise ValidationError("Mínimo 10 GB de almacenamiento requerido")

class CostLimitValidationHandler(ValidationHandler):
    """Validador de límites de costo"""
    
    def __init__(self, cost_calculator: CostCalculatorService, max_cost: Decimal, next_handler=None):
        super().__init__(next_handler)
        self._cost_calculator = cost_calculator
        self._max_cost = max_cost
    
    def _validate(self, request: ProvisionVMRequest) -> None:
        estimated_cost = self._cost_calculator.calculate_estimated_cost(
            request.provider, 
            request.resource_spec,
            24  # 24 horas
        )
        
        if estimated_cost.amount > self._max_cost:
            raise CostLimitExceededError(str(estimated_cost.amount), str(self._max_cost))

class SecurityValidationHandler(ValidationHandler):
    """Validador de políticas de seguridad"""
    
    def _validate(self, request: ProvisionVMRequest) -> None:
        # Validar región permitida
        allowed_regions = {
            'aws': ['us-east-1', 'us-west-2', 'eu-west-1'],
            'azure': ['eastus', 'westus2', 'westeurope'],
            'gcp': ['us-central1-a', 'us-west1-b', 'europe-west1-c']
        }
        
        provider_regions = allowed_regions.get(request.provider.lower(), [])
        if provider_regions and request.region not in provider_regions:
            raise ValidationError(f"Región {request.region} no permitida para {request.provider}")
        
        # Validar usuario autorizado
        if not request.requested_by or '@' not in request.requested_by:
            raise ValidationError("Usuario solicitante debe ser un email válido")

class QuotaValidationHandler(ValidationHandler):
    """Validador de cuotas por usuario"""
    
    def __init__(self, vm_repository, max_vms_per_user: int = 10, next_handler=None):
        super().__init__(next_handler)
        self._vm_repository = vm_repository
        self._max_vms_per_user = max_vms_per_user
    
    def _validate(self, request: ProvisionVMRequest) -> None:
        # Contar VMs existentes del usuario
        user_vms = self._vm_repository.find_by_requested_by(request.requested_by)
        active_vms = [vm for vm in user_vms if vm.status.value != 'TERMINATED']
        
        if len(active_vms) >= self._max_vms_per_user:
            raise ValidationError(
                f"Usuario {request.requested_by} ha alcanzado el límite de {self._max_vms_per_user} VMs"
            )

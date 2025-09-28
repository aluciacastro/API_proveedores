# src/domain/events/vm_events.py
"""
Virtual Machine Domain Events
"""

from dataclasses import dataclass
from typing import Optional
from .base import DomainEvent
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus
from domain.value_objects.money import Money

@dataclass(frozen=True)
class VMProvisioningStarted(DomainEvent):
    """Evento: Aprovisionamiento de VM iniciado"""
    vm_id: VMId
    provider: str
    requested_by: str
    attempt_number: int = 1

@dataclass(frozen=True)
class VMProvisioningCompleted(DomainEvent):
    """Evento: Aprovisionamiento de VM completado exitosamente"""
    vm_id: VMId
    provider: str
    actual_cost: Money
    provider_vm_id: str

@dataclass(frozen=True)
class VMProvisioningFailed(DomainEvent):
    """Evento: Aprovisionamiento de VM falló"""
    vm_id: VMId
    provider: str
    reason: str
    error_code: Optional[str] = None
    attempt_number: int = 1

@dataclass(frozen=True)
class VMStatusChanged(DomainEvent):
    """Evento: Estado de VM cambió"""
    vm_id: VMId
    old_status: VMStatus
    new_status: VMStatus

@dataclass(frozen=True)
class VMTerminated(DomainEvent):
    """Evento: VM terminada"""
    vm_id: VMId
    provider: str
    reason: str
    final_cost: Money

@dataclass(frozen=True)
class VMCostCalculated(DomainEvent):
    """Evento: Costo de VM calculado"""
    vm_id: VMId
    provider: str
    estimated_cost: Money
    calculation_method: str

@dataclass(frozen=True)
class VMBackupCreated(DomainEvent):
    """Evento: Backup de VM creado"""
    vm_id: VMId
    backup_id: str
    backup_size_gb: float

@dataclass(frozen=True)
class VMScalingRequested(DomainEvent):
    """Evento: Escalamiento de VM solicitado"""
    vm_id: VMId
    current_spec: str
    target_spec: str
    requested_by: str
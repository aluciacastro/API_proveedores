# src/application/dtos/provision_response.py
"""
DTOs for VM Provisioning Responses
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal

@dataclass(frozen=True)
class ProvisionVMResponse:
    """DTO para respuesta de aprovisionamiento de VM"""
    vm_id: str
    status: str
    provider: str
    estimated_cost: Decimal
    estimated_completion_time: datetime
    provider_vm_id: Optional[str] = None
    region: str = ""
    instance_type: str = ""
    
@dataclass(frozen=True)
class VMStatusResponse:
    """DTO para respuesta de estado de VM"""
    vm_id: str
    name: str
    status: str
    provider: str
    created_at: datetime
    updated_at: datetime
    resource_spec: Dict[str, Any]
    estimated_cost: Optional[Decimal] = None
    actual_cost: Optional[Decimal] = None
    metadata: Optional[Dict[str, Any]] = None
    cost_details: Optional[Dict[str, Any]] = None

@dataclass(frozen=True)
class TerminateVMResponse:
    """DTO para respuesta de terminación de VM"""
    vm_id: str
    status: str
    terminated_at: datetime
    final_cost: Optional[Decimal] = None
    success: bool = True
    message: str = "VM terminated successfully"

@dataclass(frozen=True)
class CostEstimationResponse:
    """DTO para respuesta de estimación de costos"""
    provider: str
    estimated_cost: Decimal
    currency: str
    period_hours: int
    resource_spec: Dict[str, Any]
    breakdown: Dict[str, Decimal]
    discounts_applied: Dict[str, Decimal]

@dataclass(frozen=True)
class ProviderComparisonResponse:
    """DTO para comparación entre proveedores"""
    resource_spec: Dict[str, Any]
    period_hours: int
    provider_costs: Dict[str, Decimal]
    cheapest_provider: str
    most_expensive_provider: str
    max_savings_percentage: Decimal
    recommendations: list[str]
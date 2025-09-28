"""
Unit tests for Virtual Machine entity
"""

import pytest
from datetime import datetime
from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus
from domain.value_objects.resource_spec import ResourceSpec
from domain.value_objects.money import Money
from domain.events.vm_events import VMProvisioningStarted, VMProvisioningCompleted
from domain.exceptions.domain_exceptions import ValidationError, InvalidStateTransitionError
from decimal import Decimal

class TestVirtualMachine:
    """Test cases for VirtualMachine entity"""
    
    def test_create_vm_successfully(self, sample_vm_id, sample_resource_spec, sample_cost):
        """Test successful VM creation"""
        vm = VirtualMachine(
            id=sample_vm_id,
            name="test-vm",
            provider="aws",
            resource_spec=sample_resource_spec,
            estimated_cost=sample_cost
        )
        
        assert vm.id == sample_vm_id
        assert vm.name == "test-vm"
        assert vm.provider == "aws"
        assert vm.status == VMStatus.PROVISIONING
        assert vm.resource_spec == sample_resource_spec
        assert vm.estimated_cost == sample_cost
        assert vm.actual_cost is None
        assert isinstance(vm.created_at, datetime)
    
    def test_vm_creation_validation(self, sample_vm_id, sample_resource_spec, sample_cost):
        """Test VM creation validation"""
        # Test empty name
        with pytest.raises(ValidationError, match="nombre de la VM es requerido"):
            VirtualMachine(
                id=sample_vm_id,
                name="",
                provider="aws",
                resource_spec=sample_resource_spec,
                estimated_cost=sample_cost
            )
        
        # Test invalid provider
        with pytest.raises(ValidationError, match="no está soportado"):
            VirtualMachine(
                id=sample_vm_id,
                name="test-vm",
                provider="invalid",
                resource_spec=sample_resource_spec,
                estimated_cost=sample_cost
            )
    
    def test_start_provisioning(self, sample_vm):
        """Test starting provisioning process"""
        sample_vm.start_provisioning("test@example.com")
        
        # Check events
        events = sample_vm.get_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], VMProvisioningStarted)
        assert events[0].vm_id == sample_vm.id
        assert events[0].requested_by == "test@example.com"
        assert events[0].attempt_number == 1
    
    def test_complete_provisioning(self, sample_vm, sample_cost):
        """Test completing provisioning"""
        sample_vm.complete_provisioning(sample_cost, "i-12345678")
        
        assert sample_vm.status == VMStatus.RUNNING
        assert sample_vm.actual_cost == sample_cost
        assert sample_vm.metadata['provider_vm_id'] == "i-12345678"
        
        # Check events
        events = sample_vm.get_domain_events()
        assert len(events) == 2  # VMProvisioningCompleted + VMStatusChanged
        assert any(isinstance(event, VMProvisioningCompleted) for event in events)
    
    def test_fail_provisioning(self, sample_vm):
        """Test failing provisioning"""
        sample_vm.fail_provisioning("Network error", "NET_001")
        
        assert sample_vm.status == VMStatus.ERROR
        assert sample_vm.metadata['error_reason'] == "Network error"
        assert sample_vm.metadata['error_code'] == "NET_001"
    
    def test_invalid_state_transitions(self, sample_vm):
        """Test invalid state transitions"""
        sample_vm._status = VMStatus.RUNNING
        
        # Cannot start provisioning from running state
        with pytest.raises(InvalidStateTransitionError):
            sample_vm.start_provisioning("test@example.com")
    
    def test_vm_termination(self, sample_vm):
        """Test VM termination"""
        # First move to running state
        sample_vm._status = VMStatus.RUNNING
        
        sample_vm.terminate("Test termination")
        
        assert sample_vm.status == VMStatus.TERMINATED
        assert sample_vm.metadata['termination_reason'] == "Test termination"
    
    def test_vm_business_methods(self, sample_vm):
        """Test business logic methods"""
        # Test can_be_modified
        assert sample_vm.can_be_modified() == True
        
        sample_vm._status = VMStatus.TERMINATED
        assert sample_vm.can_be_modified() == False
        
        # Test is_billable
        sample_vm._status = VMStatus.RUNNING
        assert sample_vm.is_billable() == True
        
        sample_vm._status = VMStatus.PROVISIONING
        assert sample_vm.is_billable() == False

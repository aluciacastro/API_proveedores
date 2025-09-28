"""
Unit tests for Value Objects
"""

import pytest
from decimal import Decimal
from domain.value_objects.vm_id import VMId
from domain.value_objects.money import Money
from domain.value_objects.resource_spec import ResourceSpec
from domain.value_objects.vm_status import VMStatus
from domain.exceptions.domain_exceptions import ValidationError

class TestVMId:
    """Test cases for VMId value object"""
    
    def test_valid_vm_id(self):
        """Test valid VM ID creation"""
        vm_id = VMId("aws-vm-12345")
        assert vm_id.value == "aws-vm-12345"
        assert str(vm_id) == "aws-vm-12345"
    
    def test_invalid_vm_id(self):
        """Test invalid VM ID validation"""
        with pytest.raises(ValidationError, match="no puede estar vacío"):
            VMId("")
        
        with pytest.raises(ValidationError, match="al menos 3 caracteres"):
            VMId("ab")
        
        with pytest.raises(ValidationError, match="caracteres inválidos"):
            VMId("vm@#$%")

class TestMoney:
    """Test cases for Money value object"""
    
    def test_valid_money(self):
        """Test valid money creation"""
        money = Money(Decimal("10.50"))
        assert money.amount == Decimal("10.50")
        assert money.currency == "USD"
        assert str(money) == "10.50 USD"
    
    def test_money_operations(self):
        """Test money arithmetic operations"""
        money1 = Money(Decimal("10.50"))
        money2 = Money(Decimal("5.25"))
        
        # Test addition
        result = money1.add(money2)
        assert result.amount == Decimal("15.75")
        assert result.currency == "USD"
        
        # Test multiplication
        result = money1.multiply(Decimal("2"))
        assert result.amount == Decimal("21.00")
    
    def test_money_validation(self):
        """Test money validation"""
        with pytest.raises(ValidationError, match="no puede ser negativo"):
            Money(Decimal("-10.00"))
        
        with pytest.raises(ValidationError, match="3 caracteres"):
            Money(Decimal("10.00"), "US")

class TestResourceSpec:
    """Test cases for ResourceSpec value object"""
    
    def test_valid_resource_spec(self):
        """Test valid resource specification"""
        spec = ResourceSpec(cpu_cores=4, memory_gb=8, storage_gb=100)
        assert spec.cpu_cores == 4
        assert spec.memory_gb == 8
        assert spec.storage_gb == 100
        assert spec.total_compute_units() == 10  # 4*2 + 8//4
        assert spec.is_high_performance() == True
    
    def test_resource_spec_validation(self):
        """Test resource specification validation"""
        with pytest.raises(ValidationError, match="CPU cores debe ser mayor a 0"):
            ResourceSpec(cpu_cores=0, memory_gb=4, storage_gb=50)
        
        with pytest.raises(ValidationError, match="Máximo 128 CPU cores"):
            ResourceSpec(cpu_cores=200, memory_gb=4, storage_gb=50)

class TestVMStatus:
    """Test cases for VMStatus enum"""
    
    def test_status_transitions(self):
        """Test valid status transitions"""
        # From PROVISIONING
        assert VMStatus.PROVISIONING.can_transition_to(VMStatus.RUNNING)
        assert VMStatus.PROVISIONING.can_transition_to(VMStatus.ERROR)
        assert VMStatus.PROVISIONING.can_transition_to(VMStatus.TERMINATED)
        assert not VMStatus.PROVISIONING.can_transition_to(VMStatus.STOPPED)
        
        # From RUNNING
        assert VMStatus.RUNNING.can_transition_to(VMStatus.STOPPED)
        assert VMStatus.RUNNING.can_transition_to(VMStatus.TERMINATED)
        assert not VMStatus.RUNNING.can_transition_to(VMStatus.PROVISIONING)
        
        # From TERMINATED (final state)
        assert not VMStatus.TERMINATED.can_transition_to(VMStatus.RUNNING)
        assert not VMStatus.TERMINATED.can_transition_to(VMStatus.STOPPED)

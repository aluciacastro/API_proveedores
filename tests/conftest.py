"""
Pytest configuration and fixtures
"""

import pytest
from datetime import datetime
from decimal import Decimal

from infrastructure.config.dependency_injection import DIContainer
from infrastructure.config.settings import Settings
from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus
from domain.value_objects.resource_spec import ResourceSpec
from domain.value_objects.money import Money

@pytest.fixture
def test_settings():
    """Test settings configuration"""
    settings = Settings()
    settings.environment = "testing"
    settings.database.url = "sqlite:///:memory:"
    settings.logging.level = "DEBUG"
    return settings

@pytest.fixture
def container(test_settings):
    """Dependency injection container for testing"""
    return DIContainer(test_settings)

@pytest.fixture
def vm_repository(container):
    """VM repository for testing"""
    return container.get('vm_repository')

@pytest.fixture
def cost_calculator(container):
    """Cost calculator service for testing"""
    return container.get('cost_calculator')

@pytest.fixture
def cloud_provider_factory(container):
    """Cloud provider factory for testing"""
    return container.get('cloud_provider_factory')

@pytest.fixture
def sample_vm_id():
    """Sample VM ID for testing"""
    return VMId("test-vm-12345")

@pytest.fixture
def sample_resource_spec():
    """Sample resource specification"""
    return ResourceSpec(cpu_cores=2, memory_gb=4, storage_gb=50)

@pytest.fixture
def sample_cost():
    """Sample cost for testing"""
    return Money(Decimal("10.50"))

@pytest.fixture
def sample_vm(sample_vm_id, sample_resource_spec, sample_cost):
    """Sample virtual machine for testing"""
    return VirtualMachine(
        id=sample_vm_id,
        name="test-vm",
        provider="aws",
        resource_spec=sample_resource_spec,
        estimated_cost=sample_cost,
        status=VMStatus.PROVISIONING
    )

@pytest.fixture
def provision_request_data():
    """Sample provision request data"""
    return {
        "instanceType": "t2.micro",
        "region": "us-east-1",
        "ami": "ami-12345678",
        "vpc": "vpc-12345678",
        "cpuCores": 2,
        "memoryGB": 4,
        "storageGB": 50,
        "requestedBy": "test@example.com"
    }

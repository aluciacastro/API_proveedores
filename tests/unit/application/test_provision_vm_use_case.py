"""
Unit tests for Provision VM Use Case
"""

import pytest
from unittest.mock import Mock, patch
from decimal import Decimal

from application.use_cases.provision_vm import ProvisionVMUseCase
from application.dtos.provision_request import ProvisionVMRequest
from domain.value_objects.resource_spec import ResourceSpec
from domain.value_objects.money import Money
from domain.exceptions.domain_exceptions import ValidationError, CostLimitExceededError

class TestProvisionVMUseCase:
    """Test cases for ProvisionVMUseCase"""
    
    @pytest.fixture
    def mock_dependencies(self):
        """Mock dependencies for use case"""
        return {
            'vm_repository': Mock(),
            'provider_factory': Mock(),
            'cost_calculator': Mock(),
            'event_publisher': Mock(),
            'notification_service': Mock(),
            'audit_service': Mock(),
            'metrics_service': Mock()
        }
    
    @pytest.fixture
    def use_case(self, mock_dependencies):
        """Provision VM use case with mocked dependencies"""
        return ProvisionVMUseCase(
            vm_repository=mock_dependencies['vm_repository'],
            provider_gateway_factory=mock_dependencies['provider_factory'],
            cost_calculator=mock_dependencies['cost_calculator'],
            event_publisher=mock_dependencies['event_publisher'],
            notification_service=mock_dependencies['notification_service'],
            audit_service=mock_dependencies['audit_service'],
            metrics_service=mock_dependencies['metrics_service'],
            max_cost_limit=1000.0
        )
    
    @pytest.fixture
    def valid_request(self):
        """Valid provision request"""
        return ProvisionVMRequest(
            provider="aws",
            instance_type="t2.micro",
            region="us-east-1",
            resource_spec=ResourceSpec(cpu_cores=1, memory_gb=1, storage_gb=20),
            requested_by="test@example.com",
            config={
                "instanceType": "t2.micro",
                "region": "us-east-1",
                "ami": "ami-12345678",
                "vpc": "vpc-12345678"
            }
        )
    
    def test_successful_provisioning(self, use_case, valid_request, mock_dependencies):
        """Test successful VM provisioning"""
        # Setup mocks
        estimated_cost = Money(Decimal("5.00"))
        mock_dependencies['cost_calculator'].calculate_estimated_cost.return_value = estimated_cost
        
        mock_provider = Mock()
        mock_provider.provision_vm.return_value = "i-12345678"
        mock_dependencies['provider_factory'].create_provider.return_value = mock_provider
        
        # Execute use case
        response = use_case.execute(valid_request)
        
        # Assertions
        assert response.vm_id.startswith("aws-")
        assert response.status == "RUNNING"
        assert response.provider == "aws"
        assert response.estimated_cost == Decimal("5.00")
        
        # Verify interactions
        mock_dependencies['vm_repository'].save.assert_called()
        mock_dependencies['event_publisher'].publish.assert_called()
        mock_dependencies['notification_service'].send_notification.assert_called()
    
    def test_cost_limit_exceeded(self, use_case, valid_request, mock_dependencies):
        """Test cost limit exceeded error"""
        # Setup mock to return high cost
        high_cost = Money(Decimal("2000.00"))
        mock_dependencies['cost_calculator'].calculate_estimated_cost.return_value = high_cost
        
        # Execute and verify exception
        with pytest.raises(CostLimitExceededError):
            use_case.execute(valid_request)
    
    def test_invalid_request_validation(self, use_case, mock_dependencies):
        """Test request validation"""
        invalid_request = ProvisionVMRequest(
            provider="",  # Invalid empty provider
            instance_type="t2.micro",
            region="us-east-1",
            resource_spec=ResourceSpec(cpu_cores=1, memory_gb=1, storage_gb=20),
            requested_by="test@example.com",
            config={}
        )
        
        with pytest.raises(ValidationError, match="Proveedor es requerido"):
            use_case.execute(invalid_request)
    
    def test_provider_error_handling(self, use_case, valid_request, mock_dependencies):
        """Test provider error handling"""
        # Setup mocks
        estimated_cost = Money(Decimal("5.00"))
        mock_dependencies['cost_calculator'].calculate_estimated_cost.return_value = estimated_cost
        
        mock_provider = Mock()
        mock_provider.provision_vm.side_effect = Exception("Provider unavailable")
        mock_dependencies['provider_factory'].create_provider.return_value = mock_provider
        
        # Execute and verify error handling
        with pytest.raises(Exception):
            use_case.execute(valid_request)
        
        # Verify error notification was sent
        mock_dependencies['notification_service'].send_notification.assert_called()

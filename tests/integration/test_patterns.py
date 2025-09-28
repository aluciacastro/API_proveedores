"""
Integration tests for design patterns
"""

import pytest
from infrastructure.patterns.builders import VMConfigurationBuilder, VMConfigurationDirector
from infrastructure.patterns.commands import ProvisionVMCommand, CommandInvoker
from infrastructure.patterns.validators import (
    ResourceLimitValidationHandler,
    CostLimitValidationHandler,
    SecurityValidationHandler
)
from application.dtos.provision_request import ProvisionVMRequest
from domain.value_objects.resource_spec import ResourceSpec
from domain.exceptions.domain_exceptions import ValidationError
from decimal import Decimal

class TestDesignPatterns:
    """Integration tests for design patterns implementation"""
    
    def test_builder_pattern(self):
        """Test Builder Pattern implementation"""
        builder = VMConfigurationBuilder()
        
        # Build AWS configuration
        request = (builder
                  .reset()
                  .set_provider("aws")
                  .set_instance_type("t2.micro")
                  .set_region("us-east-1")
                  .set_resources(cpu_cores=1, memory_gb=1, storage_gb=20)
                  .set_requested_by("test@example.com")
                  .with_aws_config("ami-12345", "vpc-12345")
                  .add_tag("Environment", "test")
                  .set_high_availability(True)
                  .build())
        
        assert isinstance(request, ProvisionVMRequest)
        assert request.provider == "aws"
        assert request.instance_type == "t2.micro"
        assert request.region == "us-east-1"
        assert request.config['ami'] == "ami-12345"
        assert request.tags['Environment'] == "test"
        assert request.high_availability == True
    
    def test_director_pattern(self):
        """Test Director Pattern with Builder"""
        builder = VMConfigurationBuilder()
        director = VMConfigurationDirector(builder)
        
        # Build development VM
        dev_request = director.build_development_vm("aws", "dev@example.com")
        
        assert dev_request.provider == "aws"
        assert dev_request.requested_by == "dev@example.com"
        assert dev_request.tags['Environment'] == "development"
        assert dev_request.backup_enabled == False
        
        # Build production VM
        prod_request = director.build_production_vm("aws", "prod@example.com")
        
        assert prod_request.provider == "aws"
        assert prod_request.requested_by == "prod@example.com"
        assert prod_request.tags['Environment'] == "production"
        assert prod_request.high_availability == True
        assert prod_request.backup_enabled == True
    
    def test_command_pattern(self, container):
        """Test Command Pattern implementation"""
        use_case = container.get('provision_vm_use_case')
        
        # Create request
        builder = VMConfigurationBuilder()
        request = (builder
                  .reset()
                  .set_provider("aws")
                  .set_instance_type("t2.micro")
                  .set_region("us-east-1")
                  .set_resources(cpu_cores=1, memory_gb=1, storage_gb=20)
                  .set_requested_by("test@example.com")
                  .with_aws_config("ami-12345", "vpc-12345")
                  .build())
        
        # Create and execute command
        command = ProvisionVMCommand(use_case, request)
        invoker = CommandInvoker()
        
        result = invoker.execute_command(command)
        
        assert result is not None
        assert command.result == result
        assert len(invoker.get_command_history()) == 1
        
        # Test undo
        undo_result = invoker.undo_last_command()
        assert undo_result == True
        assert len(invoker.get_command_history()) == 0
    
    def test_chain_of_responsibility_pattern(self, container):
        """Test Chain of Responsibility for validation"""
        cost_calculator = container.get('cost_calculator')
        vm_repository = container.get('vm_repository')
        
        # Create validation chain
        security_handler = SecurityValidationHandler()
        cost_handler = CostLimitValidationHandler(cost_calculator, Decimal("50.0"), security_handler)
        resource_handler = ResourceLimitValidationHandler(cost_handler)
        
        # Valid request
        valid_request = ProvisionVMRequest(
            provider="aws",
            instance_type="t2.micro",
            region="us-east-1",
            resource_spec=ResourceSpec(cpu_cores=1, memory_gb=1, storage_gb=20),
            requested_by="test@example.com",
            config={"instanceType": "t2.micro", "region": "us-east-1", "ami": "ami-123", "vpc": "vpc-123"}
        )
        
        # Should pass validation
        resource_handler.handle(valid_request)
        
        # Invalid request - too much CPU
        invalid_request = ProvisionVMRequest(
            provider="aws",
            instance_type="t2.micro",
            region="us-east-1",
            resource_spec=ResourceSpec(cpu_cores=100, memory_gb=1, storage_gb=20),
            requested_by="test@example.com",
            config={"instanceType": "t2.micro", "region": "us-east-1", "ami": "ami-123", "vpc": "vpc-123"}
        )
        
        # Should fail validation
        with pytest.raises(ValidationError, match="Máximo 64 CPU cores"):
            resource_handler.handle(invalid_request)

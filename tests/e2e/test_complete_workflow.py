"""
End-to-end tests for complete workflows
"""

import pytest
from interfaces.facade.multicloud_facade import MultiCloudFacade

class TestCompleteWorkflow:
    """End-to-end tests for complete VM lifecycle"""
    
    @pytest.fixture
    def facade(self, container):
        """Multi-cloud facade for testing"""
        return MultiCloudFacade(container)
    
    def test_complete_vm_lifecycle(self, facade, container):
        """Test complete VM lifecycle from provision to terminate"""
        # 1. Provision VM
        vm_id = facade.provision_simple_vm(
            provider="aws",
            instance_type="t2.micro",
            region="us-east-1",
            requested_by="e2e-test@example.com"
        )
        
        assert vm_id is not None
        assert vm_id.startswith("aws-")
        
        # 2. Check VM status
        get_status_use_case = container.get('get_vm_status_use_case')
        from application.dtos.provision_request import GetVMStatusRequest
        
        status_request = GetVMStatusRequest(vm_id=vm_id, include_metadata=True)
        status_response = get_status_use_case.execute(status_request)
        
        assert status_response.vm_id == vm_id
        assert status_response.status == "RUNNING"
        assert status_response.provider == "aws"
        
        # 3. Terminate VM
        terminate_use_case = container.get('terminate_vm_use_case')
        from application.dtos.provision_request import TerminateVMRequest
        
        terminate_request = TerminateVMRequest(
            vm_id=vm_id,
            requested_by="e2e-test@example.com",
            reason="E2E test completion"
        )
        
        terminate_response = terminate_use_case.execute(terminate_request)
        
        assert terminate_response.vm_id == vm_id
        assert terminate_response.status == "TERMINATED"
        assert terminate_response.success == True
    
    def test_cost_comparison_workflow(self, facade):
        """Test cost comparison workflow"""
        # Compare costs across providers
        costs = facade.compare_providers(
            cpu_cores=2,
            memory_gb=4,
            storage_gb=50,
            hours=24
        )
        
        assert len(costs) > 0
        assert all(cost > 0 for cost in costs.values())
        
        # Find cheapest provider
        cheapest_provider, cheapest_cost = facade.get_cheapest_provider(
            cpu_cores=2,
            memory_gb=4,
            storage_gb=50,
            hours=24
        )
        
        assert cheapest_provider in costs
        assert cheapest_cost == costs[cheapest_provider]
        assert cheapest_cost == min(costs.values())
    
    def test_multi_provider_provisioning(self, facade):
        """Test provisioning across multiple providers"""
        providers = ["aws", "azure", "gcp"]
        vm_ids = []
        
        # Provision VMs in different providers
        for provider in providers:
            try:
                vm_id = facade.provision_simple_vm(
                    provider=provider,
                    instance_type="t2.micro",
                    requested_by="multi-test@example.com"
                )
                vm_ids.append(vm_id)
            except Exception as e:
                # Some providers might not be fully configured in tests
                pytest.skip(f"Provider {provider} not available: {e}")
        
        # Verify different providers were used
        provider_prefixes = [vm_id.split('-')[0] for vm_id in vm_ids]
        assert len(set(provider_prefixes)) == len(vm_ids)  # All different providers
    
    def test_system_statistics_workflow(self, facade):
        """Test system statistics workflow"""
        # Provision some VMs first
        vm_ids = []
        for i in range(3):
            vm_id = facade.provision_simple_vm(
                provider="aws",
                instance_type="t2.micro",
                requested_by=f"stats-test-{i}@example.com"
            )
            vm_ids.append(vm_id)
        
        # Get system statistics
        stats = facade.get_system_statistics()
        
        assert stats['total_vms'] >= 3
        assert 'aws' in stats['vms_by_provider']
        assert stats['vms_by_provider']['aws'] >= 3
        assert 'supported_providers' in stats
        assert len(stats['supported_providers']) > 0
"""
Integration tests for API endpoints
"""

import pytest
import json
from interfaces.web.app import create_app
from infrastructure.config.settings import Settings

class TestAPIEndpoints:
    """Integration tests for REST API"""
    
    @pytest.fixture
    def app(self):
        """Flask app for testing"""
        settings = Settings()
        settings.environment = "testing"
        app = create_app(settings)
        app.config['TESTING'] = True
        return app
    
    @pytest.fixture
    def client(self, app):
        """Test client"""
        return app.test_client()
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get('/api/v1/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'timestamp' in data
        assert 'supported_providers' in data
    
    def test_providers_endpoint(self, client):
        """Test providers list endpoint"""
        response = client.get('/api/v1/providers')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'supported_providers' in data['data']
        assert len(data['data']['supported_providers']) > 0
    
    def test_provision_vm_endpoint(self, client):
        """Test VM provisioning endpoint"""
        request_data = {
            "instanceType": "t2.micro",
            "region": "us-east-1",
            "ami": "ami-12345678",
            "vpc": "vpc-12345678",
            "cpuCores": 1,
            "memoryGB": 1,
            "storageGB": 20,
            "requestedBy": "test@example.com"
        }
        
        response = client.post(
            '/api/v1/vms/provision/aws',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'vm_id' in data['data']
        assert data['data']['provider'] == 'aws'
    
    def test_provision_vm_validation_error(self, client):
        """Test VM provisioning with validation error"""
        invalid_request = {
            "instanceType": "t2.micro",
            # Missing required fields
        }
        
        response = client.post(
            '/api/v1/vms/provision/aws',
            data=json.dumps(invalid_request),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
        assert 'error' in data
    
    def test_unsupported_provider(self, client):
        """Test provisioning with unsupported provider"""
        request_data = {
            "instanceType": "t2.micro",
            "region": "us-east-1",
            "requestedBy": "test@example.com"
        }
        
        response = client.post(
            '/api/v1/vms/provision/unsupported',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
        assert 'no soportado' in data['error']

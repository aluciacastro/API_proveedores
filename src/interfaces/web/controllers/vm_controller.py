# src/interfaces/web/controllers/vm_controller.py
"""
VM REST Controller
"""

import logging
from typing import Dict, Any, Tuple
from flask import request, jsonify
from datetime import datetime

from application.use_cases.provision_vm import ProvisionVMUseCase
from application.use_cases.terminate_vm import TerminateVMUseCase
from application.use_cases.get_vm_status import GetVMStatusUseCase
from application.dtos.provision_request import (
    ProvisionVMRequest, 
    TerminateVMRequest,
    GetVMStatusRequest
)
from domain.value_objects.resource_spec import ResourceSpec
from domain.exceptions.domain_exceptions import (
    ValidationError,
    VMNotFoundException,
    CostLimitExceededError,
    ProviderNotAvailableError
)

class VMController:
    """
    Controlador REST para operaciones de VM
    Implementa Adapter Pattern para convertir HTTP a casos de uso
    """
    
    def __init__(
        self,
        provision_use_case: ProvisionVMUseCase,
        terminate_use_case: TerminateVMUseCase,
        get_status_use_case: GetVMStatusUseCase
    ):
        self._provision_use_case = provision_use_case
        self._terminate_use_case = terminate_use_case
        self._get_status_use_case = get_status_use_case
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def provision_vm(self, provider: str) -> Tuple[Dict[str, Any], int]:
        """Endpoint para aprovisionar VM"""
        try:
            # 1. Validar y mapear request HTTP a DTO
            request_data = request.get_json()
            if not request_data:
                return {'success': False, 'error': 'JSON body requerido'}, 400
            
            provision_request = self._map_to_provision_request(provider, request_data)
            
            # 2. Ejecutar caso de uso
            response = self._provision_use_case.execute(provision_request)
            
            # 3. Mapear respuesta a HTTP
            return {
                'success': True,
                'data': {
                    'vm_id': response.vm_id,
                    'status': response.status,
                    'provider': response.provider,
                    'estimated_cost': float(response.estimated_cost),
                    'estimated_completion_time': response.estimated_completion_time.isoformat(),
                    'provider_vm_id': response.provider_vm_id,
                    'region': response.region,
                    'instance_type': response.instance_type
                },
                'timestamp': datetime.now().isoformat()
            }, 200
            
        except ValidationError as e:
            self._logger.warning(f"Error de validación: {e}")
            return {
                'success': False, 
                'error': str(e),
                'error_type': 'validation_error'
            }, 400
        
        except CostLimitExceededError as e:
            self._logger.warning(f"Límite de costo excedido: {e}")
            return {
                'success': False,
                'error': str(e),
                'error_type': 'cost_limit_exceeded'
            }, 400
        
        except ProviderNotAvailableError as e:
            self._logger.error(f"Proveedor no disponible: {e}")
            return {
                'success': False,
                'error': str(e),
                'error_type': 'provider_unavailable'
            }, 503
        
        except Exception as e:
            self._logger.error(f"Error interno: {e}")
            return {
                'success': False,
                'error': 'Error interno del servidor',
                'error_type': 'internal_error'
            }, 500
    
    def terminate_vm(self, vm_id: str) -> Tuple[Dict[str, Any], int]:
        """Endpoint para terminar VM"""
        try:
            request_data = request.get_json() or {}
            
            terminate_request = TerminateVMRequest(
                vm_id=vm_id,
                requested_by=request_data.get('requested_by', 'api_user'),
                reason=request_data.get('reason', 'User requested termination'),
                force=request_data.get('force', False)
            )
            
            response = self._terminate_use_case.execute(terminate_request)
            
            return {
                'success': True,
                'data': {
                    'vm_id': response.vm_id,
                    'status': response.status,
                    'terminated_at': response.terminated_at.isoformat(),
                    'final_cost': float(response.final_cost) if response.final_cost else None,
                    'message': response.message
                }
            }, 200
            
        except VMNotFoundException as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'vm_not_found'
            }, 404
        
        except ValidationError as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'validation_error'
            }, 400
        
        except Exception as e:
            self._logger.error(f"Error terminando VM: {e}")
            return {
                'success': False,
                'error': 'Error interno del servidor'
            }, 500
    
    def get_vm_status(self, vm_id: str) -> Tuple[Dict[str, Any], int]:
        """Endpoint para consultar estado de VM"""
        try:
            include_metadata = request.args.get('include_metadata', 'false').lower() == 'true'
            include_cost_details = request.args.get('include_cost_details', 'false').lower() == 'true'
            
            status_request = GetVMStatusRequest(
                vm_id=vm_id,
                include_metadata=include_metadata,
                include_cost_details=include_cost_details
            )
            
            response = self._get_status_use_case.execute(status_request)
            
            result = {
                'success': True,
                'data': {
                    'vm_id': response.vm_id,
                    'name': response.name,
                    'status': response.status,
                    'provider': response.provider,
                    'created_at': response.created_at.isoformat(),
                    'updated_at': response.updated_at.isoformat(),
                    'resource_spec': response.resource_spec,
                    'estimated_cost': float(response.estimated_cost) if response.estimated_cost else None
                }
            }
            
            if include_metadata and response.metadata:
                result['data']['metadata'] = response.metadata
            
            if include_cost_details and response.cost_details:
                result['data']['cost_details'] = response.cost_details
            
            return result, 200
            
        except VMNotFoundException as e:
            return {
                'success': False,
                'error': str(e),
                'error_type': 'vm_not_found'
            }, 404
        
        except Exception as e:
            self._logger.error(f"Error consultando VM: {e}")
            return {
                'success': False,
                'error': 'Error interno del servidor'
            }, 500
    
    def _map_to_provision_request(
        self, 
        provider: str, 
        data: Dict[str, Any]
    ) -> ProvisionVMRequest:
        """Mapea datos HTTP a DTO del dominio"""
        
        # Extraer especificaciones de recursos
        resource_spec = ResourceSpec(
            cpu_cores=data.get('cpuCores', data.get('cpu_cores', 2)),
            memory_gb=data.get('memoryGB', data.get('memory_gb', 4)),
            storage_gb=data.get('storageGB', data.get('storage_gb', 50))
        )
        
        return ProvisionVMRequest(
            provider=provider,
            instance_type=data.get('instanceType', data.get('instance_type', 't2.micro')),
            region=data.get('region', 'us-east-1'),
            resource_spec=resource_spec,
            requested_by=data.get('requestedBy', data.get('requested_by', 'api_user')),
            config=data,
            vm_name=data.get('vmName', data.get('vm_name')),
            tags=data.get('tags', {}),
            high_availability=data.get('highAvailability', data.get('high_availability', False)),
            backup_enabled=data.get('backupEnabled', data.get('backup_enabled', False)),
            monitoring_enabled=data.get('monitoringEnabled', data.get('monitoring_enabled', True))
        )

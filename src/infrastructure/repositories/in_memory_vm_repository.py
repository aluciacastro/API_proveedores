# src/infrastructure/repositories/in_memory_vm_repository.py
"""
In-Memory VM Repository Implementation
"""

import logging
from typing import List, Optional, Dict, Any
from threading import Lock

from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus
from application.ports.repositories import (
    VMRepository, 
    VMNotFoundRepositoryError,
    DuplicateVMRepositoryError
)

class InMemoryVMRepository(VMRepository):
    """
    Implementación en memoria del repositorio de VMs
    Útil para testing y desarrollo
    """
    
    def __init__(self):
        self._vms: Dict[str, VirtualMachine] = {}
        self._lock = Lock()  # Thread safety
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def save(self, vm: VirtualMachine) -> None:
        """Guarda una VM en el repositorio"""
        with self._lock:
            vm_key = vm.id.value
            
            # Log de la operación
            if vm_key in self._vms:
                self._logger.debug(f"Actualizando VM existente: {vm_key}")
            else:
                self._logger.debug(f"Guardando nueva VM: {vm_key}")
            
            self._vms[vm_key] = vm
            self._logger.info(f"VM {vm_key} guardada exitosamente")
    
    def find_by_id(self, vm_id: VMId) -> Optional[VirtualMachine]:
        """Encuentra una VM por ID"""
        with self._lock:
            vm = self._vms.get(vm_id.value)
            if vm:
                self._logger.debug(f"VM encontrada: {vm_id.value}")
            else:
                self._logger.debug(f"VM no encontrada: {vm_id.value}")
            return vm
    
    def find_all_by_provider(self, provider: str) -> List[VirtualMachine]:
        """Encuentra todas las VMs de un proveedor"""
        with self._lock:
            vms = [vm for vm in self._vms.values() if vm.provider.lower() == provider.lower()]
            self._logger.debug(f"Encontradas {len(vms)} VMs para proveedor {provider}")
            return vms
    
    def find_all_by_status(self, status: VMStatus) -> List[VirtualMachine]:
        """Encuentra todas las VMs con un estado específico"""
        with self._lock:
            vms = [vm for vm in self._vms.values() if vm.status == status]
            self._logger.debug(f"Encontradas {len(vms)} VMs con estado {status.value}")
            return vms
    
    def find_by_requested_by(self, requested_by: str) -> List[VirtualMachine]:
        """Encuentra VMs por usuario que las solicitó"""
        with self._lock:
            vms = []
            for vm in self._vms.values():
                if vm.metadata.get('requested_by') == requested_by:
                    vms.append(vm)
            
            self._logger.debug(f"Encontradas {len(vms)} VMs para usuario {requested_by}")
            return vms
    
    def exists(self, vm_id: VMId) -> bool:
        """Verifica si existe una VM"""
        with self._lock:
            exists = vm_id.value in self._vms
            self._logger.debug(f"VM {vm_id.value} {'existe' if exists else 'no existe'}")
            return exists
    
    def delete(self, vm_id: VMId) -> bool:
        """Elimina una VM del repositorio"""
        with self._lock:
            if vm_id.value in self._vms:
                del self._vms[vm_id.value]
                self._logger.info(f"VM {vm_id.value} eliminada del repositorio")
                return True
            else:
                self._logger.warning(f"Intento de eliminar VM inexistente: {vm_id.value}")
                return False
    
    def count_by_provider(self, provider: str) -> int:
        """Cuenta VMs por proveedor"""
        with self._lock:
            count = sum(1 for vm in self._vms.values() if vm.provider.lower() == provider.lower())
            self._logger.debug(f"Conteo de VMs para {provider}: {count}")
            return count
    
    def find_all_paginated(
        self, 
        page: int, 
        page_size: int, 
        filters: Optional[dict] = None
    ) -> tuple[List[VirtualMachine], int]:
        """Encuentra VMs paginadas con filtros opcionales"""
        with self._lock:
            # Aplicar filtros
            filtered_vms = list(self._vms.values())
            
            if filters:
                filtered_vms = self._apply_filters(filtered_vms, filters)
            
            total_count = len(filtered_vms)
            
            # Aplicar paginación
            start_index = (page - 1) * page_size
            end_index = start_index + page_size
            paginated_vms = filtered_vms[start_index:end_index]
            
            self._logger.debug(
                f"Paginación: página {page}, tamaño {page_size}, "
                f"total {total_count}, devolviendo {len(paginated_vms)}"
            )
            
            return paginated_vms, total_count
    
    def _apply_filters(self, vms: List[VirtualMachine], filters: dict) -> List[VirtualMachine]:
        """Aplica filtros a la lista de VMs"""
        filtered_vms = vms
        
        # Filtro por proveedor
        if 'provider' in filters:
            provider = filters['provider'].lower()
            filtered_vms = [vm for vm in filtered_vms if vm.provider.lower() == provider]
        
        # Filtro por estado
        if 'status' in filters:
            status_str = filters['status'].upper()
            try:
                status = VMStatus(status_str)
                filtered_vms = [vm for vm in filtered_vms if vm.status == status]
            except ValueError:
                self._logger.warning(f"Estado inválido en filtro: {status_str}")
        
        # Filtro por usuario
        if 'requested_by' in filters:
            requested_by = filters['requested_by']
            filtered_vms = [
                vm for vm in filtered_vms 
                if vm.metadata.get('requested_by') == requested_by
            ]
        
        # Filtro por rango de fechas
        if 'created_after' in filters:
            from datetime import datetime
            try:
                created_after = datetime.fromisoformat(filters['created_after'])
                filtered_vms = [vm for vm in filtered_vms if vm.created_at >= created_after]
            except ValueError:
                self._logger.warning(f"Formato de fecha inválido: {filters['created_after']}")
        
        if 'created_before' in filters:
            from datetime import datetime
            try:
                created_before = datetime.fromisoformat(filters['created_before'])
                filtered_vms = [vm for vm in filtered_vms if vm.created_at <= created_before]
            except ValueError:
                self._logger.warning(f"Formato de fecha inválido: {filters['created_before']}")
        
        return filtered_vms
    
    def get_all_vms(self) -> List[VirtualMachine]:
        """Obtiene todas las VMs (método de utilidad)"""
        with self._lock:
            return list(self._vms.values())
    
    def clear_all(self) -> None:
        """Limpia todas las VMs (útil para testing)"""
        with self._lock:
            count = len(self._vms)
            self._vms.clear()
            self._logger.info(f"Repositorio limpiado: {count} VMs eliminadas")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas del repositorio"""
        with self._lock:
            stats = {
                'total_vms': len(self._vms),
                'by_provider': {},
                'by_status': {},
                'total_estimated_cost': 0.0,
                'total_actual_cost': 0.0
            }
            
            for vm in self._vms.values():
                # Estadísticas por proveedor
                provider = vm.provider.lower()
                stats['by_provider'][provider] = stats['by_provider'].get(provider, 0) + 1
                
                # Estadísticas por estado
                status = vm.status.value
                stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
                
                # Costos
                stats['total_estimated_cost'] += float(vm.estimated_cost.amount)
                if vm.actual_cost:
                    stats['total_actual_cost'] += float(vm.actual_cost.amount)
            
            return stats
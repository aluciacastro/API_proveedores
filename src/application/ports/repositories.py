# src/application/ports/repositories.py
"""
Repository Ports (Interfaces)
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus

class VMRepository(ABC):
    """Puerto para repositorio de Virtual Machines"""
    
    @abstractmethod
    def save(self, vm: VirtualMachine) -> None:
        """Guarda una VM"""
        pass
    
    @abstractmethod
    def find_by_id(self, vm_id: VMId) -> Optional[VirtualMachine]:
        """Encuentra una VM por ID"""
        pass
    
    @abstractmethod
    def find_all_by_provider(self, provider: str) -> List[VirtualMachine]:
        """Encuentra todas las VMs de un proveedor"""
        pass
    
    @abstractmethod
    def find_all_by_status(self, status: VMStatus) -> List[VirtualMachine]:
        """Encuentra todas las VMs con un estado específico"""
        pass
    
    @abstractmethod
    def find_by_requested_by(self, requested_by: str) -> List[VirtualMachine]:
        """Encuentra VMs por usuario que las solicitó"""
        pass
    
    @abstractmethod
    def exists(self, vm_id: VMId) -> bool:
        """Verifica si existe una VM"""
        pass
    
    @abstractmethod
    def delete(self, vm_id: VMId) -> bool:
        """Elimina una VM del repositorio"""
        pass
    
    @abstractmethod
    def count_by_provider(self, provider: str) -> int:
        """Cuenta VMs por proveedor"""
        pass
    
    @abstractmethod
    def find_all_paginated(
        self, 
        page: int, 
        page_size: int, 
        filters: Optional[dict] = None
    ) -> tuple[List[VirtualMachine], int]:
        """
        Encuentra VMs paginadas con filtros opcionales
        
        Returns:
            Tuple de (VMs, total_count)
        """
        pass

class VMRepositoryError(Exception):
    """Excepción base para errores del repositorio"""
    pass

class VMNotFoundRepositoryError(VMRepositoryError):
    """VM no encontrada en el repositorio"""
    pass

class DuplicateVMRepositoryError(VMRepositoryError):
    """VM duplicada en el repositorio"""
    pass

# src/infrastructure/patterns/state_machine.py
"""
State Pattern Implementation for VM States
"""

from abc import ABC, abstractmethod
import logging
from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_status import VMStatus

class VMState(ABC):
    """Estado base para VM - State Pattern"""
    
    @abstractmethod
    def start(self, vm: VirtualMachine) -> None:
        """Inicia la VM"""
        pass
    
    @abstractmethod
    def stop(self, vm: VirtualMachine) -> None:
        """Detiene la VM"""
        pass
    
    @abstractmethod
    def terminate(self, vm: VirtualMachine) -> None:
        """Termina la VM"""
        pass
    
    @property
    @abstractmethod
    def status(self) -> VMStatus:
        """Estado actual"""
        pass

class ProvisioningState(VMState):
    """Estado: Aprovisionando"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @property
    def status(self) -> VMStatus:
        return VMStatus.PROVISIONING
    
    def start(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede iniciar una VM en aprovisionamiento")
    
    def stop(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede detener una VM en aprovisionamiento")
    
    def terminate(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} terminada durante aprovisionamiento")
        # La VM puede ser terminada durante aprovisionamiento

class RunningState(VMState):
    """Estado: Ejecutándose"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @property
    def status(self) -> VMStatus:
        return VMStatus.RUNNING
    
    def start(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} ya está ejecutándose")
    
    def stop(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} detenida")
    
    def terminate(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} terminada")

class StoppedState(VMState):
    """Estado: Detenida"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @property
    def status(self) -> VMStatus:
        return VMStatus.STOPPED
    
    def start(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} iniciada")
    
    def stop(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} ya está detenida")
    
    def terminate(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} terminada")

class ErrorState(VMState):
    """Estado: Error"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @property
    def status(self) -> VMStatus:
        return VMStatus.ERROR
    
    def start(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede iniciar una VM en estado de error")
    
    def stop(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede detener una VM en estado de error")
    
    def terminate(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} terminada desde estado de error")

class TerminatedState(VMState):
    """Estado: Terminada (estado final)"""
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @property
    def status(self) -> VMStatus:
        return VMStatus.TERMINATED
    
    def start(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede iniciar una VM terminada")
    
    def stop(self, vm: VirtualMachine) -> None:
        raise RuntimeError("No se puede detener una VM terminada")
    
    def terminate(self, vm: VirtualMachine) -> None:
        self._logger.info(f"VM {vm.id.value} ya está terminada")

class VMStateMachine:
    """Máquina de estados para VMs"""
    
    def __init__(self):
        self._states = {
            VMStatus.PROVISIONING: ProvisioningState(),
            VMStatus.RUNNING: RunningState(),
            VMStatus.STOPPED: StoppedState(),
            VMStatus.ERROR: ErrorState(),
            VMStatus.TERMINATED: TerminatedState()
        }
    
    def get_state(self, status: VMStatus) -> VMState:
        """Obtiene el estado correspondiente"""
        return self._states[status]
    
    def can_transition(self, from_status: VMStatus, to_status: VMStatus) -> bool:
        """Verifica si una transición es válida"""
        return from_status.can_transition_to(to_status)
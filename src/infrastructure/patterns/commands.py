# src/infrastructure/patterns/commands.py
"""
Command Pattern Implementation
"""

from abc import ABC, abstractmethod
from typing import Any, List
import logging
from datetime import datetime

from application.use_cases.provision_vm import ProvisionVMUseCase
from application.dtos.provision_request import ProvisionVMRequest

class Command(ABC):
    """Interface para comandos"""
    
    @abstractmethod
    def execute(self) -> Any:
        """Ejecuta el comando"""
        pass
    
    @abstractmethod
    def undo(self) -> Any:
        """Deshace el comando"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Descripción del comando"""
        pass

class ProvisionVMCommand(Command):
    """Comando para aprovisionar VM"""
    
    def __init__(self, use_case: ProvisionVMUseCase, request: ProvisionVMRequest):
        self._use_case = use_case
        self._request = request
        self._result = None
        self._executed = False
        self._execution_time = None
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def execute(self) -> Any:
        """Ejecuta el aprovisionamiento"""
        if self._executed:
            raise RuntimeError("Comando ya ejecutado")
        
        self._logger.info(f"Ejecutando comando: {self.description}")
        start_time = datetime.now()
        
        try:
            self._result = self._use_case.execute(self._request)
            self._executed = True
            self._execution_time = datetime.now() - start_time
            
            self._logger.info(f"Comando ejecutado exitosamente: {self._result.vm_id}")
            return self._result
            
        except Exception as e:
            self._execution_time = datetime.now() - start_time
            self._logger.error(f"Error ejecutando comando: {e}")
            raise
    
    def undo(self) -> Any:
        """Deshace el aprovisionamiento"""
        if not self._executed or not self._result:
            return False
        
        self._logger.info(f"Deshaciendo comando: {self.description}")
        
        # Aquí iría la lógica para terminar la VM creada
        # Por ahora solo simulamos
        self._logger.info(f"VM {self._result.vm_id} marcada para terminación")
        return True
    
    @property
    def description(self) -> str:
        return f"Aprovisionar VM {self._request.instance_type} en {self._request.provider}"
    
    @property
    def result(self):
        return self._result
    
    @property
    def execution_time(self):
        return self._execution_time

class CommandInvoker:
    """Invocador de comandos - Command Pattern"""
    
    def __init__(self):
        self._history: List[Command] = []
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def execute_command(self, command: Command) -> Any:
        """Ejecuta un comando y lo guarda en el historial"""
        try:
            result = command.execute()
            self._history.append(command)
            self._logger.info(f"Comando ejecutado: {command.description}")
            return result
        except Exception as e:
            self._logger.error(f"Error ejecutando comando {command.description}: {e}")
            raise
    
    def undo_last_command(self) -> bool:
        """Deshace el último comando"""
        if not self._history:
            self._logger.warning("No hay comandos para deshacer")
            return False
        
        last_command = self._history.pop()
        try:
            result = last_command.undo()
            self._logger.info(f"Comando deshecho: {last_command.description}")
            return result
        except Exception as e:
            self._logger.error(f"Error deshaciendo comando: {e}")
            # Volver a agregar el comando al historial si no se pudo deshacer
            self._history.append(last_command)
            return False
    
    def get_command_history(self) -> List[Command]:
        """Obtiene el historial de comandos"""
        return self._history.copy()
    
    def clear_history(self) -> None:
        """Limpia el historial de comandos"""
        count = len(self._history)
        self._history.clear()
        self._logger.info(f"Historial limpiado: {count} comandos")
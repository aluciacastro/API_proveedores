# src/infrastructure/services/audit_service.py
"""
Audit Service Implementation
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from threading import Lock

from application.ports.services import AuditService

class InMemoryAuditService(AuditService):
    """Implementación en memoria del servicio de auditoría"""
    
    def __init__(self):
        self._audit_log: List[Dict[str, Any]] = []
        self._lock = Lock()
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def log_action(
        self,
        action: str,
        user: str,
        resource_type: str,
        resource_id: str,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Registra una acción en el log de auditoría"""
        with self._lock:
            audit_entry = {
                'timestamp': datetime.now().isoformat(),
                'action': action,
                'user': user,
                'resource_type': resource_type,
                'resource_id': resource_id,
                'details': details or {},
                'ip_address': '127.0.0.1',  # En producción obtener IP real
                'user_agent': 'MultiCloud-API/1.0'
            }
            
            self._audit_log.append(audit_entry)
            
            self._logger.info(
                f"AUDIT: {user} ejecutó {action} en {resource_type}:{resource_id}"
            )
    
    def get_audit_log(
        self,
        resource_id: Optional[str] = None,
        user: Optional[str] = None,
        action: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Obtiene el log de auditoría con filtros"""
        with self._lock:
            filtered_log = self._audit_log.copy()
            
            # Aplicar filtros
            if resource_id:
                filtered_log = [entry for entry in filtered_log 
                               if entry['resource_id'] == resource_id]
            
            if user:
                filtered_log = [entry for entry in filtered_log 
                               if entry['user'] == user]
            
            if action:
                filtered_log = [entry for entry in filtered_log 
                               if entry['action'] == action]
            
            if start_date:
                try:
                    start_dt = datetime.fromisoformat(start_date)
                    filtered_log = [entry for entry in filtered_log 
                                   if datetime.fromisoformat(entry['timestamp']) >= start_dt]
                except ValueError:
                    self._logger.warning(f"Formato de fecha inválido: {start_date}")
            
            if end_date:
                try:
                    end_dt = datetime.fromisoformat(end_date)
                    filtered_log = [entry for entry in filtered_log 
                                   if datetime.fromisoformat(entry['timestamp']) <= end_dt]
                except ValueError:
                    self._logger.warning(f"Formato de fecha inválido: {end_date}")
            
            return filtered_log
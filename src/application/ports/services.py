# src/application/ports/services.py
"""
Service Ports (Interfaces)
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from domain.events.base import DomainEvent

class EventPublisher(ABC):
    """Puerto para publicación de eventos"""
    
    @abstractmethod
    def publish(self, event: DomainEvent) -> None:
        """Publica un evento de dominio"""
        pass
    
    @abstractmethod
    def publish_batch(self, events: List[DomainEvent]) -> None:
        """Publica múltiples eventos"""
        pass

class EventSubscriber(ABC):
    """Puerto para suscripción a eventos"""
    
    @abstractmethod
    def subscribe(self, event_type: str, handler: callable) -> None:
        """Se suscribe a un tipo de evento"""
        pass
    
    @abstractmethod
    def unsubscribe(self, event_type: str, handler: callable) -> None:
        """Se desuscribe de un tipo de evento"""
        pass

class NotificationService(ABC):
    """Puerto para servicio de notificaciones"""
    
    @abstractmethod
    def send_notification(
        self, 
        message: str, 
        recipient: str,
        notification_type: str = "info",
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Envía una notificación"""
        pass
    
    @abstractmethod
    def send_email(
        self,
        subject: str,
        body: str,
        recipient: str,
        html_body: Optional[str] = None
    ) -> bool:
        """Envía un email"""
        pass
    
    @abstractmethod
    def send_slack_message(
        self,
        message: str,
        channel: str,
        username: str = "MultiCloud Bot"
    ) -> bool:
        """Envía mensaje a Slack"""
        pass

class AuditService(ABC):
    """Puerto para servicio de auditoría"""
    
    @abstractmethod
    def log_action(
        self,
        action: str,
        user: str,
        resource_type: str,
        resource_id: str,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Registra una acción en el log de auditoría"""
        pass
    
    @abstractmethod
    def get_audit_log(
        self,
        resource_id: Optional[str] = None,
        user: Optional[str] = None,
        action: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Obtiene el log de auditoría con filtros"""
        pass

class MetricsService(ABC):
    """Puerto para servicio de métricas"""
    
    @abstractmethod
    def increment_counter(self, metric_name: str, tags: Optional[Dict[str, str]] = None) -> None:
        """Incrementa un contador"""
        pass
    
    @abstractmethod
    def record_histogram(
        self, 
        metric_name: str, 
        value: float, 
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """Registra un valor en histograma"""
        pass
    
    @abstractmethod
    def set_gauge(
        self, 
        metric_name: str, 
        value: float, 
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """Establece el valor de un gauge"""
        pass
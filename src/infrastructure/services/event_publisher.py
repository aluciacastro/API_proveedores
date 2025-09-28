# src/infrastructure/services/event_publisher.py
"""
Event Publisher Implementation
"""

import logging
from typing import List, Dict, Any, Callable
from datetime import datetime
from threading import Lock

from domain.events.base import DomainEvent
from application.ports.services import EventPublisher, EventSubscriber

class InMemoryEventPublisher(EventPublisher, EventSubscriber):
    """
    Implementación en memoria del Event Publisher
    Útil para desarrollo y testing
    """
    
    def __init__(self):
        self._events: List[DomainEvent] = []
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = Lock()
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def publish(self, event: DomainEvent) -> None:
        """Publica un evento de dominio"""
        with self._lock:
            self._events.append(event)
            
            # Notificar a suscriptores
            event_type = event.event_type
            if event_type in self._subscribers:
                for handler in self._subscribers[event_type]:
                    try:
                        handler(event)
                    except Exception as e:
                        self._logger.error(f"Error en handler para {event_type}: {e}")
            
            self._logger.info(f"Evento publicado: {event_type} (ID: {event.event_id})")
    
    def publish_batch(self, events: List[DomainEvent]) -> None:
        """Publica múltiples eventos"""
        for event in events:
            self.publish(event)
        
        self._logger.info(f"Lote de {len(events)} eventos publicados")
    
    def subscribe(self, event_type: str, handler: Callable) -> None:
        """Se suscribe a un tipo de evento"""
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            
            self._subscribers[event_type].append(handler)
            self._logger.info(f"Nuevo suscriptor para {event_type}")
    
    def unsubscribe(self, event_type: str, handler: Callable) -> None:
        """Se desuscribe de un tipo de evento"""
        with self._lock:
            if event_type in self._subscribers:
                try:
                    self._subscribers[event_type].remove(handler)
                    self._logger.info(f"Suscriptor removido de {event_type}")
                except ValueError:
                    self._logger.warning(f"Handler no encontrado para {event_type}")
    
    def get_published_events(self) -> List[DomainEvent]:
        """Obtiene todos los eventos publicados"""
        with self._lock:
            return self._events.copy()
    
    def get_events_by_type(self, event_type: str) -> List[DomainEvent]:
        """Obtiene eventos por tipo"""
        with self._lock:
            return [e for e in self._events if e.event_type == event_type]
    
    def clear_events(self) -> None:
        """Limpia todos los eventos (útil para testing)"""
        with self._lock:
            count = len(self._events)
            self._events.clear()
            self._logger.info(f"Eventos limpiados: {count}")
    
    def get_event_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de eventos"""
        with self._lock:
            stats = {
                'total_events': len(self._events),
                'events_by_type': {},
                'subscribers_count': {k: len(v) for k, v in self._subscribers.items()},
                'first_event_time': None,
                'last_event_time': None
            }
            
            # Estadísticas por tipo
            for event in self._events:
                event_type = event.event_type
                stats['events_by_type'][event_type] = stats['events_by_type'].get(event_type, 0) + 1
            
            # Tiempos de primer y último evento
            if self._events:
                stats['first_event_time'] = self._events[0].occurred_at.isoformat()
                stats['last_event_time'] = self._events[-1].occurred_at.isoformat()
            
            return stats

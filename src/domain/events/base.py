# src/domain/events/base.py
"""
Base Domain Event
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict
import uuid

@dataclass(frozen=True)
class DomainEvent:
    """Evento base del dominio"""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    occurred_at: datetime = field(default_factory=datetime.now)
    event_type: str = field(init=False)
    version: str = "1.0"
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        # Establecer el tipo de evento basado en el nombre de la clase
        object.__setattr__(self, 'event_type', self.__class__.__name__)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el evento a diccionario para serialización"""
        return {
            'event_id': self.event_id,
            'event_type': self.event_type,
            'occurred_at': self.occurred_at.isoformat(),
            'version': self.version,
            'metadata': self.metadata,
            **{k: v for k, v in self.__dict__.items() 
               if k not in ['event_id', 'event_type', 'occurred_at', 'version', 'metadata']}
        }

# src/infrastructure/services/metrics_service.py
"""
Metrics Service Implementation
"""

import logging
from typing import Dict, Optional, List, Any
from datetime import datetime
from threading import Lock
from collections import defaultdict

from application.ports.services import MetricsService

class InMemoryMetricsService(MetricsService):
    """Implementación en memoria del servicio de métricas"""
    
    def __init__(self):
        self._counters: Dict[str, int] = defaultdict(int)
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._gauges: Dict[str, float] = {}
        self._metric_metadata: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def increment_counter(
        self, 
        metric_name: str, 
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """Incrementa un contador"""
        with self._lock:
            # Crear clave con tags
            key = self._create_metric_key(metric_name, tags)
            self._counters[key] += 1
            
            # Guardar metadata
            self._metric_metadata[key] = {
                'type': 'counter',
                'name': metric_name,
                'tags': tags or {},
                'last_updated': datetime.now().isoformat()
            }
            
            self._logger.debug(f"Counter incrementado: {key} = {self._counters[key]}")
    
    def record_histogram(
        self, 
        metric_name: str, 
        value: float, 
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """Registra un valor en histograma"""
        with self._lock:
            key = self._create_metric_key(metric_name, tags)
            self._histograms[key].append(value)
            
            # Mantener solo los últimos 1000 valores
            if len(self._histograms[key]) > 1000:
                self._histograms[key] = self._histograms[key][-1000:]
            
            self._metric_metadata[key] = {
                'type': 'histogram',
                'name': metric_name,
                'tags': tags or {},
                'last_updated': datetime.now().isoformat(),
                'sample_count': len(self._histograms[key])
            }
            
            self._logger.debug(f"Histogram registrado: {key} = {value}")
    
    def set_gauge(
        self, 
        metric_name: str, 
        value: float, 
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """Establece el valor de un gauge"""
        with self._lock:
            key = self._create_metric_key(metric_name, tags)
            self._gauges[key] = value
            
            self._metric_metadata[key] = {
                'type': 'gauge',
                'name': metric_name,
                'tags': tags or {},
                'last_updated': datetime.now().isoformat()
            }
            
            self._logger.debug(f"Gauge establecido: {key} = {value}")
    
    def _create_metric_key(self, metric_name: str, tags: Optional[Dict[str, str]]) -> str:
        """Crea una clave única para la métrica incluyendo tags"""
        if not tags:
            return metric_name
        
        tag_str = ','.join(f"{k}={v}" for k, v in sorted(tags.items()))
        return f"{metric_name}[{tag_str}]"
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Obtiene un resumen de todas las métricas"""
        with self._lock:
            summary = {
                'counters': dict(self._counters),
                'gauges': dict(self._gauges),
                'histograms': {},
                'timestamp': datetime.now().isoformat()
            }
            
            # Calcular estadísticas de histogramas
            for key, values in self._histograms.items():
                if values:
                    summary['histograms'][key] = {
                        'count': len(values),
                        'min': min(values),
                        'max': max(values),
                        'avg': sum(values) / len(values),
                        'last_value': values[-1]
                    }
            
            return summary
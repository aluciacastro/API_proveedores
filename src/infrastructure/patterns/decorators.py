# src/infrastructure/patterns/decorators.py
"""
Decorator Pattern Implementation
"""

import time
import logging
from functools import wraps
from typing import Callable, Any, Dict

def log_execution_time(func: Callable) -> Callable:
    """Decorator para logging de tiempo de ejecución"""
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        logger = logging.getLogger(func.__module__)
        
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"{func.__name__} ejecutado en {execution_time:.2f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"{func.__name__} falló después de {execution_time:.2f}s: {e}")
            raise
    return wrapper

def cache_result(ttl_seconds: int = 300):
    """Decorator para cachear resultados"""
    def decorator(func: Callable) -> Callable:
        cache = {}
        
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Crear clave de cache
            cache_key = f"{func.__name__}_{hash(str(args) + str(sorted(kwargs.items())))}"
            current_time = time.time()
            
            # Verificar si está en cache y no ha expirado
            if cache_key in cache:
                cached_result, timestamp = cache[cache_key]
                if current_time - timestamp < ttl_seconds:
                    return cached_result
            
            # Ejecutar función y cachear resultado
            result = func(*args, **kwargs)
            cache[cache_key] = (result, current_time)
            return result
        
        return wrapper
    return decorator

def retry(max_attempts: int = 3, delay: float = 1.0):
    """Decorator para reintentos automáticos"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        time.sleep(delay * (attempt + 1))  # Exponential backoff
                        continue
                    else:
                        raise last_exception
        
        return wrapper
    return decorator

def audit_action(action_name: str):
    """Decorator para auditoría automática"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger('audit')
            
            # Log de inicio
            logger.info(f"AUDIT: Iniciando {action_name}")
            
            try:
                result = func(*args, **kwargs)
                logger.info(f"AUDIT: {action_name} completado exitosamente")
                return result
            except Exception as e:
                logger.error(f"AUDIT: {action_name} falló: {e}")
                raise
        
        return wrapper
    return decorator

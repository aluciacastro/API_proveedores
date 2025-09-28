"""
Utility functions and helpers
"""

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal

def generate_unique_id(prefix: str = "") -> str:
    """Generate a unique identifier with optional prefix"""
    unique_id = str(uuid.uuid4()).replace('-', '')[:8]
    return f"{prefix}-{unique_id}" if prefix else unique_id

def sanitize_dict(data: Dict[str, Any], sensitive_keys: List[str] = None) -> Dict[str, Any]:
    """
    Sanitize dictionary by masking sensitive keys
    
    Args:
        data: Dictionary to sanitize
        sensitive_keys: List of keys to mask (default: common sensitive keys)
        
    Returns:
        Sanitized dictionary
    """
    if sensitive_keys is None:
        sensitive_keys = [
            'password', 'token', 'secret', 'key', 'credential',
            'auth', 'authorization', 'api_key', 'access_key'
        ]
    
    sanitized = {}
    for key, value in data.items():
        if any(sensitive in key.lower() for sensitive in sensitive_keys):
            sanitized[key] = "****"
        else:
            sanitized[key] = value
    
    return sanitized

def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def format_currency(amount: Union[Decimal, float], currency: str = "USD") -> str:
    """Format currency amount for display"""
    return f"${amount:.2f} {currency}"

def get_utc_timestamp() -> datetime:
    """Get current UTC timestamp"""
    return datetime.now(timezone.utc)

def parse_resource_string(resource_str: str) -> Dict[str, int]:
    """
    Parse resource string like "4vCPU/8GB/100GB" into components
    
    Args:
        resource_str: Resource specification string
        
    Returns:
        Dictionary with cpu_cores, memory_gb, storage_gb
    """
    # Pattern: "4vCPU/8GB/100GB" or "4CPU/8GB RAM/100GB Storage"
    cpu_match = re.search(r'(\d+)(?:v?cpu|cores?)', resource_str.lower())
    memory_match = re.search(r'(\d+)gb.*(?:ram|memory)', resource_str.lower())
    storage_match = re.search(r'(\d+)gb.*(?:storage|disk)', resource_str.lower())
    
    return {
        'cpu_cores': int(cpu_match.group(1)) if cpu_match else 1,
        'memory_gb': int(memory_match.group(1)) if memory_match else 1, 
        'storage_gb': int(storage_match.group(1)) if storage_match else 20
    }

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def safe_get(dictionary: Dict, key: str, default: Any = None) -> Any:
    """Safely get value from dictionary with default"""
    return dictionary.get(key, default)

def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> Dict[str, Any]:
    """
    Flatten nested dictionary
    
    Example: {'a': {'b': 1}} -> {'a.b': 1}
    """
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)

def retry_on_exception(
    func: callable,
    max_attempts: int = 3,
    delay: float = 1.0,
    exceptions: tuple = (Exception,)
) -> Any:
    """
    Retry function execution on specified exceptions
    
    Args:
        func: Function to retry
        max_attempts: Maximum number of attempts
        delay: Delay between attempts in seconds
        exceptions: Tuple of exceptions to catch
        
    Returns:
        Function result
        
    Raises:
        Last exception if all attempts fail
    """
    import time
    
    last_exception = None
    for attempt in range(max_attempts):
        try:
            return func()
        except exceptions as e:
            last_exception = e
            if attempt < max_attempts - 1:
                time.sleep(delay * (attempt + 1))  # Exponential backoff
                continue
    
    raise last_exception

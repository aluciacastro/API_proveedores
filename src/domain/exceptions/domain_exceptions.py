"""
Domain Exceptions
Excepciones específicas del dominio de negocio
"""

class DomainException(Exception):
    """Excepción base del dominio"""
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(self.message)

class ValidationError(DomainException):
    """Error de validación de reglas de negocio"""
    def __init__(self, message: str, field: str = None):
        self.field = field
        super().__init__(message, "VALIDATION_ERROR")

class ProviderNotAvailableError(DomainException):
    """Error cuando un proveedor no está disponible"""
    def __init__(self, provider: str):
        self.provider = provider
        super().__init__(f"Proveedor {provider} no está disponible", "PROVIDER_UNAVAILABLE")

class ResourceLimitExceededError(DomainException):
    """Error cuando se exceden los límites de recursos"""
    def __init__(self, resource: str, limit: str, requested: str):
        self.resource = resource
        self.limit = limit
        self.requested = requested
        super().__init__(
            f"Límite de {resource} excedido. Límite: {limit}, Solicitado: {requested}",
            "RESOURCE_LIMIT_EXCEEDED"
        )

class CostLimitExceededError(DomainException):
    """Error cuando se excede el límite de costo"""
    def __init__(self, estimated_cost: str, limit: str):
        self.estimated_cost = estimated_cost
        self.limit = limit
        super().__init__(
            f"Costo estimado ${estimated_cost} excede el límite ${limit}",
            "COST_LIMIT_EXCEEDED"
        )

class VMNotFoundException(DomainException):
    """Error cuando no se encuentra una VM"""
    def __init__(self, vm_id: str):
        self.vm_id = vm_id
        super().__init__(f"VM con ID {vm_id} no encontrada", "VM_NOT_FOUND")

class InvalidStateTransitionError(DomainException):
    """Error en transición de estado inválida"""
    def __init__(self, current_state: str, target_state: str):
        self.current_state = current_state
        self.target_state = target_state
        super().__init__(
            f"Transición inválida de {current_state} a {target_state}",
            "INVALID_STATE_TRANSITION"
        )
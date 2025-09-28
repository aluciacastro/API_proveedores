import logging
from typing import Optional

from domain.events.base import DomainEvent
from domain.events.vm_events import (
    VMProvisioningStarted,
    VMProvisioningCompleted,
    VMProvisioningFailed,
    VMStatusChanged,
    VMTerminated
)
from application.ports.services import (
    NotificationService,
    AuditService,
    MetricsService
)

class VMProvisioningEventHandler:
    """
    Manejador de eventos relacionados con aprovisionamiento de VMs
    Implementa Observer Pattern para eventos de dominio
    """
    
    def __init__(
        self,
        notification_service: NotificationService,
        audit_service: Optional[AuditService] = None,
        metrics_service: Optional[MetricsService] = None
    ):
        self._notification_service = notification_service
        self._audit_service = audit_service
        self._metrics_service = metrics_service
        self._logger = logging.getLogger(self.__class__.__name__)
    
    def handle(self, event: DomainEvent) -> None:
        """
        Punto de entrada principal para manejar eventos
        Delega a métodos específicos según el tipo de evento
        """
        try:
            if isinstance(event, VMProvisioningStarted):
                self._handle_provisioning_started(event)
            elif isinstance(event, VMProvisioningCompleted):
                self._handle_provisioning_completed(event)
            elif isinstance(event, VMProvisioningFailed):
                self._handle_provisioning_failed(event)
            elif isinstance(event, VMStatusChanged):
                self._handle_status_changed(event)
            elif isinstance(event, VMTerminated):
                self._handle_vm_terminated(event)
            else:
                self._logger.debug(f"Evento no manejado: {event.__class__.__name__}")
                
        except Exception as e:
            self._logger.error(f"Error manejando evento {event.__class__.__name__}: {e}")
            # No re-lanzar la excepción para evitar fallos en cadena
    
    def _handle_provisioning_started(self, event: VMProvisioningStarted) -> None:
        """Maneja evento de inicio de aprovisionamiento"""
        self._logger.info(f"Iniciando aprovisionamiento de VM {event.vm_id.value}")
        
        # Auditoría
        if self._audit_service:
            self._audit_service.log_action(
                action="vm_provisioning_started",
                user=event.requested_by,
                resource_type="virtual_machine",
                resource_id=event.vm_id.value,
                details={
                    'provider': event.provider,
                    'attempt_number': event.attempt_number,
                    'event_id': event.event_id
                }
            )
        
        # Métricas
        if self._metrics_service:
            self._metrics_service.increment_counter(
                "vm_provisioning_started_total",
                {"provider": event.provider}
            )
        
        # Notificación opcional para intentos > 1
        if event.attempt_number > 1:
            self._notification_service.send_notification(
                f"Reintentando aprovisionamiento de VM {event.vm_id.value} (intento {event.attempt_number})",
                event.requested_by,
                "warning"
            )
    
    def _handle_provisioning_completed(self, event: VMProvisioningCompleted) -> None:
        """Maneja evento de aprovisionamiento completado"""
        self._logger.info(f"VM {event.vm_id.value} aprovisionada exitosamente")
        
        # Notificación de éxito
        message = (
            f"✅ VM {event.vm_id.value} aprovisionada exitosamente en {event.provider}. "
            f"Costo: ${event.actual_cost.amount} {event.actual_cost.currency}. "
            f"ID del proveedor: {event.provider_vm_id}"
        )
        
        # Determinar el tipo de notificación basado en el costo
        notification_type = "info"
        if event.actual_cost.amount > 100:
            notification_type = "warning"  # Costo alto
        
        self._notification_service.send_notification(
            message,
            "system",  # Se podría obtener del contexto
            notification_type
        )
        
        # Auditoría
        if self._audit_service:
            self._audit_service.log_action(
                action="vm_provisioning_completed",
                user="system",
                resource_type="virtual_machine",
                resource_id=event.vm_id.value,
                details={
                    'provider': event.provider,
                    'provider_vm_id': event.provider_vm_id,
                    'actual_cost': float(event.actual_cost.amount),
                    'currency': event.actual_cost.currency,
                    'event_id': event.event_id
                }
            )
        
        # Métricas
        if self._metrics_service:
            self._metrics_service.increment_counter(
                "vm_provisioning_completed_total",
                {"provider": event.provider, "status": "success"}
            )
            
            self._metrics_service.record_histogram(
                "vm_provisioning_cost",
                float(event.actual_cost.amount),
                {"provider": event.provider, "currency": event.actual_cost.currency}
            )
    
    def _handle_provisioning_failed(self, event: VMProvisioningFailed) -> None:
        """Maneja evento de aprovisionamiento fallido"""
        self._logger.error(f"Falló aprovisionamiento de VM {event.vm_id.value}: {event.reason}")
        
        # Notificación de error
        message = (
            f"❌ Error aprovisionando VM {event.vm_id.value} en {event.provider}. "
            f"Razón: {event.reason}"
        )
        
        if event.error_code:
            message += f" (Código: {event.error_code})"
        
        if event.attempt_number > 1:
            message += f" (Intento {event.attempt_number})"
        
        self._notification_service.send_notification(
            message,
            "system",
            "error"
        )
        
        # Auditoría
        if self._audit_service:
            self._audit_service.log_action(
                action="vm_provisioning_failed",
                user="system",
                resource_type="virtual_machine",
                resource_id=event.vm_id.value,
                details={
                    'provider': event.provider,
                    'reason': event.reason,
                    'error_code': event.error_code,
                    'attempt_number': event.attempt_number,
                    'event_id': event.event_id
                }
            )
        
        # Métricas
        if self._metrics_service:
            self._metrics_service.increment_counter(
                "vm_provisioning_failed_total",
                {
                    "provider": event.provider,
                    "error_code": event.error_code or "unknown",
                    "attempt_number": str(event.attempt_number)
                }
            )
    
    def _handle_status_changed(self, event: VMStatusChanged) -> None:
        """Maneja evento de cambio de estado"""
        self._logger.info(
            f"VM {event.vm_id.value} cambió estado: {event.old_status.value} → {event.new_status.value}"
        )
        
        # Auditoría
        if self._audit_service:
            self._audit_service.log_action(
                action="vm_status_changed",
                user="system",
                resource_type="virtual_machine",
                resource_id=event.vm_id.value,
                details={
                    'old_status': event.old_status.value,
                    'new_status': event.new_status.value,
                    'event_id': event.event_id
                }
            )
        
        # Métricas de estado
        if self._metrics_service:
            self._metrics_service.increment_counter(
                "vm_status_changes_total",
                {
                    "old_status": event.old_status.value,
                    "new_status": event.new_status.value
                }
            )
            
            # Gauge del estado actual
            self._metrics_service.set_gauge(
                f"vm_status_{event.new_status.value.lower()}",
                1,
                {"vm_id": event.vm_id.value}
            )
    
    def _handle_vm_terminated(self, event: VMTerminated) -> None:
        """Maneja evento de VM terminada"""
        self._logger.info(f"VM {event.vm_id.value} terminada: {event.reason}")
        
        # Notificación
        message = (
            f"🔹 VM {event.vm_id.value} terminada en {event.provider}. "
            f"Razón: {event.reason}. "
            f"Costo final: ${event.final_cost.amount} {event.final_cost.currency}"
        )
        
        self._notification_service.send_notification(
            message,
            "system",
            "info"
        )
        
        # Auditoría
        if self._audit_service:
            self._audit_service.log_action(
                action="vm_terminated",
                user="system",
                resource_type="virtual_machine",
                resource_id=event.vm_id.value,
                details={
                    'provider': event.provider,
                    'reason': event.reason,
                    'final_cost': float(event.final_cost.amount),
                    'currency': event.final_cost.currency,
                    'event_id': event.event_id
                }
            )
        
        # Métricas
        if self._metrics_service:
            self._metrics_service.increment_counter(
                "vm_terminated_total",
                {"provider": event.provider}
            )
            
            self._metrics_service.record_histogram(
                "vm_final_cost",
                float(event.final_cost.amount),
                {"provider": event.provider, "currency": event.final_cost.currency}
            )
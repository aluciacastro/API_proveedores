# src/infrastructure/services/notification_service.py
"""
Notification Service Implementation
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime

from application.ports.services import NotificationService

class LoggingNotificationService(NotificationService):
    """
    Implementación de logging para el servicio de notificaciones
    Útil para desarrollo - en producción se usaría SMTP, Slack API, etc.
    """
    
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        self._notification_history: list = []
    
    def send_notification(
        self, 
        message: str, 
        recipient: str,
        notification_type: str = "info",
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Envía una notificación"""
        try:
            notification = {
                'timestamp': datetime.now().isoformat(),
                'recipient': recipient,
                'type': notification_type,
                'message': message,
                'metadata': metadata or {}
            }
            
            self._notification_history.append(notification)
            
            # Log según el tipo
            log_message = f"Notificación [{notification_type.upper()}] para {recipient}: {message}"
            
            if notification_type == "error":
                self._logger.error(log_message)
            elif notification_type == "warning":
                self._logger.warning(log_message)
            else:
                self._logger.info(log_message)
            
            return True
            
        except Exception as e:
            self._logger.error(f"Error enviando notificación: {e}")
            return False
    
    def send_email(
        self,
        subject: str,
        body: str,
        recipient: str,
        html_body: Optional[str] = None
    ) -> bool:
        """Envía un email (simulado con logging)"""
        try:
            self._logger.info(f"EMAIL TO: {recipient}")
            self._logger.info(f"EMAIL SUBJECT: {subject}")
            self._logger.info(f"EMAIL BODY: {body}")
            if html_body:
                self._logger.debug(f"EMAIL HTML: {html_body}")
            
            # Guardar en historial
            self._notification_history.append({
                'timestamp': datetime.now().isoformat(),
                'type': 'email',
                'recipient': recipient,
                'subject': subject,
                'body': body
            })
            
            return True
            
        except Exception as e:
            self._logger.error(f"Error enviando email: {e}")
            return False
    
    def send_slack_message(
        self,
        message: str,
        channel: str,
        username: str = "MultiCloud Bot"
    ) -> bool:
        """Envía mensaje a Slack (simulado con logging)"""
        try:
            self._logger.info(f"SLACK [{channel}] @{username}: {message}")
            
            self._notification_history.append({
                'timestamp': datetime.now().isoformat(),
                'type': 'slack',
                'channel': channel,
                'username': username,
                'message': message
            })
            
            return True
            
        except Exception as e:
            self._logger.error(f"Error enviando mensaje Slack: {e}")
            return False
    
    def get_notification_history(self) -> list:
        """Obtiene el historial de notificaciones"""
        return self._notification_history.copy()
    
    def clear_history(self) -> None:
        """Limpia el historial (útil para testing)"""
        count = len(self._notification_history)
        self._notification_history.clear()
        self._logger.info(f"Historial de notificaciones limpiado: {count} elementos")

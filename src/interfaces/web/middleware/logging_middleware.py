"""
Logging middleware for Flask
"""

import time
import logging
from flask import request, g
from functools import wraps

logger = logging.getLogger(__name__)

def log_requests(app):
    """Add request logging to Flask app"""
    
    @app.before_request
    def start_timer():
        g.start_time = time.time()
    
    @app.after_request
    def log_request(response):
        duration = time.time() - g.start_time
        
        logger.info(
            f"{request.method} {request.path} - "
            f"Status: {response.status_code} - "
            f"Duration: {duration:.3f}s - "
            f"IP: {request.remote_addr}"
        )
        
        return response
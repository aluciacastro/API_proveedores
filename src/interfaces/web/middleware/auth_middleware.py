"""
Authentication middleware for Flask
"""

from functools import wraps
from flask import request, jsonify
import jwt
from datetime import datetime, timezone

def require_auth(f):
    """Decorator for requiring authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        try:
            # Remove 'Bearer ' prefix if present
            if token.startswith('Bearer '):
                token = token[7:]
            
            # In production, you'd validate the JWT token here
            # For demo purposes, we'll just check if it's not empty
            if not token or token == 'invalid':
                return jsonify({'error': 'Invalid token'}), 401
                
            # Add user info to request context
            request.user = {'id': 'user123', 'email': 'user@example.com'}
            
        except Exception as e:
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(*args, **kwargs)
    
    return decorated_function

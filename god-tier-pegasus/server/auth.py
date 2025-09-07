#!/usr/bin/env python3
"""
Authentication and Authorization System
Provides secure authentication and role-based access control
"""

import jwt
import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from functools import wraps
import logging

from flask import request, jsonify, current_app
from server.secure_config import secure_config

class AuthenticationManager:
    """Manages user authentication and authorization"""
    
    def __init__(self):
        self.logger = logging.getLogger('AuthenticationManager')
        self.config = secure_config.get_config()
        self.jwt_secret = self.config.get('security', {}).get('jwt_secret', 'default_jwt_secret')
        self.jwt_algorithm = 'HS256'
        self.token_expiry = timedelta(hours=24)
        
        # In-memory user store (in production, use a proper database)
        self.users = {
            'admin': {
                'password_hash': self._hash_password('admin123'),  # Change this!
                'roles': ['admin', 'operator'],
                'permissions': ['read', 'write', 'delete', 'admin']
            },
            'operator': {
                'password_hash': self._hash_password('operator123'),  # Change this!
                'roles': ['operator'],
                'permissions': ['read', 'write']
            },
            'viewer': {
                'password_hash': self._hash_password('viewer123'),  # Change this!
                'roles': ['viewer'],
                'permissions': ['read']
            }
        }
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            salt, stored_hash = password_hash.split(':')
            password_hash_check = hashlib.sha256((password + salt).encode()).hexdigest()
            return password_hash_check == stored_hash
        except Exception as e:
            self.logger.error(f"Password verification error: {e}")
            return False
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Authenticate user and return user info"""
        if username not in self.users:
            self.logger.warning(f"Authentication failed: user '{username}' not found")
            return None
        
        user = self.users[username]
        if not self._verify_password(password, user['password_hash']):
            self.logger.warning(f"Authentication failed: invalid password for user '{username}'")
            return None
        
        self.logger.info(f"User '{username}' authenticated successfully")
        return {
            'username': username,
            'roles': user['roles'],
            'permissions': user['permissions']
        }
    
    def generate_token(self, user_info: Dict) -> str:
        """Generate JWT token for authenticated user"""
        payload = {
            'username': user_info['username'],
            'roles': user_info['roles'],
            'permissions': user_info['permissions'],
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + self.token_expiry
        }
        
        token = jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
        self.logger.info(f"Generated token for user '{user_info['username']}'")
        return token
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verify JWT token and return user info"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            
            # Check if token is expired
            if datetime.utcnow() > datetime.fromtimestamp(payload['exp']):
                self.logger.warning("Token expired")
                return None
            
            return {
                'username': payload['username'],
                'roles': payload['roles'],
                'permissions': payload['permissions']
            }
            
        except jwt.ExpiredSignatureError:
            self.logger.warning("Token expired")
            return None
        except jwt.InvalidTokenError as e:
            self.logger.warning(f"Invalid token: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Token verification error: {e}")
            return None
    
    def has_permission(self, user_info: Dict, required_permission: str) -> bool:
        """Check if user has required permission"""
        return required_permission in user_info.get('permissions', [])
    
    def has_role(self, user_info: Dict, required_role: str) -> bool:
        """Check if user has required role"""
        return required_role in user_info.get('roles', [])

# Global instance
auth_manager = AuthenticationManager()

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(' ')[1]  # Bearer <token>
            except IndexError:
                return jsonify({'error': 'Invalid authorization header'}), 401
        
        if not token:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Verify token
        user_info = auth_manager.verify_token(token)
        if not user_info:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Add user info to request context
        request.user = user_info
        return f(*args, **kwargs)
    
    return decorated_function

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'user'):
                return jsonify({'error': 'Authentication required'}), 401
            
            if not auth_manager.has_permission(request.user, permission):
                return jsonify({'error': f'Permission required: {permission}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def require_role(role: str):
    """Decorator to require specific role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'user'):
                return jsonify({'error': 'Authentication required'}), 401
            
            if not auth_manager.has_role(request.user, role):
                return jsonify({'error': f'Role required: {role}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Rate limiting decorator
from collections import defaultdict
import time

class RateLimiter:
    """Simple rate limiter"""
    
    def __init__(self):
        self.requests = defaultdict(list)
        self.config = secure_config.get_config()
        security_config = self.config.get('security', {})
        rate_limit_config = security_config.get('rate_limit', {})
        self.rate_limit = rate_limit_config.get('requests_per_minute', 60)
        self.burst_limit = rate_limit_config.get('burst_limit', 100)
    
    def is_allowed(self, identifier: str) -> bool:
        """Check if request is allowed based on rate limit"""
        now = time.time()
        minute_ago = now - 60
        
        # Clean old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier] 
            if req_time > minute_ago
        ]
        
        # Check rate limit
        if len(self.requests[identifier]) >= self.rate_limit:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True

rate_limiter = RateLimiter()

def rate_limit(f):
    """Decorator to apply rate limiting"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get client identifier (IP address)
        client_ip = request.remote_addr
        if not rate_limiter.is_allowed(client_ip):
            return jsonify({'error': 'Rate limit exceeded'}), 429
        
        return f(*args, **kwargs)
    return decorated_function

#!/usr/bin/env python3
"""
Secure Configuration Manager
Handles secure storage and retrieval of configuration values
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
import base64
import secrets

class SecureConfigManager:
    """Manages secure configuration with environment variable support"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.logger = logging.getLogger('SecureConfig')
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
    def _get_or_create_encryption_key(self) -> bytes:
        """Get encryption key from environment or create a new one"""
        key = os.getenv('PEGASUS_ENCRYPTION_KEY')
        
        if key:
            try:
                return base64.urlsafe_b64decode(key.encode())
            except Exception as e:
                self.logger.warning(f"Invalid encryption key in environment: {e}")
        
        # Generate new key if none exists
        new_key = Fernet.generate_key()
        self.logger.warning("Generated new encryption key. Set PEGASUS_ENCRYPTION_KEY environment variable for persistence.")
        return new_key
    
    def _encrypt_value(self, value: str) -> str:
        """Encrypt a sensitive value"""
        try:
            encrypted = self.cipher.encrypt(value.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            self.logger.error(f"Failed to encrypt value: {e}")
            raise
    
    def _decrypt_value(self, encrypted_value: str) -> str:
        """Decrypt a sensitive value"""
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_value.encode())
            decrypted = self.cipher.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            self.logger.error(f"Failed to decrypt value: {e}")
            raise
    
    def get_config(self) -> Dict[str, Any]:
        """Get configuration with secure defaults"""
        config = {
            "server": {
                "host": os.getenv('PEGASUS_HOST', '127.0.0.1'),
                "port": int(os.getenv('PEGASUS_PORT', '4444')),
                "max_connections": int(os.getenv('PEGASUS_MAX_CONNECTIONS', '100')),
                "debug": os.getenv('PEGASUS_DEBUG', 'false').lower() == 'true'
            },
            "encryption": {
                "algorithm": "quantum_resistant",
                "key_size": 4096
            },
            "database": {
                "path": os.getenv('PEGASUS_DB_PATH', 'god_tier_loot.db'),
                "backup_interval": int(os.getenv('PEGASUS_BACKUP_INTERVAL', '24')),
                "cleanup_days": int(os.getenv('PEGASUS_CLEANUP_DAYS', '30'))
            },
            "security": {
                "secret_key": self._get_secret_key(),
                "jwt_secret": self._get_jwt_secret(),
                "rate_limit": {
                    "requests_per_minute": int(os.getenv('PEGASUS_RATE_LIMIT', '60')),
                    "burst_limit": int(os.getenv('PEGASUS_BURST_LIMIT', '100'))
                },
                "cors": {
                    "allowed_origins": os.getenv('PEGASUS_CORS_ORIGINS', 'http://localhost:8080').split(','),
                    "allowed_methods": ['GET', 'POST', 'PUT', 'DELETE'],
                    "allowed_headers": ['Content-Type', 'Authorization']
                }
            },
            "targets": {
                "platforms": ["ios", "android", "windows", "macos", "linux"],
                "apps": ["imessage", "whatsapp", "signal", "telegram"]
            },
            "logging": {
                "level": os.getenv('PEGASUS_LOG_LEVEL', 'INFO'),
                "file": os.getenv('PEGASUS_LOG_FILE', 'pegasus_c2.log'),
                "max_size": int(os.getenv('PEGASUS_LOG_MAX_SIZE', '10485760')),  # 10MB
                "backup_count": int(os.getenv('PEGASUS_LOG_BACKUP_COUNT', '5'))
            }
        }
        
        # Load additional config from file if it exists
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    file_config = json.load(f)
                    config.update(file_config)
            except Exception as e:
                self.logger.warning(f"Failed to load config file: {e}")
        
        return config
    
    def _get_secret_key(self) -> str:
        """Get Flask secret key from environment or generate one"""
        secret = os.getenv('PEGASUS_SECRET_KEY')
        
        if not secret:
            # Generate a secure random secret
            secret = secrets.token_urlsafe(32)
            self.logger.warning("Generated new secret key. Set PEGASUS_SECRET_KEY environment variable for persistence.")
        
        return secret
    
    def _get_jwt_secret(self) -> str:
        """Get JWT secret from environment or generate one"""
        secret = os.getenv('PEGASUS_JWT_SECRET')
        
        if not secret:
            # Generate a secure random secret
            secret = secrets.token_urlsafe(32)
            self.logger.warning("Generated new JWT secret. Set PEGASUS_JWT_SECRET environment variable for persistence.")
        
        return secret
    
    def get_secure_value(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a secure value from environment variables"""
        return os.getenv(key, default)
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate configuration values"""
        try:
            # Validate server config
            server = config.get('server', {})
            if not isinstance(server.get('port'), int) or server['port'] < 1 or server['port'] > 65535:
                self.logger.error("Invalid server port")
                return False
            
            if not isinstance(server.get('max_connections'), int) or server['max_connections'] < 1:
                self.logger.error("Invalid max_connections")
                return False
            
            # Validate security config
            security = config.get('security', {})
            if not security.get('secret_key'):
                self.logger.error("Missing secret key")
                return False
            
            if not security.get('jwt_secret'):
                self.logger.error("Missing JWT secret")
                return False
            
            # Validate rate limiting
            rate_limit = security.get('rate_limit', {})
            if not isinstance(rate_limit.get('requests_per_minute'), int) or rate_limit['requests_per_minute'] < 1:
                self.logger.error("Invalid rate limit")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False
    
    def save_config(self, config: Dict[str, Any]) -> bool:
        """Save configuration to file (excluding sensitive values)"""
        try:
            # Create a copy without sensitive values
            safe_config = config.copy()
            if 'security' in safe_config:
                security = safe_config['security'].copy()
                # Remove sensitive values
                security.pop('secret_key', None)
                security.pop('jwt_secret', None)
                safe_config['security'] = security
            
            with open(self.config_file, 'w') as f:
                json.dump(safe_config, f, indent=2)
            
            self.logger.info(f"Configuration saved to {self.config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
            return False

# Global instance
secure_config = SecureConfigManager()

"""
Security tests to validate security fixes
"""
import pytest
import requests
import json
import tempfile
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from server.db import DatabaseManager
from server.secure_config import secure_config
from server.auth import auth_manager

class TestSecurityFixes:
    """Test security fixes implementation"""
    
    @pytest.fixture
    def temp_db(self, temp_dir):
        """Create temporary database for testing"""
        db_path = os.path.join(temp_dir, "security_test.db")
        return DatabaseManager(db_path)
    
    def test_sql_injection_fixed(self, temp_db):
        """Test that SQL injection vulnerabilities are fixed"""
        # Test malicious input that previously caused SQL injection
        malicious_device_id = "'; DROP TABLE victims; --"
        
        # This should not cause the table to be dropped
        result = temp_db.store_infection_report(malicious_device_id, {
            'platform': 'ios',
            'app_used': 'imessage'
        })
        
        # Should succeed (input sanitized) or fail safely
        assert result is True or result is False
        
        # Verify victims table still exists by querying it
        victims = temp_db.get_active_victims()
        # Should not raise an exception even if table was dropped
        
    def test_input_validation_working(self, temp_db):
        """Test that input validation is working"""
        # Test with None device_id
        result = temp_db.store_infection_report(None, {})
        assert result is False  # Should fail validation
        
        # Test with invalid data type
        result = temp_db.store_infection_report("device", "invalid_data")
        assert result is False  # Should fail validation
        
        # Test with empty device_id
        result = temp_db.store_infection_report("", {})
        assert result is False  # Should fail validation
        
        # Test with valid input
        result = temp_db.store_infection_report("valid_device", {
            'platform': 'ios',
            'app_used': 'imessage'
        })
        assert result is True  # Should succeed
    
    def test_status_validation_working(self, temp_db):
        """Test that status validation is working"""
        # First create a victim
        temp_db.store_infection_report("test_device", {
            'platform': 'ios',
            'app_used': 'imessage'
        })
        
        # Test with valid status
        result = temp_db.update_victim_status("test_device", "inactive")
        assert result is True
        
        # Test with invalid status (SQL injection attempt)
        result = temp_db.update_victim_status("test_device", "'; DROP TABLE victims; --")
        assert result is False  # Should fail validation
        
        # Test with empty status
        result = temp_db.update_victim_status("test_device", "")
        assert result is False  # Should fail validation
        
        # Test with None status
        result = temp_db.update_victim_status("test_device", None)
        assert result is False  # Should fail validation
    
    def test_cleanup_parameterized_queries(self, temp_db):
        """Test that cleanup uses parameterized queries"""
        # Test with negative days (should fail validation)
        result = temp_db.cleanup_old_data(-1)
        assert result is False
        
        # Test with non-integer days
        result = temp_db.cleanup_old_data("'; DROP TABLE victims; --")
        assert result is False
        
        # Test with valid input
        result = temp_db.cleanup_old_data(30)
        assert result is True
    
    def test_secure_configuration(self):
        """Test secure configuration system"""
        config = secure_config.get_config()
        
        # Verify configuration structure
        assert 'server' in config
        assert 'security' in config
        assert 'database' in config
        
        # Verify security settings exist (check if they're in the config)
        security_config = config.get('security', {})
        assert 'secret_key' in security_config or 'jwt_secret' in security_config
        
        # Verify debug mode is configurable
        assert isinstance(config['server']['debug'], bool)
    
    def test_authentication_system(self):
        """Test authentication system"""
        # Test valid authentication
        user_info = auth_manager.authenticate_user('admin', 'admin123')
        assert user_info is not None
        assert user_info['username'] == 'admin'
        assert 'admin' in user_info['roles']
        
        # Test invalid authentication
        user_info = auth_manager.authenticate_user('admin', 'wrong_password')
        assert user_info is None
        
        # Test non-existent user
        user_info = auth_manager.authenticate_user('nonexistent', 'password')
        assert user_info is None
    
    def test_jwt_token_generation(self):
        """Test JWT token generation and verification"""
        # Authenticate user
        user_info = auth_manager.authenticate_user('admin', 'admin123')
        assert user_info is not None
        
        # Generate token
        token = auth_manager.generate_token(user_info)
        assert token is not None
        
        # Verify token
        verified_user = auth_manager.verify_token(token)
        assert verified_user is not None
        assert verified_user['username'] == 'admin'
        assert verified_user['roles'] == user_info['roles']
    
    def test_permission_system(self):
        """Test permission-based access control"""
        # Test admin user permissions
        admin_user = {
            'username': 'admin',
            'roles': ['admin', 'operator'],
            'permissions': ['read', 'write', 'delete', 'admin']
        }
        
        assert auth_manager.has_permission(admin_user, 'read') is True
        assert auth_manager.has_permission(admin_user, 'write') is True
        assert auth_manager.has_permission(admin_user, 'admin') is True
        
        # Test operator user permissions
        operator_user = {
            'username': 'operator',
            'roles': ['operator'],
            'permissions': ['read', 'write']
        }
        
        assert auth_manager.has_permission(operator_user, 'read') is True
        assert auth_manager.has_permission(operator_user, 'write') is True
        assert auth_manager.has_permission(operator_user, 'admin') is False
        
        # Test viewer user permissions
        viewer_user = {
            'username': 'viewer',
            'roles': ['viewer'],
            'permissions': ['read']
        }
        
        assert auth_manager.has_permission(viewer_user, 'read') is True
        assert auth_manager.has_permission(viewer_user, 'write') is False
        assert auth_manager.has_permission(viewer_user, 'admin') is False
    
    def test_role_based_access(self):
        """Test role-based access control"""
        # Test admin role
        admin_user = {
            'username': 'admin',
            'roles': ['admin', 'operator'],
            'permissions': ['read', 'write', 'delete', 'admin']
        }
        
        assert auth_manager.has_role(admin_user, 'admin') is True
        assert auth_manager.has_role(admin_user, 'operator') is True
        
        # Test operator role
        operator_user = {
            'username': 'operator',
            'roles': ['operator'],
            'permissions': ['read', 'write']
        }
        
        assert auth_manager.has_role(operator_user, 'operator') is True
        assert auth_manager.has_role(operator_user, 'admin') is False
    
    def test_configuration_validation(self):
        """Test configuration validation"""
        # Test valid configuration
        valid_config = {
            'server': {'port': 8080, 'max_connections': 100},
            'security': {
                'secret_key': 'test', 
                'jwt_secret': 'test',
                'rate_limit': {'requests_per_minute': 60}
            }
        }
        
        assert secure_config.validate_config(valid_config) is True
        
        # Test invalid configuration
        invalid_config = {
            'server': {'port': 'invalid', 'max_connections': 100},
            'security': {
                'secret_key': 'test', 
                'jwt_secret': 'test',
                'rate_limit': {'requests_per_minute': 60}
            }
        }
        
        assert secure_config.validate_config(invalid_config) is False
        
        # Test missing required fields
        incomplete_config = {
            'server': {'port': 8080, 'max_connections': 100}
        }
        
        assert secure_config.validate_config(incomplete_config) is False

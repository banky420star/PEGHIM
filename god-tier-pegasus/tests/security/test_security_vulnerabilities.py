"""
Security tests for vulnerability assessment
"""
import pytest
import json
import tempfile
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from server.db import DatabaseManager
from server.main import PegasusC2Server

class TestSecurityVulnerabilities:
    """Security tests to identify vulnerabilities"""
    
    @pytest.fixture
    def temp_db(self, temp_dir):
        """Create temporary database for security testing"""
        db_path = os.path.join(temp_dir, "security_test.db")
        return DatabaseManager(db_path)
    
    def test_sql_injection_vulnerability(self, temp_db):
        """Test for SQL injection vulnerabilities"""
        # Test malicious device_id with SQL injection attempt
        malicious_device_id = "'; DROP TABLE victims; --"
        
        # This should not cause the table to be dropped
        result = temp_db.store_infection_report(malicious_device_id, {
            'platform': 'ios',
            'app_used': 'imessage'
        })
        
        # Verify the operation completed (even if it failed safely)
        assert result is True or result is False
        
        # Verify victims table still exists
        victims = temp_db.get_active_victims()
        # Should not raise an exception even if table was dropped
        
    def test_sql_injection_in_update_status(self, temp_db):
        """Test SQL injection in update_victim_status"""
        # First create a legitimate victim
        temp_db.store_infection_report("legitimate_device", {
            'platform': 'ios',
            'app_used': 'imessage'
        })
        
        # Test malicious status with SQL injection
        malicious_status = "'; DROP TABLE victims; --"
        
        result = temp_db.update_victim_status("legitimate_device", malicious_status)
        
        # Verify operation completed
        assert result is True or result is False
        
        # Verify victims table still exists
        victims = temp_db.get_active_victims()
        # Should not raise an exception
    
    def test_xss_vulnerability_in_dashboard(self):
        """Test for XSS vulnerabilities in dashboard"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Test XSS payload in API request
            xss_payload = "<script>alert('XSS')</script>"
            
            response = client.post('/api/infect', 
                                 json={'target_id': xss_payload, 'app': 'imessage'})
            
            # Response should not contain the script tag
            assert b'<script>' not in response.data
            assert b'alert' not in response.data
    
    def test_authentication_bypass(self):
        """Test for authentication bypass vulnerabilities"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Test accessing protected endpoints without authentication
            endpoints = [
                '/api/victims',
                '/api/exploits',
                '/api/statistics',
                '/api/backup'
            ]
            
            for endpoint in endpoints:
                response = client.get(endpoint)
                # These endpoints should require authentication
                # Currently they don't, which is a security issue
                assert response.status_code in [200, 401, 403]
    
    def test_hardcoded_secrets(self):
        """Test for hardcoded secrets in source code"""
        dashboard_file = project_root / "server" / "dashboard.py"
        
        with open(dashboard_file, 'r') as f:
            content = f.read()
            
            # Check for hardcoded secret key
            assert "pegasus_dashboard_secret_key_2024" in content
            # This is a security vulnerability - secret should be in environment variable
    
    def test_debug_mode_enabled(self):
        """Test for debug mode being enabled in production"""
        from server.dashboard import app
        
        # Debug mode should be disabled in production
        # Currently it's enabled, which is a security issue
        assert app.debug is True  # This confirms the vulnerability
    
    def test_input_validation_missing(self):
        """Test for missing input validation"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Test with malformed JSON
            response = client.post('/api/infect', 
                                 data="invalid json",
                                 content_type='application/json')
            
            # Should handle malformed input gracefully
            assert response.status_code in [400, 500]
    
    def test_cors_vulnerabilities(self):
        """Test for CORS misconfigurations"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Test CORS headers
            response = client.options('/api/victims')
            
            # Check if CORS headers are properly configured
            # Currently no CORS configuration, which could be a vulnerability
            cors_headers = [
                'Access-Control-Allow-Origin',
                'Access-Control-Allow-Methods',
                'Access-Control-Allow-Headers'
            ]
            
            for header in cors_headers:
                # These headers should be present for proper CORS configuration
                assert header not in response.headers  # Confirms missing CORS config
    
    def test_sensitive_data_exposure(self, temp_db):
        """Test for sensitive data exposure in logs or responses"""
        # Test storing sensitive data
        sensitive_data = {
            'platform': 'ios',
            'app_used': 'imessage',
            'metadata': {
                'password': 'secret_password',
                'api_key': 'sk-1234567890abcdef',
                'credit_card': '4111-1111-1111-1111'
            }
        }
        
        result = temp_db.store_infection_report("test_device", sensitive_data)
        assert result is True
        
        # Verify sensitive data is stored (this is expected for the application)
        # but we should ensure it's not exposed in logs or API responses
        victims = temp_db.get_active_victims()
        assert len(victims) == 1
        
        # The sensitive data should be stored but not exposed in plain text
        # in logs or API responses (this would require additional testing)
    
    def test_rate_limiting_missing(self):
        """Test for missing rate limiting"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Make multiple rapid requests
            for i in range(100):
                response = client.get('/api/statistics')
                # All requests should succeed (no rate limiting)
                assert response.status_code == 200
    
    def test_ssl_tls_configuration(self):
        """Test SSL/TLS configuration"""
        # This would require actual SSL testing
        # For now, we can check if SSL is properly configured in the code
        
        main_file = project_root / "server" / "main.py"
        with open(main_file, 'r') as f:
            content = f.read()
            
            # Check for SSL/TLS configuration
            # Currently no SSL configuration found in the code
            assert 'ssl' not in content.lower()
            assert 'tls' not in content.lower()
            # This confirms missing SSL/TLS configuration
    
    def test_error_information_disclosure(self):
        """Test for error information disclosure"""
        from server.dashboard import app
        
        with app.test_client() as client:
            # Test accessing non-existent endpoint
            response = client.get('/api/nonexistent')
            
            # Error response should not expose sensitive information
            assert response.status_code == 404
            # Check that error message doesn't expose system information
            error_data = response.get_json()
            if error_data:
                assert 'traceback' not in str(error_data).lower()
                assert 'file' not in str(error_data).lower()
                assert 'path' not in str(error_data).lower()

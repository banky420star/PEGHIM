"""
Unit tests for DatabaseManager
"""
import pytest
import tempfile
import os
import json
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from server.db import DatabaseManager

class TestDatabaseManager:
    """Test cases for DatabaseManager class"""
    
    @pytest.fixture
    def temp_db(self, temp_dir):
        """Create a temporary database for testing"""
        db_path = os.path.join(temp_dir, "test.db")
        return DatabaseManager(db_path)
    
    def test_database_initialization(self, temp_db):
        """Test database initialization creates required tables"""
        # Check if database file exists
        assert os.path.exists(temp_db.db_path)
        
        # Verify tables exist by checking if we can query them
        with temp_db.lock:
            import sqlite3
            conn = sqlite3.connect(temp_db.db_path)
            cursor = conn.cursor()
            
            # Check victims table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='victims'")
            assert cursor.fetchone() is not None
            
            # Check streams table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='streams'")
            assert cursor.fetchone() is not None
            
            # Check biometrics table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='biometrics'")
            assert cursor.fetchone() is not None
            
            conn.close()
    
    def test_store_infection_report_new_victim(self, temp_db):
        """Test storing infection report for new victim"""
        device_id = "test_device_123"
        data = {
            'platform': 'ios',
            'app_used': 'imessage',
            'infection_method': 'zero_click',
            'capabilities': ['camera', 'microphone'],
            'location': {'lat': 40.7128, 'lng': -74.0060},
            'metadata': {'version': '1.0'}
        }
        
        result = temp_db.store_infection_report(device_id, data)
        assert result is True
        
        # Verify data was stored
        victims = temp_db.get_active_victims()
        assert len(victims) == 1
        assert victims[0]['device_id'] == device_id
        assert victims[0]['platform'] == 'ios'
    
    def test_store_infection_report_existing_victim(self, temp_db):
        """Test updating infection report for existing victim"""
        device_id = "test_device_123"
        initial_data = {
            'platform': 'ios',
            'app_used': 'imessage',
            'infection_method': 'zero_click',
            'capabilities': ['camera'],
            'location': {'lat': 40.7128, 'lng': -74.0060}
        }
        
        # Store initial data
        temp_db.store_infection_report(device_id, initial_data)
        
        # Update with new data
        updated_data = {
            'platform': 'ios',
            'app_used': 'imessage',
            'infection_method': 'zero_click',
            'capabilities': ['camera', 'microphone', 'location'],
            'location': {'lat': 40.7589, 'lng': -73.9851}
        }
        
        result = temp_db.store_infection_report(device_id, updated_data)
        assert result is True
        
        # Verify only one victim exists (updated, not duplicated)
        victims = temp_db.get_active_victims()
        assert len(victims) == 1
        assert len(victims[0]['capabilities']) == 3
    
    def test_store_exfiltrated_data(self, temp_db):
        """Test storing exfiltrated data"""
        device_id = "test_device_123"
        data = {
            'streams': [
                {'type': 'audio', 'data': b'audio_data'},
                {'type': 'video', 'data': b'video_data'}
            ],
            'biometrics': [
                {'type': 'fingerprint', 'data': b'fingerprint_data', 'confidence': 0.95}
            ]
        }
        
        result = temp_db.store_exfiltrated_data(device_id, data)
        assert result is True
        
        # Verify streams were stored
        streams = temp_db.get_victim_streams(device_id)
        assert len(streams) == 2
        assert streams[0]['type'] == 'audio'
        assert streams[1]['type'] == 'video'
    
    def test_store_command_result(self, temp_db):
        """Test storing command execution result"""
        device_id = "test_device_123"
        data = {
            'command_type': 'get_contacts',
            'result': {'contacts': ['contact1', 'contact2']},
            'success': True
        }
        
        result = temp_db.store_command_result(device_id, data)
        assert result is True
    
    def test_get_statistics(self, temp_db):
        """Test getting database statistics"""
        # Add some test data
        temp_db.store_infection_report("device1", {'platform': 'ios'})
        temp_db.store_infection_report("device2", {'platform': 'android'})
        
        stats = temp_db.get_statistics()
        assert 'total_victims' in stats
        assert 'active_victims' in stats
        assert 'total_streams' in stats
        assert 'total_exploits' in stats
        assert stats['total_victims'] == 2
        assert stats['active_victims'] == 2
    
    def test_update_victim_status(self, temp_db):
        """Test updating victim status"""
        device_id = "test_device_123"
        temp_db.store_infection_report(device_id, {'platform': 'ios'})
        
        result = temp_db.update_victim_status(device_id, 'inactive')
        assert result is True
        
        # Verify status was updated
        victims = temp_db.get_active_victims()
        assert len(victims) == 0  # Should be 0 since status is now 'inactive'
    
    def test_cleanup_old_data(self, temp_db):
        """Test cleaning up old data"""
        result = temp_db.cleanup_old_data(0)  # Clean up all data
        assert result is True
    
    def test_backup_database(self, temp_db, temp_dir):
        """Test database backup functionality"""
        backup_path = os.path.join(temp_dir, "backup.db")
        result = temp_db.backup_database(backup_path)
        assert result is True
        assert os.path.exists(backup_path)
    
    def test_error_handling_invalid_data(self, temp_db):
        """Test error handling with invalid data"""
        # Test with None device_id - this should still work as the method doesn't validate device_id
        result = temp_db.store_infection_report(None, {})
        assert result is True  # The method currently accepts None device_id
        
        # Test with invalid data types - this should fail as the method expects a dict
        result = temp_db.store_infection_report("device", "invalid_data")
        assert result is False  # The method should fail with invalid data type
    
    def test_concurrent_access(self, temp_db):
        """Test thread safety with concurrent access"""
        import threading
        import time
        
        results = []
        
        def store_data(device_id):
            data = {'platform': 'ios', 'app_used': 'imessage'}
            result = temp_db.store_infection_report(device_id, data)
            results.append(result)
        
        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=store_data, args=(f"device_{i}",))
            threads.append(thread)
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify all operations succeeded
        assert len(results) == 5
        assert all(results)
        
        # Verify all victims were stored
        victims = temp_db.get_active_victims()
        assert len(victims) == 5

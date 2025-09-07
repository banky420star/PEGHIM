"""
Unit tests for PegasusC2Server
"""
import pytest
import asyncio
import json
import socket
from unittest.mock import Mock, patch, AsyncMock
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from server.main import PegasusC2Server

class TestPegasusC2Server:
    """Test cases for PegasusC2Server class"""
    
    @pytest.fixture
    def mock_config(self):
        """Mock configuration for testing"""
        return {
            "server": {
                "host": "127.0.0.1",
                "port": 4444,
                "max_connections": 100
            },
            "encryption": {
                "algorithm": "quantum_resistant",
                "key_size": 4096
            },
            "targets": {
                "platforms": ["ios", "android"],
                "apps": ["imessage", "whatsapp"]
            }
        }
    
    @pytest.fixture
    def server(self, mock_config, temp_dir):
        """Create server instance for testing"""
        with patch('server.main.DatabaseManager'), \
             patch('server.main.QuantumEncryption'), \
             patch('server.main.ExploitDatabase'), \
             patch('server.main.AIExploitMutator'):
            
            server = PegasusC2Server()
            server.config = mock_config
            server.db = Mock()
            server.encryption = Mock()
            server.exploit_db = Mock()
            server.ai_mutator = Mock()
            return server
    
    def test_server_initialization(self, server):
        """Test server initialization"""
        assert server.config is not None
        assert server.db is not None
        assert server.encryption is not None
        assert server.exploit_db is not None
        assert server.ai_mutator is not None
        assert server.active_connections == {}
        assert server.command_queue == {}
        assert server.running is False
    
    def test_load_config_file_not_found(self, server):
        """Test loading configuration when file doesn't exist"""
        with patch('builtins.open', side_effect=FileNotFoundError):
            config = server.load_config("nonexistent.json")
            assert config is not None
            assert "server" in config
            assert "encryption" in config
            assert "targets" in config
    
    def test_load_config_valid_file(self, server, temp_dir):
        """Test loading configuration from valid file"""
        config_file = os.path.join(temp_dir, "test_config.json")
        test_config = {
            "server": {"host": "0.0.0.0", "port": 8080},
            "encryption": {"algorithm": "test"},
            "targets": {"platforms": ["test"]}
        }
        
        with open(config_file, 'w') as f:
            json.dump(test_config, f)
        
        config = server.load_config(config_file)
        assert config == test_config
    
    def test_setup_logging(self, server):
        """Test logging setup"""
        server.setup_logging()
        assert server.logger is not None
        assert server.logger.name == 'PegasusC2'
    
    @pytest.mark.asyncio
    async def test_handle_client_connection(self, server):
        """Test handling client connection"""
        # Mock client socket
        mock_socket = Mock()
        mock_socket.recv.return_value = b''
        address = ("127.0.0.1", 12345)
        
        # Mock encryption methods
        server.encryption.encrypt.return_value = b'encrypted_data'
        server.encryption.decrypt.return_value = json.dumps({'type': 'heartbeat'})
        
        # Mock receive_data to return None (simulating connection close)
        server.receive_data = AsyncMock(return_value=None)
        
        # Test client handling
        await server.handle_client(mock_socket, address)
        
        # Verify handshake was sent
        server.encryption.encrypt.assert_called()
        mock_socket.send.assert_called()
    
    @pytest.mark.asyncio
    async def test_send_command(self, server):
        """Test sending command to client"""
        mock_socket = Mock()
        command = {'type': 'test_command', 'data': 'test_data'}
        
        server.encryption.encrypt.return_value = b'encrypted_command'
        
        await server.send_command(mock_socket, command)
        
        # Verify encryption was called
        server.encryption.encrypt.assert_called_once()
        
        # Verify socket send was called twice (length + data)
        assert mock_socket.send.call_count == 2
    
    @pytest.mark.asyncio
    async def test_receive_data(self, server):
        """Test receiving data from client"""
        mock_socket = Mock()
        
        # Mock socket responses
        mock_socket.recv.side_effect = [
            (4).to_bytes(4, byteorder='big'),  # Length
            b'encrypted_data'  # Data
        ]
        
        server.encryption.decrypt.return_value = json.dumps({'type': 'test'})
        
        result = await server.receive_data(mock_socket)
        
        assert result is not None
        assert result['type'] == 'test'
        server.encryption.decrypt.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_client_data_heartbeat(self, server):
        """Test processing heartbeat data"""
        client_id = "test_client"
        server.active_connections[client_id] = {
            'last_heartbeat': None,
            'status': 'unknown'
        }
        
        data = {'type': 'heartbeat', 'status': 'active'}
        
        await server.process_client_data(client_id, data)
        
        # Verify heartbeat was processed
        assert server.active_connections[client_id]['status'] == 'active'
        assert server.active_connections[client_id]['last_heartbeat'] is not None
    
    @pytest.mark.asyncio
    async def test_process_client_data_infection_report(self, server):
        """Test processing infection report"""
        client_id = "test_client"
        server.active_connections[client_id] = {}
        
        data = {
            'type': 'infection_report',
            'details': {'platform': 'ios', 'app': 'imessage'}
        }
        
        # Mock database method
        server.db.store_infection_report = Mock()
        
        await server.process_client_data(client_id, data)
        
        # Verify infection was processed
        assert server.stats['total_infections'] == 1
        server.db.store_infection_report.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_client_data_data_exfiltration(self, server):
        """Test processing data exfiltration"""
        client_id = "test_client"
        server.active_connections[client_id] = {}
        
        data = {
            'type': 'data_exfiltration',
            'data': {'contacts': ['contact1', 'contact2']}
        }
        
        # Mock database method
        server.db.store_exfiltrated_data = Mock()
        
        await server.process_client_data(client_id, data)
        
        # Verify data exfiltration was processed
        assert server.stats['data_exfiltrated'] > 0
        server.db.store_exfiltrated_data.assert_called_once()
    
    def test_queue_command(self, server):
        """Test queuing command for client"""
        client_id = "test_client"
        command = {'type': 'test_command'}
        
        server.queue_command(client_id, command)
        
        # Verify command was queued
        assert client_id in server.command_queue
        assert len(server.command_queue[client_id]) == 1
        assert server.command_queue[client_id][0] == command
    
    def test_get_statistics(self, server):
        """Test getting server statistics"""
        server.active_connections = {'client1': {}, 'client2': {}}
        server.command_queue = {'client1': [{'cmd': 'test'}]}
        server.start_time = 1000
        
        with patch('time.time', return_value=2000):
            stats = server.get_statistics()
            
            assert 'uptime' in stats
            assert 'active_connections' in stats
            assert 'queued_commands' in stats
            assert stats['active_connections'] == 2
            assert stats['queued_commands'] == 1
            assert stats['uptime'] == 1000
    
    def test_cleanup(self, server):
        """Test server cleanup"""
        # Add some mock connections
        server.active_connections = {'client1': {'socket': Mock()}}
        server.server_socket = Mock()
        
        server.cleanup()
        
        # Verify cleanup was performed
        assert server.running is False
        server.server_socket.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_monitor_connections_cleanup_dead(self, server):
        """Test connection monitoring cleans up dead connections"""
        # Add a mock dead connection
        from datetime import datetime, timedelta
        old_time = datetime.now() - timedelta(seconds=120)
        
        server.active_connections = {
            'dead_client': {
                'last_heartbeat': old_time,
                'socket': Mock()
            }
        }
        
        server.disconnect_client = AsyncMock()
        
        # Run monitor for one iteration
        server.running = True
        monitor_task = asyncio.create_task(server.monitor_connections())
        await asyncio.sleep(0.1)  # Let it run briefly
        monitor_task.cancel()
        
        # Verify dead client was disconnected
        server.disconnect_client.assert_called_with('dead_client')

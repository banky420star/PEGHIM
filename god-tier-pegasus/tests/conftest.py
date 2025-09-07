"""
Pytest configuration and fixtures for God-Tier Pegasus testing
"""
import pytest
import tempfile
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

@pytest.fixture
def mock_config():
    """Mock configuration for testing"""
    return {
        "server": {
            "host": "localhost",
            "port": 8080,
            "ssl": True
        },
        "database": {
            "path": ":memory:",
            "encryption": True
        },
        "exploits": {
            "enabled": True,
            "max_concurrent": 10
        }
    }

@pytest.fixture
def sample_payload():
    """Sample payload for testing"""
    return {
        "type": "test",
        "data": "test_data",
        "timestamp": "2024-01-01T00:00:00Z"
    }

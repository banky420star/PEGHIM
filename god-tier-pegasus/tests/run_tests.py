#!/usr/bin/env python3
"""
Test runner for God-Tier Pegasus
"""
import sys
import os
import subprocess
from pathlib import Path

def run_tests():
    """Run all tests with pytest"""
    project_root = Path(__file__).parent.parent
    
    # Add project root to Python path
    sys.path.insert(0, str(project_root))
    
    # Test configuration
    test_args = [
        'pytest',
        '-v',  # Verbose output
        '--tb=short',  # Short traceback format
        '--cov=server',  # Coverage for server module
        '--cov-report=html',  # HTML coverage report
        '--cov-report=term-missing',  # Terminal coverage report
        '--junitxml=test_results.xml',  # JUnit XML output
        'tests/'  # Test directory
    ]
    
    print("🧪 Running God-Tier Pegasus Test Suite...")
    print("=" * 50)
    
    try:
        # Run tests
        result = subprocess.run(test_args, cwd=project_root)
        
        if result.returncode == 0:
            print("\n✅ All tests passed!")
        else:
            print(f"\n❌ Tests failed with exit code {result.returncode}")
            
        return result.returncode
        
    except FileNotFoundError:
        print("❌ pytest not found. Please install pytest: pip install pytest pytest-cov")
        return 1
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return 1

def run_security_tests():
    """Run security tests specifically"""
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    test_args = [
        'pytest',
        '-v',
        '--tb=short',
        'tests/security/',
        '-m', 'security'  # Run only security tests
    ]
    
    print("🔒 Running Security Tests...")
    print("=" * 30)
    
    try:
        result = subprocess.run(test_args, cwd=project_root)
        return result.returncode
    except Exception as e:
        print(f"❌ Error running security tests: {e}")
        return 1

def run_integration_tests():
    """Run integration tests specifically"""
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    test_args = [
        'pytest',
        '-v',
        '--tb=short',
        'tests/integration/',
        '-m', 'integration'  # Run only integration tests
    ]
    
    print("🔗 Running Integration Tests...")
    print("=" * 30)
    
    try:
        result = subprocess.run(test_args, cwd=project_root)
        return result.returncode
    except Exception as e:
        print(f"❌ Error running integration tests: {e}")
        return 1

if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
        
        if test_type == "security":
            exit_code = run_security_tests()
        elif test_type == "integration":
            exit_code = run_integration_tests()
        else:
            print("Usage: python run_tests.py [security|integration]")
            exit_code = 1
    else:
        exit_code = run_tests()
    
    sys.exit(exit_code)

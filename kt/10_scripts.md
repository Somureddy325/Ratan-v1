# Scripts Directory Documentation

## Overview

The `scripts/` directory contains utility scripts for development, testing, deployment, and maintenance operations. These scripts provide automation for common tasks, comprehensive testing scenarios, and operational utilities for the Astro Ratan application.

## Directory Structure

```
scripts/
├── backup_connections.py           # WebSocket connection backup/restore utility
├── comprehensive_local_test.py     # End-to-end testing suite
├── implementation_summary.py       # Implementation documentation generator
└── backups/                       # Backup files and historical data
    ├── connection_backup_*.json   # WebSocket connection state backups
    └── [other backup files]       # Various system state backups
```

## Script Specifications

### 1. backup_connections.py

#### Purpose
Connection state backup and restore utility for maintaining WebSocket connections during Redis migration and system updates.

#### Core Functionality
```python
"""
Connection State Backup/Restore Utility
======================================

This script provides backup and restore functionality for WebSocket connection state
during Redis migration (Phase 3). Ensures zero connection loss during transition.

Usage:
    python scripts/backup_connections.py backup
    python scripts/backup_connections.py restore connection_backup_TIMESTAMP.json

Author: Astro Ratan Development Team
Created: August 24, 2025
Purpose: RISK-002 Mitigation - Connection State Safety
"""
```

#### Key Features

**Backup Operations**:
- Export active WebSocket connections to JSON
- Preserve connection metadata and state
- Generate timestamped backup files
- Capture user context and session data

**Restore Operations**:
- Restore connections from backup files
- Validate connection integrity
- Re-establish WebSocket sessions
- Maintain user context continuity

**Data Structure**:
```python
backup_data = {
    "backup_metadata": {
        "timestamp": timestamp,
        "datetime": datetime_str,
        "backup_version": "1.0",
        "process_id": os.getpid(),
        "migration_phase": "pre_redis_migration"
    },
    "active_connections": {
        "user_id": {
            "connection_id": "uuid",
            "connected_at": "timestamp",
            "last_activity": "timestamp",
            "session_data": {},
            "ip_address": "client_ip",
            "user_agent": "browser_info"
        }
    },
    "statistics": {
        "total_connections": count,
        "unique_users": count,
        "average_session_duration": seconds
    }
}
```

#### Usage Examples

**Create Backup**:
```bash
# Backup current connections before maintenance
python scripts/backup_connections.py backup

# Output: connection_backup_20250824_143022.json
```

**Restore Connections**:
```bash
# Restore from specific backup file
python scripts/backup_connections.py restore connection_backup_20250824_143022.json

# Restore latest backup automatically
python scripts/backup_connections.py restore latest
```

**Integration with Deployment**:
```bash
# Pre-deployment backup
python scripts/backup_connections.py backup
docker-compose down
docker-compose up -d
python scripts/backup_connections.py restore latest
```

### 2. comprehensive_local_test.py

#### Purpose
End-to-end testing suite for validating all system components, including JWT authentication, input validation, Redis operations, and WebSocket functionality.

#### Test Coverage

**Health Check Tests**:
```python
def run_health_checks(self) -> Dict[str, Any]:
    """Test all health check endpoints"""
    results = {}
    
    # Basic health check
    response = requests.get(f"{self.base_url}/health", timeout=10)
    results["health"] = {
        "status_code": response.status_code,
        "response": response.json(),
        "passed": response.status_code == 200
    }
    
    # Liveness and readiness checks
    # Database, Redis, WebSocket connectivity
```

**JWT Authentication Tests**:
- Token generation and validation
- Token expiration handling
- Invalid token rejection
- Role-based access control

**Input Validation Tests**:
- Malformed request rejection
- XSS prevention validation
- SQL injection protection
- Rate limiting verification

**Redis Integration Tests**:
- Connection pooling validation
- Cache hit/miss scenarios
- TTL expiration testing
- Failover mechanism testing

**WebSocket Functionality Tests**:
- Connection establishment
- Message sending/receiving
- Connection persistence
- Graceful disconnection

**Scalability Tests**:
- Concurrent connection handling
- High-load message processing
- Memory usage under stress
- Performance degradation points

#### Test Execution
```python
class ComprehensiveLocalTester:
    def __init__(self, base_url: str = "http://localhost:8000", ws_url: str = "ws://localhost:8000"):
        self.base_url = base_url
        self.ws_url = ws_url
        self.results = {
            "health_checks": [],
            "jwt_tests": [],
            "input_validation_tests": [],
            "redis_tests": [],
            "websocket_tests": [],
            "scalability_tests": [],
            "fallback_tests": []
        }
```

#### Usage Examples

**Full Test Suite**:
```bash
# Run comprehensive tests on local environment
python scripts/comprehensive_local_test.py

# Run with custom endpoints
python scripts/comprehensive_local_test.py --base-url http://localhost:8001 --ws-url ws://localhost:8001
```

**Specific Test Categories**:
```bash
# Run only health checks
python scripts/comprehensive_local_test.py --tests health

# Run JWT and validation tests
python scripts/comprehensive_local_test.py --tests jwt,validation

# Run scalability tests with custom load
python scripts/comprehensive_local_test.py --tests scalability --concurrent-users 100
```

**Continuous Integration Integration**:
```yaml
# GitHub Actions workflow
- name: Run Comprehensive Tests
  run: |
    python scripts/comprehensive_local_test.py --output-format junit
    python scripts/comprehensive_local_test.py --output-file test_results.json
```

### 3. implementation_summary.py

#### Purpose
Documentation generator that creates comprehensive implementation summaries and feature reports for development phases.

#### Report Generation

**Phase Implementation Tracking**:
```python
def print_section(title):
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")

def print_subsection(title):
    print(f"\n{'-'*40}")
    print(f" {title}")
    print(f"{'-'*40}")
```

**Feature Documentation**:
- Docker infrastructure status
- Health check system implementation
- Redis connection management
- WebSocket scaling implementation
- Security feature deployment
- Performance optimization results

**Implementation Status Report**:
```python
print_section("✅ COMPLETED IMPLEMENTATIONS")

print_subsection("1. Docker Infrastructure (Phase 4)")
docker_files = [
    "Dockerfile - Multi-stage build with security",
    "docker-compose.yml - Full stack orchestration", 
    ".env.docker - Environment template"
]
```

#### Usage Examples

**Generate Current Status**:
```bash
# Generate implementation summary
python scripts/implementation_summary.py

# Save to file
python scripts/implementation_summary.py > implementation_status.txt

# Generate with specific phase focus
python scripts/implementation_summary.py --phase 3-4
```

**Integration with Documentation**:
```bash
# Update project documentation
python scripts/implementation_summary.py --format markdown > IMPLEMENTATION_STATUS.md

# Generate for release notes
python scripts/implementation_summary.py --format release-notes > RELEASE_NOTES.md
```

## Operational Scripts

### 1. Development Utilities

#### Environment Setup
```bash
#!/bin/bash
# scripts/setup_dev_environment.sh

# Python environment setup
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp env.sample .env

# Initialize database
python scripts/init_database.py

# Start Redis (if local)
redis-server --daemonize yes

echo "Development environment ready!"
```

#### Database Migration
```python
#!/usr/bin/env python
# scripts/migrate_database.py

import asyncio
from app.core.database import get_database
from app.services.supabase.supabase_service import SupabaseService

async def run_migrations():
    """Run database schema migrations"""
    db_service = SupabaseService()
    
    # Check current schema version
    current_version = await db_service.get_schema_version()
    
    # Apply pending migrations
    migrations = await db_service.get_pending_migrations(current_version)
    
    for migration in migrations:
        await db_service.apply_migration(migration)
        print(f"Applied migration: {migration.name}")

if __name__ == "__main__":
    asyncio.run(run_migrations())
```

### 2. Testing and Quality Assurance

#### Performance Testing
```python
#!/usr/bin/env python
# scripts/performance_test.py

import asyncio
import aiohttp
import time
from statistics import mean, median

async def test_endpoint_performance(url: str, concurrent_requests: int = 10):
    """Test API endpoint performance under load"""
    
    async def single_request(session):
        start_time = time.time()
        async with session.get(url) as response:
            await response.text()
            return time.time() - start_time
    
    async with aiohttp.ClientSession() as session:
        tasks = [single_request(session) for _ in range(concurrent_requests)]
        response_times = await asyncio.gather(*tasks)
    
    return {
        "total_requests": concurrent_requests,
        "mean_response_time": mean(response_times),
        "median_response_time": median(response_times),
        "min_response_time": min(response_times),
        "max_response_time": max(response_times)
    }
```

#### Code Quality Check
```python
#!/usr/bin/env python
# scripts/quality_check.py

import subprocess
import sys

def run_quality_checks():
    """Run comprehensive code quality checks"""
    
    checks = [
        ("Linting with flake8", ["flake8", "app/", "tests/"]),
        ("Type checking with mypy", ["mypy", "app/"]),
        ("Security check with bandit", ["bandit", "-r", "app/"]),
        ("Import sorting with isort", ["isort", "--check-only", "app/", "tests/"]),
        ("Code formatting with black", ["black", "--check", "app/", "tests/"])
    ]
    
    results = {}
    for check_name, command in checks:
        try:
            result = subprocess.run(command, capture_output=True, text=True)
            results[check_name] = {
                "passed": result.returncode == 0,
                "output": result.stdout,
                "errors": result.stderr
            }
        except FileNotFoundError:
            results[check_name] = {
                "passed": False,
                "error": f"Tool not installed: {command[0]}"
            }
    
    return results
```

### 3. Deployment and Operations

#### Deployment Script
```bash
#!/bin/bash
# scripts/deploy.sh

set -e  # Exit on any error

echo "🚀 Starting deployment process..."

# Pre-deployment checks
python scripts/comprehensive_local_test.py --quick
python scripts/backup_connections.py backup

# Build and deploy
docker-compose build
docker-compose down
docker-compose up -d

# Post-deployment verification
sleep 30  # Allow services to start
python scripts/comprehensive_local_test.py --deployment-check

# Restore connections if needed
python scripts/backup_connections.py restore latest

echo "✅ Deployment completed successfully!"
```

#### Monitoring Script
```python
#!/usr/bin/env python
# scripts/monitor_system.py

import asyncio
import json
import time
import requests
from datetime import datetime

class SystemMonitor:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.metrics = []
    
    async def collect_metrics(self):
        """Collect system metrics"""
        try:
            # Health check
            health_response = requests.get(f"{self.base_url}/health")
            health_data = health_response.json()
            
            # Performance metrics
            start_time = time.time()
            test_response = requests.get(f"{self.base_url}/")
            response_time = time.time() - start_time
            
            metric = {
                "timestamp": datetime.now().isoformat(),
                "health_status": health_data.get("status"),
                "response_time": response_time,
                "memory_usage": health_data.get("memory_usage"),
                "active_connections": health_data.get("active_connections")
            }
            
            self.metrics.append(metric)
            
        except Exception as e:
            print(f"Monitoring error: {e}")
    
    async def run_monitoring_loop(self, interval: int = 60):
        """Run continuous monitoring"""
        while True:
            await self.collect_metrics()
            await asyncio.sleep(interval)
```

## Best Practices

### 1. Script Development Guidelines

#### Error Handling
```python
import logging
import sys
from typing import Optional

def setup_logging(level: str = "INFO"):
    """Configure logging for scripts"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def handle_script_error(error: Exception, context: str) -> None:
    """Standard error handling for scripts"""
    logging.error(f"Error in {context}: {error}")
    sys.exit(1)
```

#### Configuration Management
```python
import os
from pathlib import Path

class ScriptConfig:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent
        self.env_file = self.base_dir / ".env"
        self.load_environment()
    
    def load_environment(self):
        """Load environment variables from .env file"""
        if self.env_file.exists():
            with open(self.env_file) as f:
                for line in f:
                    if line.strip() and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value
```

### 2. Testing Integration

#### Script Testing Framework
```python
import unittest
from unittest.mock import patch, MagicMock

class TestBackupConnections(unittest.TestCase):
    @patch('scripts.backup_connections.get_connection_manager')
    def test_backup_creation(self, mock_manager):
        """Test connection backup creation"""
        mock_manager.return_value.get_active_connections.return_value = {}
        
        result = backup_active_connections()
        
        self.assertIsNotNone(result)
        self.assertTrue(result.endswith('.json'))
```

### 3. Documentation and Maintenance

#### Script Documentation Template
```python
"""
Script Name: [script_name.py]
====================

Purpose:
    Brief description of what this script does

Usage:
    python scripts/script_name.py [arguments]

Arguments:
    --arg1: Description of argument 1
    --arg2: Description of argument 2

Examples:
    python scripts/script_name.py --arg1 value1
    python scripts/script_name.py --arg2 value2

Author: [Author Name]
Created: [Date]
Last Modified: [Date]
Version: [Version Number]

Dependencies:
    - dependency1
    - dependency2

Notes:
    Additional notes about usage, limitations, or special considerations
"""
```

## Security Considerations

### 1. Environment Variable Protection
```python
import os
from typing import Optional

def get_secure_env_var(var_name: str, default: Optional[str] = None) -> str:
    """Securely retrieve environment variables"""
    value = os.getenv(var_name, default)
    if value is None:
        raise ValueError(f"Required environment variable {var_name} not set")
    return value

# Usage in scripts
DB_PASSWORD = get_secure_env_var("DB_PASSWORD")
API_KEY = get_secure_env_var("OPENAI_API_KEY")
```

### 2. Input Validation
```python
import re
from pathlib import Path

def validate_file_path(file_path: str) -> Path:
    """Validate and sanitize file paths"""
    # Prevent directory traversal
    if ".." in file_path or file_path.startswith("/"):
        raise ValueError("Invalid file path")
    
    # Ensure file is in expected directory
    allowed_dir = Path("scripts/backups")
    full_path = allowed_dir / file_path
    
    if not str(full_path).startswith(str(allowed_dir)):
        raise ValueError("File path outside allowed directory")
    
    return full_path
```

This scripts directory provides essential automation and operational support for the Astro Ratan application, enabling efficient development, testing, and deployment workflows.

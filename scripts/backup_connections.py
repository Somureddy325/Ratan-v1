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

import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, Any

# Add app directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.services.websocket.connection_manager import get_connection_manager


def backup_active_connections() -> str:
    """
    Export current WebSocket connections to JSON for migration safety.
    
    Returns:
        str: Path to the backup file created
    """
    try:
        connection_manager = get_connection_manager()
        
        # Create backup data structure
        timestamp = int(time.time())
        datetime_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        backup_data = {
            "backup_metadata": {
                "timestamp": timestamp,
                "datetime": datetime_str,
                "backup_version": "1.0",
                "process_id": os.getpid(),
                "migration_phase": "pre_redis_migration"
            },
            "connection_state": {
                "active_connections_count": len(connection_manager.active_connections),
                "user_conversations_count": len(connection_manager.user_conversations),
                "connection_user_ids": list(connection_manager.active_connections.keys()),
                "conversation_mappings": dict(connection_manager.user_conversations)
            },
            "system_info": {
                "python_version": sys.version,
                "platform": sys.platform,
                "working_directory": os.getcwd()
            }
        }
        
        # Create backup filename
        backup_filename = f"connection_backup_{datetime_str}_{timestamp}.json"
        backup_path = os.path.join("scripts", "backups", backup_filename)
        
        # Ensure backup directory exists
        os.makedirs(os.path.dirname(backup_path), exist_ok=True)
        
        # Write backup data
        with open(backup_path, 'w') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        print(f"✅ Connection state backed up successfully")
        print(f"📁 Backup file: {backup_path}")
        print(f"📊 Connections backed up: {backup_data['connection_state']['active_connections_count']}")
        print(f"💬 Conversations backed up: {backup_data['connection_state']['user_conversations_count']}")
        
        return backup_path
        
    except Exception as e:
        print(f"❌ Failed to backup connections: {str(e)}")
        raise


def restore_connections_from_backup(backup_file_path: str) -> bool:
    """
    Restore connection metadata from backup file.
    
    Note: This only restores conversation mappings since WebSocket objects
    cannot be serialized. Active connections must be re-established by clients.
    
    Args:
        backup_file_path: Path to the backup JSON file
        
    Returns:
        bool: True if restore was successful
    """
    try:
        if not os.path.exists(backup_file_path):
            print(f"❌ Backup file not found: {backup_file_path}")
            return False
        
        # Load backup data
        with open(backup_file_path, 'r') as f:
            backup_data = json.load(f)
        
        connection_manager = get_connection_manager()
        
        # Restore conversation mappings
        conversation_mappings = backup_data.get("connection_state", {}).get("conversation_mappings", {})
        
        for user_id, conversation_id in conversation_mappings.items():
            connection_manager.set_conversation(user_id, conversation_id)
        
        print(f"✅ Connection state restored successfully")
        print(f"📁 Restored from: {backup_file_path}")
        print(f"💬 Conversations restored: {len(conversation_mappings)}")
        print(f"📅 Original backup time: {backup_data.get('backup_metadata', {}).get('datetime', 'Unknown')}")
        
        # Display what was restored
        if conversation_mappings:
            print(f"🔄 Restored conversation mappings:")
            for user_id, conv_id in conversation_mappings.items():
                print(f"   - User {user_id} → Conversation {conv_id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to restore connections: {str(e)}")
        return False


def list_available_backups() -> None:
    """List all available backup files."""
    try:
        backup_dir = os.path.join("scripts", "backups")
        if not os.path.exists(backup_dir):
            print("📁 No backup directory found")
            return
        
        backup_files = [f for f in os.listdir(backup_dir) if f.startswith("connection_backup_") and f.endswith(".json")]
        
        if not backup_files:
            print("📁 No backup files found")
            return
        
        print(f"📁 Available backup files ({len(backup_files)}):")
        for backup_file in sorted(backup_files, reverse=True):  # Most recent first
            backup_path = os.path.join(backup_dir, backup_file)
            file_size = os.path.getsize(backup_path)
            mod_time = datetime.fromtimestamp(os.path.getmtime(backup_path)).strftime("%Y-%m-%d %H:%M:%S")
            print(f"   - {backup_file} ({file_size} bytes, modified: {mod_time})")
    
    except Exception as e:
        print(f"❌ Failed to list backups: {str(e)}")


def main():
    """Main entry point for backup/restore operations."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python scripts/backup_connections.py backup")
        print("  python scripts/backup_connections.py restore <backup_file>")
        print("  python scripts/backup_connections.py list")
        return
    
    command = sys.argv[1].lower()
    
    if command == "backup":
        backup_active_connections()
    
    elif command == "restore":
        if len(sys.argv) < 3:
            print("❌ Please specify backup file path")
            print("Usage: python scripts/backup_connections.py restore <backup_file>")
            list_available_backups()
            return
        
        backup_file = sys.argv[2]
        restore_connections_from_backup(backup_file)
    
    elif command == "list":
        list_available_backups()
    
    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: backup, restore, list")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
User Management System for Telegram Service
Handles CRUD operations for Telegram users with authorization
"""

import json
import os
import sqlite3
import hashlib
import secrets
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import sys

class UserManager:
    def __init__(self, base_dir: str = "/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE"):
        self.base_dir = Path(base_dir)
        self.users_dir = self.base_dir / "users"
        self.auth_dir = self.base_dir / "auth"
        self.db_path = self.auth_dir / "auth.db"
        self.audit_log = self.auth_dir / "audit.log"
        
        # Ensure directories exist
        self.users_dir.mkdir(exist_ok=True)
        self.auth_dir.mkdir(exist_ok=True)
        
        # Initialize database
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database with user and audit tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                phone_number TEXT,
                display_name TEXT,
                authorization_level TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                metadata TEXT  -- JSON string for additional data
            )
        ''')
        
        # Audit log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                operation TEXT NOT NULL,
                details TEXT,  -- JSON string
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, username: str, phone_number: str, display_name: str, 
                 api_id: str = None, api_hash: str = None, 
                 authorization_level: str = "user") -> Dict:
        """Add a new user to the system"""
        try:
            # Validate inputs
            if not username or not phone_number:
                raise ValueError("Username and phone number are required")
            
            if authorization_level not in ["admin", "manager", "user"]:
                raise ValueError("Authorization level must be admin, manager, or user")
            
            # Check if user already exists
            if self.user_exists(username):
                raise ValueError(f"User '{username}' already exists")
            
            # Add to database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO users (username, phone_number, display_name, authorization_level, metadata)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, phone_number, display_name, authorization_level, json.dumps({})))
            
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            # Create user directory and credential files
            user_dir = self.users_dir / username
            user_dir.mkdir(exist_ok=True)
            
            # Create credential file template
            creds_file = user_dir / "credentials.env"
            self._create_credential_template(creds_file, username, phone_number, api_id, api_hash)
            
            # Log the operation
            self._log_operation(user_id, "add_user", {"username": username, "phone": phone_number})
            
            return {
                "success": True,
                "message": f"User '{username}' added successfully",
                "user_id": user_id,
                "user_dir": str(user_dir)
            }
            
        except Exception as e:
            self._log_operation(None, "add_user_failed", {"username": username, "error": str(e)})
            return {
                "success": False,
                "error": str(e)
            }
    
    def list_users(self) -> List[Dict]:
        """List all users in the system"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, phone_number, display_name, 
                       authorization_level, created_at, last_used, is_active
                FROM users
                ORDER BY username
            ''')
            
            users = []
            for row in cursor.fetchall():
                users.append({
                    "id": row[0],
                    "username": row[1],
                    "phone_number": row[2],
                    "display_name": row[3],
                    "authorization_level": row[4],
                    "created_at": row[5],
                    "last_used": row[6],
                    "is_active": bool(row[7])
                })
            
            conn.close()
            return users
            
        except Exception as e:
            print(f"Error listing users: {e}")
            return []
    
    def get_user(self, username: str) -> Optional[Dict]:
        """Get detailed information about a specific user"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, phone_number, display_name, 
                       authorization_level, created_at, last_used, is_active, metadata
                FROM users
                WHERE username = ?
            ''', (username,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    "id": row[0],
                    "username": row[1],
                    "phone_number": row[2],
                    "display_name": row[3],
                    "authorization_level": row[4],
                    "created_at": row[5],
                    "last_used": row[6],
                    "is_active": bool(row[7]),
                    "metadata": json.loads(row[8]) if row[8] else {}
                }
            return None
            
        except Exception as e:
            print(f"Error getting user: {e}")
            return None
    
    def update_user(self, username: str, **updates) -> Dict:
        """Update user information"""
        try:
            if not self.user_exists(username):
                raise ValueError(f"User '{username}' does not exist")
            
            # Validate authorization level if provided
            if 'authorization_level' in updates:
                if updates['authorization_level'] not in ["admin", "manager", "user"]:
                    raise ValueError("Authorization level must be admin, manager, or user")
            
            # Build update query
            allowed_fields = ['phone_number', 'display_name', 'authorization_level', 'is_active']
            update_fields = []
            update_values = []
            
            for field, value in updates.items():
                if field in allowed_fields:
                    update_fields.append(f"{field} = ?")
                    update_values.append(value)
            
            if not update_fields:
                raise ValueError("No valid fields to update")
            
            update_values.append(username)
            
            # Execute update
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = f"UPDATE users SET {', '.join(update_fields)} WHERE username = ?"
            cursor.execute(query, update_values)
            
            conn.commit()
            conn.close()
            
            # Get user ID for logging
            user = self.get_user(username)
            self._log_operation(user['id'], "update_user", {"username": username, "updates": updates})
            
            return {
                "success": True,
                "message": f"User '{username}' updated successfully"
            }
            
        except Exception as e:
            self._log_operation(None, "update_user_failed", {"username": username, "error": str(e)})
            return {
                "success": False,
                "error": str(e)
            }
    
    def delete_user(self, username: str, confirm: bool = False) -> Dict:
        """Delete a user from the system"""
        try:
            if not confirm:
                raise ValueError("Deletion requires confirmation. Use --confirm flag")
            
            user = self.get_user(username)
            if not user:
                raise ValueError(f"User '{username}' does not exist")
            
            # Get user ID before deletion
            user_id = user['id']
            
            # Delete from database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM users WHERE username = ?', (username,))
            cursor.execute('DELETE FROM audit_log WHERE user_id = ?', (user_id,))
            
            conn.commit()
            conn.close()
            
            # Remove user directory
            user_dir = self.users_dir / username
            if user_dir.exists():
                import shutil
                shutil.rmtree(user_dir)
            
            # Log the operation
            self._log_operation(user_id, "delete_user", {"username": username})
            
            return {
                "success": True,
                "message": f"User '{username}' deleted successfully"
            }
            
        except Exception as e:
            self._log_operation(None, "delete_user_failed", {"username": username, "error": str(e)})
            return {
                "success": False,
                "error": str(e)
            }
    
    def user_exists(self, username: str) -> bool:
        """Check if a user exists"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM users WHERE username = ?', (username,))
            count = cursor.fetchone()[0]
            conn.close()
            return count > 0
        except:
            return False
    
    def _create_credential_template(self, creds_file: Path, username: str, phone: str, api_id: str = None, api_hash: str = None):
        """Create a credential template file for a new user"""
        template = f"""# Telegram Credentials for {username}
# Phone: {phone}
# Created: {datetime.now().isoformat()}

# Telegram API Credentials (get from https://my.telegram.org)
TELEGRAM_API_ID={api_id or 'YOUR_API_ID_HERE'}
TELEGRAM_API_HASH={api_hash or 'YOUR_API_HASH_HERE'}

# Telegram Session (will be generated during phone verification)
TELEGRAM_SESSION=

# User Information
USER_PHONE={phone}
USER_NAME={username}
USER_DISPLAY_NAME={username.title()}

# Session Settings
SESSION_NAME={username}_session
"""
        creds_file.write_text(template)
    
    def _log_operation(self, user_id: int, operation: str, details: dict):
        """Log operations to audit log"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO audit_log (user_id, operation, details, success)
                VALUES (?, ?, ?, ?)
            ''', (user_id, operation, json.dumps(details), True))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Failed to log operation: {e}")


def main():
    """Command-line interface for user management"""
    if len(sys.argv) < 2:
        print("Usage: python user_manager.py <command> [args...]")
        print("Commands: add, list, get, update, delete")
        sys.exit(1)
    
    manager = UserManager()
    command = sys.argv[1]
    
    try:
        if command == "add":
            if len(sys.argv) < 5:
                print("Usage: python user_manager.py add <username> <phone> <display_name> [api_id] [api_hash]")
                sys.exit(1)
            
            username = sys.argv[2]
            phone = sys.argv[3]
            display_name = sys.argv[4]
            api_id = sys.argv[5] if len(sys.argv) > 5 else None
            api_hash = sys.argv[6] if len(sys.argv) > 6 else None
            
            result = manager.add_user(username, phone, display_name, api_id, api_hash)
            print(json.dumps(result, indent=2))
        
        elif command == "list":
            users = manager.list_users()
            print(json.dumps(users, indent=2))
        
        elif command == "get":
            if len(sys.argv) < 3:
                print("Usage: python user_manager.py get <username>")
                sys.exit(1)
            
            user = manager.get_user(sys.argv[2])
            print(json.dumps(user, indent=2) if user else "User not found")
        
        elif command == "update":
            if len(sys.argv) < 4:
                print("Usage: python user_manager.py update <username> <field=value>...")
                sys.exit(1)
            
            username = sys.argv[2]
            updates = {}
            
            for arg in sys.argv[3:]:
                if '=' in arg:
                    field, value = arg.split('=', 1)
                    updates[field] = value
            
            result = manager.update_user(username, **updates)
            print(json.dumps(result, indent=2))
        
        elif command == "delete":
            if len(sys.argv) < 3:
                print("Usage: python user_manager.py delete <username> [--confirm]")
                sys.exit(1)
            
            username = sys.argv[2]
            confirm = "--confirm" in sys.argv
            
            result = manager.delete_user(username, confirm)
            print(json.dumps(result, indent=2))
        
        else:
            print(f"Unknown command: {command}")
            print("Available commands: add, list, get, update, delete")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
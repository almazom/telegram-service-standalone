#!/usr/bin/env python3
"""
Authorization Manager for Telegram Service
Handles role-based access control and permissions
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import hashlib
import secrets

class AuthorizationManager:
    """Manages user authorization levels and permissions"""
    
    # Permission levels hierarchy
    PERMISSION_LEVELS = {
        "admin": 3,
        "manager": 2,
        "user": 1
    }
    
    # Operation permissions
    OPERATION_PERMISSIONS = {
        # User management
        "user_add": ["admin", "manager"],
        "user_update": ["admin", "manager"],
        "user_delete": ["admin"],
        "user_list": ["admin", "manager", "user"],
        "user_get": ["admin", "manager", "user"],
        
        # Credential management
        "credential_view": ["admin", "manager"],
        "credential_update": ["admin", "manager"],
        "credential_delete": ["admin"],
        
        # Telegram operations
        "telegram_send": ["admin", "manager", "user"],
        "telegram_fetch": ["admin", "manager", "user"],
        "telegram_verify": ["admin", "manager", "user"],
        
        # System operations
        "system_config": ["admin"],
        "audit_view": ["admin", "manager"],
        "backup_create": ["admin", "manager"],
        "backup_restore": ["admin"]
    }
    
    def __init__(self, base_dir: str = "/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE"):
        self.base_dir = Path(base_dir)
        self.auth_dir = self.base_dir / "auth"
        self.db_path = self.auth_dir / "auth.db"
        
        # Ensure auth directory exists
        self.auth_dir.mkdir(exist_ok=True)
        
        # Initialize database if needed
        self.init_auth_tables()
    
    def init_auth_tables(self):
        """Initialize authorization tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Sessions table for managing user sessions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                ip_address TEXT,
                user_agent TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Permission groups table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS permission_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_name TEXT UNIQUE NOT NULL,
                description TEXT,
                permissions TEXT,  -- JSON array of permissions
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # User permissions override table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                permission_name TEXT NOT NULL,
                is_allowed BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, permission_name)
            )
        ''')
        
        # Insert default permission groups
        self._insert_default_permission_groups(cursor)
        
        conn.commit()
        conn.close()
    
    def _insert_default_permission_groups(self, cursor):
        """Insert default permission groups"""
        default_groups = [
            ("admin", "Full system access", list(self.OPERATION_PERMISSIONS.keys())),
            ("manager", "Management access", [
                "user_add", "user_update", "user_list", "user_get",
                "credential_view", "credential_update",
                "telegram_send", "telegram_fetch", "telegram_verify",
                "audit_view", "backup_create"
            ]),
            ("user", "Basic user access", [
                "user_list", "user_get",
                "telegram_send", "telegram_fetch", "telegram_verify"
            ])
        ]
        
        for group_name, description, permissions in default_groups:
            cursor.execute('''
                INSERT OR IGNORE INTO permission_groups (group_name, description, permissions)
                VALUES (?, ?, ?)
            ''', (group_name, description, json.dumps(permissions)))
    
    def create_session(self, user_id: int, ip_address: str = None, user_agent: str = None, 
                      duration_hours: int = 24) -> str:
        """Create a new session for a user"""
        try:
            session_token = secrets.token_urlsafe(32)
            expires_at = datetime.fromtimestamp(datetime.now().timestamp() + duration_hours * 3600)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Deactivate existing sessions for this user
            cursor.execute('''
                UPDATE user_sessions 
                SET is_active = 0 
                WHERE user_id = ? AND is_active = 1
            ''', (user_id,))
            
            # Create new session
            cursor.execute('''
                INSERT INTO user_sessions (user_id, session_token, expires_at, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, session_token, expires_at, ip_address, user_agent))
            
            conn.commit()
            conn.close()
            
            return session_token
            
        except Exception as e:
            print(f"Error creating session: {e}")
            return None
    
    def validate_session(self, session_token: str) -> Optional[Dict]:
        """Validate a session token and return user info"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT us.user_id, u.username, u.authorization_level, us.expires_at
                FROM user_sessions us
                JOIN users u ON us.user_id = u.id
                WHERE us.session_token = ? AND us.is_active = 1
            ''', (session_token,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                user_id, username, auth_level, expires_at = result
                
                # Check if session is expired
                if datetime.now() > datetime.fromisoformat(expires_at):
                    self._deactivate_session(session_token)
                    return None
                
                return {
                    "user_id": user_id,
                    "username": username,
                    "authorization_level": auth_level,
                    "expires_at": expires_at
                }
            
            return None
            
        except Exception as e:
            print(f"Error validating session: {e}")
            return None
    
    def check_permission(self, username: str, operation: str) -> bool:
        """Check if a user has permission for a specific operation"""
        try:
            # Get user authorization level
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT authorization_level FROM users WHERE username = ?', (username,))
            result = cursor.fetchone()
            
            if not result:
                return False
            
            auth_level = result[0]
            
            # Check if operation exists
            if operation not in self.OPERATION_PERMISSIONS:
                return False
            
            # Check if user's authorization level has permission
            if auth_level in self.OPERATION_PERMISSIONS[operation]:
                return True
            
            # Check for user-specific permission overrides
            cursor.execute('''
                SELECT is_allowed FROM user_permissions 
                WHERE user_id = (SELECT id FROM users WHERE username = ?) 
                AND permission_name = ?
            ''', (username, operation))
            
            override = cursor.fetchone()
            conn.close()
            
            if override:
                return bool(override[0])
            
            return False
            
        except Exception as e:
            print(f"Error checking permission: {e}")
            return False
    
    def get_user_permissions(self, username: str) -> Dict:
        """Get all permissions for a user"""
        try:
            # Get user authorization level
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT authorization_level FROM users WHERE username = ?', (username,))
            result = cursor.fetchone()
            
            if not result:
                return {"error": "User not found"}
            
            auth_level = result[0]
            
            # Get base permissions for authorization level
            base_permissions = {}
            for operation, allowed_levels in self.OPERATION_PERMISSIONS.items():
                base_permissions[operation] = auth_level in allowed_levels
            
            # Get user-specific overrides
            cursor.execute('''
                SELECT permission_name, is_allowed 
                FROM user_permissions 
                WHERE user_id = (SELECT id FROM users WHERE username = ?)
            ''', (username,))
            
            overrides = dict(cursor.fetchall())
            conn.close()
            
            # Apply overrides
            for permission, allowed in overrides.items():
                base_permissions[permission] = bool(allowed)
            
            return {
                "username": username,
                "authorization_level": auth_level,
                "permissions": base_permissions
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def set_user_permission(self, username: str, permission: str, allowed: bool) -> bool:
        """Set a specific permission override for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get user ID
            cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
            result = cursor.fetchone()
            
            if not result:
                return False
            
            user_id = result[0]
            
            # Insert or update permission override
            cursor.execute('''
                INSERT OR REPLACE INTO user_permissions (user_id, permission_name, is_allowed)
                VALUES (?, ?, ?)
            ''', (user_id, permission, allowed))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            print(f"Error setting user permission: {e}")
            return False
    
    def get_authorization_level(self, username: str) -> Optional[str]:
        """Get the authorization level for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT authorization_level FROM users WHERE username = ?', (username,))
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else None
            
        except Exception as e:
            print(f"Error getting authorization level: {e}")
            return None
    
    def _deactivate_session(self, session_token: str):
        """Deactivate a session token"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('UPDATE user_sessions SET is_active = 0 WHERE session_token = ?', (session_token,))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error deactivating session: {e}")
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE user_sessions 
                SET is_active = 0 
                WHERE expires_at < ? AND is_active = 1
            ''', (datetime.now(),))
            
            deleted_count = cursor.rowcount
            conn.commit()
            conn.close()
            
            return deleted_count
            
        except Exception as e:
            print(f"Error cleaning up sessions: {e}")
            return 0


def main():
    """Command-line interface for authorization management"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python auth_manager.py <command> [args...]")
        print("Commands: check-permission, get-permissions, set-permission, get-level")
        sys.exit(1)
    
    auth_manager = AuthorizationManager()
    command = sys.argv[1]
    
    try:
        if command == "check-permission":
            if len(sys.argv) < 4:
                print("Usage: python auth_manager.py check-permission <username> <operation>")
                sys.exit(1)
            
            username = sys.argv[2]
            operation = sys.argv[3]
            has_permission = auth_manager.check_permission(username, operation)
            print(f"User '{username}' has permission for '{operation}': {has_permission}")
        
        elif command == "get-permissions":
            if len(sys.argv) < 3:
                print("Usage: python auth_manager.py get-permissions <username>")
                sys.exit(1)
            
            username = sys.argv[2]
            permissions = auth_manager.get_user_permissions(username)
            print(json.dumps(permissions, indent=2))
        
        elif command == "set-permission":
            if len(sys.argv) < 5:
                print("Usage: python auth_manager.py set-permission <username> <permission> <true|false>")
                sys.exit(1)
            
            username = sys.argv[2]
            permission = sys.argv[3]
            allowed = sys.argv[4].lower() == "true"
            
            success = auth_manager.set_user_permission(username, permission, allowed)
            print(f"Permission set successfully: {success}")
        
        elif command == "get-level":
            if len(sys.argv) < 3:
                print("Usage: python auth_manager.py get-level <username>")
                sys.exit(1)
            
            username = sys.argv[2]
            level = auth_manager.get_authorization_level(username)
            print(f"Authorization level for '{username}': {level}")
        
        else:
            print(f"Unknown command: {command}")
            print("Available commands: check-permission, get-permissions, set-permission, get-level")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
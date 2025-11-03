#!/usr/bin/env python3
"""
Credential Manager for Telegram Service
Handles secure loading and management of user-specific credentials
"""

import json
import os
import sqlite3
from pathlib import Path
from typing import Dict, Optional
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class CredentialManager:
    """Manages secure credential storage and retrieval"""
    
    def __init__(self, base_dir: str = "/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE"):
        self.base_dir = Path(base_dir)
        self.users_dir = self.base_dir / "users"
        self.auth_dir = self.base_dir / "auth"
        self.config_dir = self.base_dir / "config"
        
        # Ensure directories exist
        self.users_dir.mkdir(exist_ok=True)
        self.auth_dir.mkdir(exist_ok=True)
        self.config_dir.mkdir(exist_ok=True)
        
        # Master key for encryption (in production, this should be stored securely)
        self.master_key = self._get_or_create_master_key()
        self.cipher = Fernet(self.master_key)
    
    def _get_or_create_master_key(self) -> bytes:
        """Get or create the master encryption key"""
        key_file = self.auth_dir / ".master_key"
        
        if key_file.exists():
            return key_file.read_bytes()
        else:
            # Generate a new key
            key = Fernet.generate_key()
            key_file.write_bytes(key)
            # Set restrictive permissions
            key_file.chmod(0o600)
            return key
    
    def load_user_credentials(self, username: str) -> Dict:
        """Load credentials for a specific user"""
        try:
            user_dir = self.users_dir / username
            creds_file = user_dir / "credentials.enc"
            session_file = user_dir / "session.json"
            
            credentials = {}
            
            # Try to load encrypted credentials first
            if creds_file.exists():
                encrypted_data = creds_file.read_bytes()
                try:
                    decrypted_data = self.cipher.decrypt(encrypted_data)
                    credentials = json.loads(decrypted_data.decode())
                except Exception as e:
                    print(f"Failed to decrypt credentials for {username}: {e}")
                    # Fall back to plain text file
                    return self._load_plain_credentials(username)
            else:
                # Fall back to plain text credentials
                credentials = self._load_plain_credentials(username)
            
            # Load session data if available
            if session_file.exists():
                try:
                    session_data = json.loads(session_file.read_text())
                    credentials.update(session_data)
                except Exception as e:
                    print(f"Failed to load session data for {username}: {e}")
            
            return credentials
            
        except Exception as e:
            print(f"Failed to load credentials for {username}: {e}")
            return {}
    
    def _load_plain_credentials(self, username: str) -> Dict:
        """Load plain text credentials (backward compatibility)"""
        try:
            user_dir = self.users_dir / username
            creds_file = user_dir / "credentials.env"
            
            if not creds_file.exists():
                return {}
            
            credentials = {}
            content = creds_file.read_text()
            
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    credentials[key.strip()] = value.strip()
            
            return credentials
            
        except Exception as e:
            print(f"Failed to load plain credentials for {username}: {e}")
            return {}
    
    def save_user_credentials(self, username: str, credentials: Dict, encrypt: bool = True) -> bool:
        """Save credentials for a specific user"""
        try:
            user_dir = self.users_dir / username
            user_dir.mkdir(exist_ok=True)
            
            if encrypt:
                # Save encrypted credentials
                creds_file = user_dir / "credentials.enc"
                data = json.dumps(credentials).encode()
                encrypted_data = self.cipher.encrypt(data)
                creds_file.write_bytes(encrypted_data)
                creds_file.chmod(0o600)
            else:
                # Save as plain text .env file
                creds_file = user_dir / "credentials.env"
                content = self._format_env_content(credentials)
                creds_file.write_text(content)
                creds_file.chmod(0o600)
            
            return True
            
        except Exception as e:
            print(f"Failed to save credentials for {username}: {e}")
            return False
    
    def _format_env_content(self, credentials: Dict) -> str:
        """Format credentials as .env file content"""
        lines = ["# Telegram Service Credentials", f"# Generated: {datetime.now().isoformat()}", ""]
        
        # Add credentials in a standard order
        key_order = ["TELEGRAM_API_ID", "TELEGRAM_API_HASH", "TELEGRAM_SESSION", 
                    "USER_PHONE", "USER_NAME", "USER_DISPLAY_NAME", "SESSION_NAME"]
        
        for key in key_order:
            if key in credentials:
                lines.append(f"{key}={credentials[key]}")
        
        # Add any remaining keys
        for key, value in credentials.items():
            if key not in key_order:
                lines.append(f"{key}={value}")
        
        return "\n".join(lines)
    
    def update_user_credential(self, username: str, key: str, value: str, encrypt: bool = True) -> bool:
        """Update a specific credential for a user"""
        try:
            credentials = self.load_user_credentials(username)
            credentials[key] = value
            return self.save_user_credentials(username, credentials, encrypt)
            
        except Exception as e:
            print(f"Failed to update credential {key} for {username}: {e}")
            return False
    
    def delete_user_credentials(self, username: str) -> bool:
        """Delete all credentials for a user"""
        try:
            user_dir = self.users_dir / username
            
            # Remove credential files
            for cred_file in ["credentials.enc", "credentials.env", "session.json"]:
                file_path = user_dir / cred_file
                if file_path.exists():
                    file_path.unlink()
            
            return True
            
        except Exception as e:
            print(f"Failed to delete credentials for {username}: {e}")
            return False
    
    def validate_credentials(self, credentials: Dict) -> Dict:
        """Validate credential completeness and format"""
        errors = []
        warnings = []
        
        # Required fields
        required_fields = ["TELEGRAM_API_ID", "TELEGRAM_API_HASH"]
        for field in required_fields:
            if field not in credentials or not credentials[field]:
                errors.append(f"Missing required field: {field}")
        
        # Validate API ID format
        if "TELEGRAM_API_ID" in credentials and credentials["TELEGRAM_API_ID"]:
            try:
                int(credentials["TELEGRAM_API_ID"])
            except ValueError:
                errors.append("TELEGRAM_API_ID must be a valid integer")
        
        # Validate API Hash format
        if "TELEGRAM_API_HASH" in credentials and credentials["TELEGRAM_API_HASH"]:
            api_hash = credentials["TELEGRAM_API_HASH"]
            if len(api_hash) < 10:
                warnings.append("TELEGRAM_API_HASH seems unusually short")
        
        # Check for session (optional but recommended)
        if "TELEGRAM_SESSION" not in credentials or not credentials["TELEGRAM_SESSION"]:
            warnings.append("No TELEGRAM_SESSION found - phone verification required")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def get_credential_summary(self, username: str) -> Dict:
        """Get a summary of user credentials (without sensitive data)"""
        try:
            credentials = self.load_user_credentials(username)
            
            # Remove sensitive data
            summary = {
                "username": username,
                "has_api_credentials": "TELEGRAM_API_ID" in credentials and "TELEGRAM_API_HASH" in credentials,
                "has_session": "TELEGRAM_SESSION" in credentials and bool(credentials.get("TELEGRAM_SESSION")),
                "has_phone": "USER_PHONE" in credentials and bool(credentials.get("USER_PHONE")),
                "has_display_name": "USER_DISPLAY_NAME" in credentials and bool(credentials.get("USER_DISPLAY_NAME")),
                "is_encrypted": (self.users_dir / username / "credentials.enc").exists(),
                "validation": self.validate_credentials(credentials)
            }
            
            return summary
            
        except Exception as e:
            return {
                "username": username,
                "error": str(e),
                "has_api_credentials": False,
                "has_session": False,
                "has_phone": False,
                "has_display_name": False,
                "is_encrypted": False,
                "validation": {"valid": False, "errors": [str(e)], "warnings": []}
            }
    
    def migrate_plain_to_encrypted(self, username: str) -> bool:
        """Migrate plain text credentials to encrypted format"""
        try:
            # Load plain credentials
            plain_creds = self._load_plain_credentials(username)
            
            if not plain_creds:
                print(f"No plain credentials found for {username}")
                return False
            
            # Save as encrypted
            success = self.save_user_credentials(username, plain_creds, encrypt=True)
            
            if success:
                # Remove plain text file
                plain_file = self.users_dir / username / "credentials.env"
                if plain_file.exists():
                    plain_file.unlink()
                print(f"Successfully migrated credentials for {username} to encrypted format")
            
            return success
            
        except Exception as e:
            print(f"Failed to migrate credentials for {username}: {e}")
            return False
    
    def create_default_user(self) -> bool:
        """Create default user with template credentials"""
        try:
            default_creds = {
                "TELEGRAM_API_ID": "YOUR_API_ID_HERE",
                "TELEGRAM_API_HASH": "YOUR_API_HASH_HERE",
                "TELEGRAM_SESSION": "",
                "USER_PHONE": "YOUR_PHONE_NUMBER",
                "USER_NAME": "default",
                "USER_DISPLAY_NAME": "Default User",
                "SESSION_NAME": "default_session"
            }
            
            return self.save_user_credentials("default", default_creds, encrypt=False)
            
        except Exception as e:
            print(f"Failed to create default user: {e}")
            return False


def main():
    """Command-line interface for credential manager"""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="Credential Manager for Telegram Service")
    parser.add_argument("command", choices=["load", "save", "update", "delete", "summary", "migrate", "validate"])
    parser.add_argument("username", help="Username to manage")
    parser.add_argument("--key", help="Credential key (for update command)")
    parser.add_argument("--value", help="Credential value (for update command)")
    parser.add_argument("--encrypt", action="store_true", help="Encrypt credentials")
    parser.add_argument("--file", help="JSON file containing credentials (for save command)")
    
    args = parser.parse_args()
    
    cred_manager = CredentialManager()
    
    try:
        if args.command == "load":
            credentials = cred_manager.load_user_credentials(args.username)
            print(json.dumps(credentials, indent=2))
        
        elif args.command == "save":
            if args.file:
                with open(args.file, 'r') as f:
                    credentials = json.load(f)
            else:
                # Read from stdin
                credentials = json.load(sys.stdin)
            
            success = cred_manager.save_user_credentials(args.username, credentials, args.encrypt)
            print(f"Credentials saved: {success}")
        
        elif args.command == "update":
            if not args.key or not args.value:
                print("Error: --key and --value required for update command")
                sys.exit(1)
            
            success = cred_manager.update_user_credential(args.username, args.key, args.value, args.encrypt)
            print(f"Credential updated: {success}")
        
        elif args.command == "delete":
            success = cred_manager.delete_user_credentials(args.username)
            print(f"Credentials deleted: {success}")
        
        elif args.command == "summary":
            summary = cred_manager.get_credential_summary(args.username)
            print(json.dumps(summary, indent=2))
        
        elif args.command == "migrate":
            success = cred_manager.migrate_plain_to_encrypted(args.username)
            print(f"Migration completed: {success}")
        
        elif args.command == "validate":
            credentials = cred_manager.load_user_credentials(args.username)
            validation = cred_manager.validate_credentials(credentials)
            print(json.dumps(validation, indent=2))
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Phone Verification System for Telegram Service
Handles Telegram phone number verification and session creation
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional
import sqlite3
from datetime import datetime

# Add the scripts directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError
except ImportError:
    print("ERROR: telethon not found. Install with: pip install telethon", file=sys.stderr)
    sys.exit(1)

from user_manager import UserManager
from auth_manager import AuthorizationManager

class PhoneVerifier:
    """Handles Telegram phone verification and session management"""
    
    def __init__(self, base_dir: str = "/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE"):
        self.base_dir = Path(base_dir)
        self.users_dir = self.base_dir / "users"
        self.verification_dir = self.base_dir / "telegram_verification"
        self.temp_sessions = {}  # Store temporary verification sessions
        
        # Ensure verification directory exists
        self.verification_dir.mkdir(exist_ok=True)
        
        self.user_manager = UserManager(base_dir)
        self.auth_manager = AuthorizationManager(base_dir)
    
    async def start_verification(self, username: str, api_id: str = None, api_hash: str = None) -> Dict:
        """Start phone verification process for a user"""
        try:
            # Check if user exists
            if not self.user_manager.user_exists(username):
                return {
                    "success": False,
                    "error": f"User '{username}' does not exist"
                }
            
            user = self.user_manager.get_user(username)
            if not user:
                return {
                    "success": False,
                    "error": "Failed to retrieve user information"
                }
            
            # Get or use provided API credentials
            if not api_id or not api_hash:
                # Try to load from user's credential file
                creds_file = self.users_dir / username / "credentials.env"
                if creds_file.exists():
                    creds_data = self._parse_env_file(creds_file)
                    api_id = api_id or creds_data.get("TELEGRAM_API_ID")
                    api_hash = api_hash or creds_data.get("TELEGRAM_API_HASH")
                
                if not api_id or not api_hash:
                    return {
                        "success": False,
                        "error": "API credentials required. Please provide api_id and api_hash or update credentials file"
                    }
            
            # Create temporary client for verification
            temp_session = StringSession()
            client = TelegramClient(temp_session, int(api_id), api_hash)
            
            await client.connect()
            
            # Start phone verification
            phone_number = user["phone_number"]
            sent_code = await client.send_code_request(phone_number)
            
            # Store temporary session data (both in-memory and on-disk)
            session_data = {
                "phone_code_hash": sent_code.phone_code_hash,
                "api_id": api_id,
                "api_hash": api_hash,
                "phone_number": phone_number,
                "timestamp": datetime.now().isoformat(),
                "session_string": temp_session.save()
            }
            
            # Save to disk for persistence between script runs
            verification_file = self.verification_dir / f"{username}_pending.json"
            verification_file.write_text(json.dumps(session_data, indent=2))
            
            self.temp_sessions[username] = {
                "client": client,
                "session": temp_session,
                "phone_code_hash": sent_code.phone_code_hash,
                "api_id": api_id,
                "api_hash": api_hash,
                "phone_number": phone_number,
                "timestamp": datetime.now().isoformat()
            }
            
            return {
                "success": True,
                "message": f"Verification code sent to {phone_number}",
                "phone_number": phone_number,
                "timeout": 300  # 5 minutes
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to start verification: {str(e)}"
            }
    
    async def complete_verification(self, username: str, verification_code: str) -> Dict:
        """Complete phone verification with the provided code"""
        try:
            # Check if temporary session exists (in-memory or on-disk)
            if username not in self.temp_sessions:
                # Try to load from disk
                verification_file = self.verification_dir / f"{username}_pending.json"
                if not verification_file.exists():
                    return {
                        "success": False,
                        "error": "No active verification session found. Please start verification first."
                    }
                
                # Load session data from disk
                session_data = json.loads(verification_file.read_text())
                
                # Recreate client from saved session
                session_string = session_data["session_string"]
                client = TelegramClient(StringSession(session_string), 
                                      int(session_data["api_id"]), 
                                      session_data["api_hash"])
                await client.connect()
                
                phone_code_hash = session_data["phone_code_hash"]
                phone_number = session_data["phone_number"]
            else:
                session_data = self.temp_sessions[username]
                client = session_data["client"]
                phone_code_hash = session_data["phone_code_hash"]
                phone_number = session_data["phone_number"]
            
            try:
                # Sign in with the verification code
                await client.sign_in(phone_number, verification_code, phone_code_hash=phone_code_hash)
                
                # Check if 2FA is required
                if not await client.is_user_authorized():
                    return {
                        "success": False,
                        "error": "2FA required. Please provide password using --password flag",
                        "requires_password": True
                    }
                
                # Get session string
                session_string = client.session.save()
                
                # Save credentials with session
                self._save_user_session(username, session_data["api_id"], 
                                      session_data["api_hash"], session_string)
                
                # Update user status
                self.user_manager.update_user(username, is_active=True)
                
                # Clean up temporary session (both in-memory and on-disk)
                await client.disconnect()
                if username in self.temp_sessions:
                    del self.temp_sessions[username]
                
                verification_file = self.verification_dir / f"{username}_pending.json"
                if verification_file.exists():
                    verification_file.unlink()
                
                return {
                    "success": True,
                    "message": f"Phone verification completed successfully for {username}",
                    "session_created": True
                }
                
            except SessionPasswordNeededError:
                return {
                    "success": False,
                    "error": "2FA required. Please provide password using --password flag",
                    "requires_password": True
                }
                
            except PhoneCodeInvalidError:
                return {
                    "success": False,
                    "error": "Invalid verification code. Please try again."
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Verification failed: {str(e)}"
            }
    
    async def complete_verification_with_password(self, username: str, verification_code: str, 
                                                 password: str) -> Dict:
        """Complete verification with 2FA password"""
        try:
            if username not in self.temp_sessions:
                return {
                    "success": False,
                    "error": "No active verification session found."
                }
            
            session_data = self.temp_sessions[username]
            client = session_data["client"]
            phone_code_hash = session_data["phone_code_hash"]
            phone_number = session_data["phone_number"]
            
            try:
                # Sign in with password
                await client.sign_in(password=password)
                
                # Get session string
                session_string = client.session.save()
                
                # Save credentials
                self._save_user_session(username, session_data["api_id"], 
                                      session_data["api_hash"], session_string)
                
                # Update user status
                self.user_manager.update_user(username, is_active=True)
                
                # Clean up (both in-memory and on-disk)
                await client.disconnect()
                if username in self.temp_sessions:
                    del self.temp_sessions[username]
                
                verification_file = self.verification_dir / f"{username}_pending.json"
                if verification_file.exists():
                    verification_file.unlink()
                
                return {
                    "success": True,
                    "message": f"Phone verification with 2FA completed for {username}",
                    "session_created": True
                }
                
            except Exception as e:
                return {
                    "success": False,
                    "error": f"2FA verification failed: {str(e)}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Verification failed: {str(e)}"
            }
    
    def get_verification_status(self, username: str) -> Dict:
        """Get the current verification status for a user"""
        try:
            user = self.user_manager.get_user(username)
            if not user:
                return {
                    "success": False,
                    "error": "User not found"
                }
            
            # Check if user has active session
            user_dir = self.users_dir / username
            session_file = user_dir / "session.json"
            
            has_session = session_file.exists()
            is_verifying = username in self.temp_sessions
            
            return {
                "success": True,
                "username": username,
                "is_active": user.get("is_active", False),
                "has_session": has_session,
                "is_verifying": is_verifying,
                "phone_number": user.get("phone_number"),
                "authorization_level": user.get("authorization_level")
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def revoke_session(self, username: str) -> Dict:
        """Revoke a user's Telegram session"""
        try:
            user_dir = self.users_dir / username
            session_file = user_dir / "session.json"
            creds_file = user_dir / "credentials.env"
            
            # Remove session file
            if session_file.exists():
                session_file.unlink()
            
            # Update credentials file to remove session
            if creds_file.exists():
                self._update_credential_session(creds_file, "")
            
            # Update user status
            self.user_manager.update_user(username, is_active=False)
            
            # Clean up any active verification
            if username in self.temp_sessions:
                del self.temp_sessions[username]
            
            return {
                "success": True,
                "message": f"Session revoked for user '{username}'"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _save_user_session(self, username: str, api_id: str, api_hash: str, session_string: str):
        """Save user session and update credentials"""
        user_dir = self.users_dir / username
        
        # Save session data
        session_data = {
            "username": username,
            "api_id": api_id,
            "api_hash": api_hash,
            "session_string": session_string,
            "created_at": datetime.now().isoformat(),
            "last_used": datetime.now().isoformat()
        }
        
        session_file = user_dir / "session.json"
        session_file.write_text(json.dumps(session_data, indent=2))
        
        # Update credentials file
        creds_file = user_dir / "credentials.env"
        self._update_credential_session(creds_file, session_string)
    
    def _update_credential_session(self, creds_file: Path, session_string: str):
        """Update the session string in credential file"""
        if not creds_file.exists():
            return
        
        content = creds_file.read_text()
        lines = content.split('\n')
        
        # Find and update TELEGRAM_SESSION line
        updated = False
        for i, line in enumerate(lines):
            if line.startswith('TELEGRAM_SESSION='):
                lines[i] = f'TELEGRAM_SESSION={session_string}'
                updated = True
                break
        
        # If not found, add it
        if not updated:
            lines.append(f'TELEGRAM_SESSION={session_string}')
        
        creds_file.write_text('\n'.join(lines))
    
    def _parse_env_file(self, env_file: Path) -> Dict:
        """Parse .env file and return key-value pairs"""
        data = {}
        if not env_file.exists():
            return data
        
        content = env_file.read_text()
        for line in content.split('\n'):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                data[key.strip()] = value.strip()
        
        return data


async def main():
    """Command-line interface for phone verification"""
    if len(sys.argv) < 2:
        print("Usage: python phone_verifier.py <command> [args...]")
        print("Commands: start, complete, status, revoke")
        sys.exit(1)
    
    verifier = PhoneVerifier()
    command = sys.argv[1]
    
    try:
        if command == "start":
            if len(sys.argv) < 3:
                print("Usage: python phone_verifier.py start <username> [api_id] [api_hash]")
                sys.exit(1)
            
            username = sys.argv[2]
            api_id = sys.argv[3] if len(sys.argv) > 3 else None
            api_hash = sys.argv[4] if len(sys.argv) > 4 else None
            
            result = await verifier.start_verification(username, api_id, api_hash)
            print(json.dumps(result, indent=2))
        
        elif command == "complete":
            if len(sys.argv) < 4:
                print("Usage: python phone_verifier.py complete <username> <verification_code> [password]")
                sys.exit(1)
            
            username = sys.argv[2]
            verification_code = sys.argv[3]
            password = sys.argv[4] if len(sys.argv) > 4 else None
            
            if password:
                result = await verifier.complete_verification_with_password(username, verification_code, password)
            else:
                result = await verifier.complete_verification(username, verification_code)
            
            print(json.dumps(result, indent=2))
        
        elif command == "status":
            if len(sys.argv) < 3:
                print("Usage: python phone_verifier.py status <username>")
                sys.exit(1)
            
            username = sys.argv[2]
            result = verifier.get_verification_status(username)
            print(json.dumps(result, indent=2))
        
        elif command == "revoke":
            if len(sys.argv) < 3:
                print("Usage: python phone_verifier.py revoke <username>")
                sys.exit(1)
            
            username = sys.argv[2]
            result = verifier.revoke_session(username)
            print(json.dumps(result, indent=2))
        
        else:
            print(f"Unknown command: {command}")
            print("Available commands: start, complete, status, revoke")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
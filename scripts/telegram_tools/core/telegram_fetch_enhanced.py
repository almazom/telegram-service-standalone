#!/usr/bin/env python3
"""
Enhanced Telegram Fetch - Multi-user support with credential management
Fetches messages from Telegram with user-specific authentication
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
import pytz

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import our new credential management system
from credential_manager import CredentialManager
from user_manager import UserManager
from audit_logger import AuditLogger

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.tl.functions.messages import GetHistoryRequest
except ImportError:
    print("ERROR: telethon not found. Install with: pip install telethon", file=sys.stderr)
    sys.exit(1)

# Import existing modules
from temporal_anchor import TemporalAnchor
from daily_persistence import DailyPersistence

class UserAwareTelegramFetcher:
    """Enhanced Telegram fetcher with user-specific credential support"""
    
    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent.parent.parent
        self.cred_manager = CredentialManager(str(self.base_dir))
        self.user_manager = UserManager(str(self.base_dir))
        self.audit_logger = AuditLogger(str(self.base_dir))
        
        # Get current user from environment
        self.current_user = os.environ.get('TELEGRAM_USER', 'default')
    
    async def fetch_and_cache(self, channel, limit=100, offset_id=0, suffix="", use_anchor=True, fetch_media=False):
        """Fetch messages with user-specific authentication"""
        
        # Load user credentials
        credentials = self.cred_manager.load_user_credentials(self.current_user)
        
        if not credentials or not credentials.get('TELEGRAM_API_ID') or not credentials.get('TELEGRAM_API_HASH'):
            print(f"❌ No credentials found for user '{self.current_user}'. Please run verification first.")
            return
        
        # Validate credentials
        validation = self.cred_manager.validate_credentials(credentials)
        if not validation['valid']:
            print(f"❌ Invalid credentials for user '{self.current_user}':")
            for error in validation['errors']:
                print(f"  - {error}")
            return
        
        # Initialize temporal anchor and daily persistence
        ta = TemporalAnchor()
        dp = DailyPersistence()
        moscow_tz = pytz.timezone('Europe/Moscow')
        
        # Determine optimal offset using temporal anchoring
        actual_offset_id = offset_id
        fetch_strategy = "manual"
        
        if use_anchor and offset_id == 0:
            # Use temporal anchoring to calculate best offset
            offset_info = ta.calculate_fetch_offset(channel)
            actual_offset_id = offset_info['offset_id']
            fetch_strategy = offset_info['strategy']
        
        # Create Telegram client with user-specific session
        try:
            api_id = int(credentials['TELEGRAM_API_ID'])
            api_hash = credentials['TELEGRAM_API_HASH']
            session_string = credentials.get('TELEGRAM_SESSION', '')
            
            if session_string:
                client = TelegramClient(StringSession(session_string), api_id, api_hash)
            else:
                print(f"⚠️  No session found for user '{self.current_user}'. Phone verification required.")
                return
            
            await client.connect()
            
            if not await client.is_user_authorized():
                print(f"❌ User '{self.current_user}' is not authorized. Please verify phone number.")
                await client.disconnect()
                return
            
            print(f"🔐 Connected as user '{self.current_user}' to channel '{channel}'")
            
            # Fetch messages
            history = await client(GetHistoryRequest(
                peer=channel,
                offset_id=actual_offset_id,
                offset_date=None,
                add_offset=0,
                limit=limit,
                max_id=0,
                min_id=0,
                hash=0
            ))
            
            messages = history.messages
            
            if not messages:
                print(f"ℹ️  No new messages found for channel '{channel}'")
                await client.disconnect()
                return
            
            print(f"📥 Fetched {len(messages)} messages from '{channel}' using {fetch_strategy} strategy")
            
            # Process and cache messages
            processed_messages = []
            for message in messages:
                message_data = {
                    "id": message.id,
                    "date": message.date.isoformat() if message.date else None,
                    "message": message.message,
                    "from_id": message.from_id.user_id if message.from_id else None,
                    "media": bool(message.media),
                    "views": message.views,
                    "forwards": message.forwards,
                    "replies": message.replies.replies if message.replies else 0,
                    "post_author": message.post_author,
                    "edit_date": message.edit_date.isoformat() if message.edit_date else None
                }
                
                processed_messages.append(message_data)
            
            # Save to cache with user-specific naming
            cache_filename = f"{channel.replace('@', '')}_{self.current_user}{suffix}.json"
            cache_path = dp.get_cache_path(channel, self.current_user) / cache_filename
            
            # Ensure cache directory exists
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save messages
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "channel": channel,
                    "user": self.current_user,
                    "fetched_at": datetime.now(moscow_tz).isoformat(),
                    "strategy": fetch_strategy,
                    "offset_id": actual_offset_id,
                    "message_count": len(processed_messages),
                    "messages": processed_messages
                }, f, ensure_ascii=False, indent=2)
            
            print(f"💾 Cached {len(processed_messages)} messages to {cache_path}")
            
            # Log the operation
            self.audit_logger.log_telegram_operation(
                operation="fetch",
                username=self.current_user,
                channel=channel,
                message_count=len(processed_messages),
                details={"strategy": fetch_strategy, "offset_id": actual_offset_id, "limit": limit}
            )
            
            # Download media if requested
            if fetch_media and any(msg["media"] for msg in processed_messages):
                print("📸 Downloading media files...")
                await self._download_media(client, processed_messages, channel)
            
            await client.disconnect()
            
            return processed_messages
            
        except Exception as e:
            print(f"❌ Error fetching messages: {e}")
            self.audit_logger.log_telegram_operation(
                operation="fetch",
                username=self.current_user,
                channel=channel,
                success=False,
                details={"error": str(e)}
            )
            return []
    
    async def _download_media(self, client, messages, channel):
        """Download media files for messages"""
        try:
            media_dir = self.base_dir / "telegram_media" / f"{channel.replace('@', '')}_{self.current_user}"
            media_dir.mkdir(parents=True, exist_ok=True)
            
            for message in messages:
                if message["media"]:
                    try:
                        msg = await client.get_messages(channel, ids=message["id"])
                        if msg and msg.media:
                            file_path = await msg.download_media(file=media_dir)
                            if file_path:
                                print(f"📥 Downloaded: {file_path}")
                    except Exception as e:
                        print(f"⚠️  Failed to download media for message {message['id']}: {e}")
        
        except Exception as e:
            print(f"⚠️  Error in media download: {e}")


# Backward compatibility - maintain original function signature
async def fetch_and_cache(channel, limit=100, offset_id=0, suffix="", use_anchor=True, fetch_media=False):
    """Original function signature for backward compatibility"""
    fetcher = UserAwareTelegramFetcher()
    return await fetcher.fetch_and_cache(channel, limit, offset_id, suffix, use_anchor, fetch_media)


async def main():
    """Enhanced main function with user support"""
    if len(sys.argv) < 2:
        print("Usage: python telegram_fetch.py <channel> [limit] [offset_id] [suffix]")
        print("Environment: Set TELEGRAM_USER environment variable to specify user")
        sys.exit(1)
    
    channel = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    offset_id = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    suffix = sys.argv[4] if len(sys.argv) > 4 else ""
    
    fetcher = UserAwareTelegramFetcher()
    messages = await fetcher.fetch_and_cache(channel, limit, offset_id, suffix)
    
    if messages:
        print(f"\n✅ Successfully fetched {len(messages)} messages")
        # Print first few messages as preview
        print("\n📋 Message preview:")
        for i, msg in enumerate(messages[:3]):
            preview = msg.get('message', '')[:100] + "..." if len(msg.get('message', '')) > 100 else msg.get('message', '')
            print(f"  {i+1}. Message {msg['id']}: {preview}")
    else:
        print("\n❌ No messages fetched")


if __name__ == "__main__":
    asyncio.run(main())
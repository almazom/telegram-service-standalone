#!/usr/bin/env python3
"""
telegram_send.py - Send messages via Telegram with multi-user support
"""
import asyncio
import sys
import os
from pathlib import Path
from telethon import TelegramClient
from telethon.sessions import StringSession


async def send_message(target: str, message: str, user: str = "default"):
    """
    Send a message to a Telegram target (user or channel)

    Args:
        target: Target username/channel (e.g., @username or @channel)
        message: Message text to send
        user: Username for multi-user support (default: "default")
    """
    # Determine the base directory
    # This script is in: TELEGRAM_SERVICE_STANDALONE/scripts/telegram_tools/core/telegram_send.py
    # parent = core, parent.parent = telegram_tools, parent.parent.parent = scripts
    # parent.parent.parent.parent = TELEGRAM_SERVICE_STANDALONE
    script_dir = Path(__file__).resolve().parent.parent.parent.parent

    # Check if user-specific credentials exist
    user_dir = script_dir / "users" / user
    env_file = user_dir / "credentials.env"

    if not env_file.exists():
        # Fallback to config/default.env
        env_file = script_dir / "config" / "default.env"
        if not env_file.exists():
            print(f"❌ Error: No credentials found for user '{user}'")
            print(f"   Expected: {env_file}")
            print(f"   Script dir: {script_dir}")
            print(f"   User dir: {user_dir}")
            return False

    # Load credentials from .env file
    creds = {}
    try:
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    creds[key] = value.strip('"').strip("'")
    except Exception as e:
        print(f"❌ Error reading credentials: {e}")
        return False

    # Validate required credentials
    required = ['TELEGRAM_API_ID', 'TELEGRAM_API_HASH', 'TELEGRAM_SESSION']
    missing = [key for key in required if key not in creds or not creds[key]]

    if missing:
        print(f"❌ Error: Missing required credentials: {', '.join(missing)}")
        return False

    # Create Telegram client with SQLite session
    try:
        # Check if session.json exists to get session file path
        session_file = None
        session_json = user_dir / "session.json"
        
        if session_json.exists():
            import json
            with open(session_json, 'r') as f:
                session_data = json.load(f)
                if session_data.get('session_type') == 'sqlite':
                    session_file = session_data.get('session_file')
        
        # Fallback: construct .session file path
        if not session_file:
            session_file = str(user_dir / f"{user}.session")
        
        # Use SQLite session if .session file exists, otherwise fall back to StringSession
        if Path(session_file).exists():
            print(f"Using SQLite session: {session_file}")
            client = TelegramClient(
                session_file,
                int(creds['TELEGRAM_API_ID']),
                creds['TELEGRAM_API_HASH']
            )
        else:
            # Fallback to StringSession for backwards compatibility
            print(f"Using StringSession (legacy)")
            client = TelegramClient(
                StringSession(creds['TELEGRAM_SESSION']),
                int(creds['TELEGRAM_API_ID']),
                creds['TELEGRAM_API_HASH']
            )

        await client.connect()

        if not await client.is_user_authorized():
            print(f"❌ Error: User '{user}' is not authorized. Please verify phone first.")
            await client.disconnect()
            return False

        # Send the message
        await client.send_message(target, message)

        await client.disconnect()

        print(f'✅ Message sent successfully to {target}')
        return True

    except Exception as e:
        print(f"❌ Error sending message: {e}")
        return False


def main():
    if len(sys.argv) < 3:
        print("Usage: telegram_send.py <target> <message>")
        print("  target: Telegram username or channel (e.g., @username)")
        print("  message: Message text to send")
        print("")
        print("Environment variables:")
        print("  TELEGRAM_USER: Username for multi-user support (default: 'default')")
        sys.exit(1)

    target = sys.argv[1]
    message = sys.argv[2]
    user = os.environ.get('TELEGRAM_USER', 'default')

    # Run the async function
    success = asyncio.run(send_message(target, message, user))
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Quick phone verification for almazom user - SQLite Session
"""
import asyncio
import sys
from pathlib import Path
from telethon import TelegramClient

async def verify_almazom():
    print("📱 Starting phone verification for @almazom (+79033196728)")
    print("🔑 Using API credentials: 29041821")
    print("🗄️  Using SQLite session (immortal sessions)")
    print("")

    # SQLite session file path
    session_path = '/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/almazom.session'
    
    client = TelegramClient(
        session_path,  # SQLite session file (stores EVERYTHING)
        29041821,
        '24a84068f6ea69d559a95926bf202106'
    )

    await client.connect()

    # Send verification code
    print("📨 Sending verification code to +79033196728...")
    sent = await client.send_code_request('+79033196728')

    print("✅ Verification code sent to your Telegram!")
    print("📱 Check your Telegram app for the code")
    print("")

    # Ask for code
    code = input("🔢 Enter verification code: ").strip()

    try:
        # Sign in with the code
        try:
            await client.sign_in('+79033196728', code)
        except Exception as e:
            error_msg = str(e).lower()
            if "password" in error_msg or "two" in error_msg:
                print("🔒 Two-factor authentication detected!")
                import getpass
                password = getpass.getpass("🔑 Enter your 2FA password: ").strip()
                if password:
                    await client.sign_in(password=password)

        # Get user info
        me = await client.get_me()

        print("")
        print("✅ VERIFICATION SUCCESSFUL!")
        print(f"👤 User: {me.first_name} {me.last_name or ''}")
        print(f"🆔 Username: @{me.username if me.username else 'None'}")
        print(f"📞 Phone: {me.phone}")
        print(f"🆔 User ID: {me.id}")
        print(f"🗄️  Session File: {session_path}")
        print(f"📍 DC ID: {client.session.dc_id}")
        print("")
        
        # CRITICAL: Session warmup - send test message while connected
        print("🔥 SESSION WARMUP: Testing session functionality...")
        try:
            await client.send_message('me', '✅ SQLite session warmup - almazom verified')
            print("✅ Warmup message sent - session is ACTIVE")
        except Exception as e:
            print(f"⚠️  Warmup message failed: {e}")
        
        # Save session metadata
        import json
        from datetime import datetime
        session_metadata = {
            "username": "almazom",
            "session_file": session_path,
            "session_type": "sqlite",
            "created_at": datetime.now().isoformat(),
            "last_used": datetime.now().isoformat(),
            "dc_id": client.session.dc_id,
            "user_id": me.id,
            "phone": me.phone,
            "validated": True
        }
        
        metadata_file = '/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/session.json'
        with open(metadata_file, 'w') as f:
            json.dump(session_metadata, f, indent=2)
        
        print(f"✅ Session metadata saved to session.json")
        print(f"   Session Type: SQLite (immortal)")
        print(f"   DC ID: {client.session.dc_id}")
        print(f"   User ID: {me.id}")
        print("")
        print("⚠️  IMPORTANT: SQLite session saved to {session_path}")
        print("   This session will NEVER expire as long as the file exists")
        print("   DO NOT delete this file")
        
        await client.disconnect()
        return session_path

    except Exception as e:
        print(f"❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        await client.disconnect()
        return None

if __name__ == "__main__":
    session = asyncio.run(verify_almazom())
    if session:
        print("🎉 Ready to update credentials file!")
#!/usr/bin/env python3
"""
Quick phone verification for almazom user
"""
import asyncio
import sys
from telethon import TelegramClient
from telethon.sessions import StringSession

async def verify_almazom():
    print("📱 Starting phone verification for @almazom (+79033196728)")
    print("🔑 Using API credentials: 29041821")
    print("")

    client = TelegramClient(
        StringSession(''),  # Empty session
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
            if "two-steps verification is enabled" in str(e):
                print("🔒 Two-factor authentication detected!")
                password = input("🔑 Enter your 2FA password: ").strip()
                await client.sign_in(password=password)

        # Get user info
        me = await client.get_me()
        session_string = client.session.save()

        print("")
        print("✅ VERIFICATION SUCCESSFUL!")
        print(f"👤 User: {me.first_name} {me.last_name or ''}")
        print(f"🆔 Username: @{me.username if me.username else 'None'}")
        print(f"📞 Phone: {me.phone}")
        print(f"🆔 User ID: {me.id}")
        print("")
        print("🔐 SESSION STRING (copy this):")
        print(session_string)
        print("")
        print("📝 Updating credentials file...")

        # Update the credentials file with the session
        with open('/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/credentials.env', 'r') as f:
            content = f.read()

        content = content.replace('TELEGRAM_SESSION=', f'TELEGRAM_SESSION={session_string}')
        content = content.replace('Status: API credentials ready - phone verification required', 'Status: ✅ FULLY VERIFIED - Ready to use')

        with open('/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/credentials.env', 'w') as f:
            f.write(content)

        print("✅ Credentials file updated successfully!")

        await client.disconnect()
        return session_string

    except Exception as e:
        print(f"❌ Verification failed: {e}")
        await client.disconnect()
        return None

if __name__ == "__main__":
    session = asyncio.run(verify_almazom())
    if session:
        print("🎉 Ready to update credentials file!")
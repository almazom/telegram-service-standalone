#!/usr/bin/env python3
"""
Fixed phone verification for almazom user with proper 2FA support
"""
import asyncio
import getpass
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError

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
    await client.send_code_request('+79033196728')

    print("✅ Verification code sent to your Telegram!")
    print("📱 Check your Telegram app for the code")
    print("")

    # Ask for code
    code = input("🔢 Enter verification code: ").strip()

    try:
        # Try to sign in with code
        await client.sign_in('+79033196728', code)

    except SessionPasswordNeededError:
        print("🔒 Two-factor authentication is enabled!")
        print("Please enter your 2FA password:")
        password = getpass.getpass("🔑 Enter your 2FA password: ").strip()
        await client.sign_in(password=password)

    except Exception as e:
        print(f"❌ Error during sign in: {e}")
        await client.disconnect()
        return None

    # Get user info
    try:
        me = await client.get_me()
        session_string = client.session.save()

        print("")
        print("✅ VERIFICATION SUCCESSFUL!")
        print(f"👤 User: {me.first_name} {me.last_name or ''}")
        print(f"🆔 Username: @{me.username if me.username else 'None'}")
        print(f"📞 Phone: {me.phone}")
        print(f"🆔 User ID: {me.id}")
        print("")
        print("🔐 SESSION STRING generated")
        print("📝 Updating credentials file...")

        # Update the credentials file with the session
        creds_file = '/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/credentials.env'
        with open(creds_file, 'r') as f:
            content = f.read()

        content = content.replace('TELEGRAM_SESSION=', f'TELEGRAM_SESSION={session_string}')
        content = content.replace('Status: API credentials ready - phone verification required', 'Status: ✅ FULLY VERIFIED - Ready to send messages')

        with open(creds_file, 'w') as f:
            f.write(content)

        print("✅ Credentials file updated successfully!")

        await client.disconnect()
        return session_string

    except Exception as e:
        print(f"❌ Error getting user info: {e}")
        await client.disconnect()
        return None

if __name__ == "__main__":
    session = asyncio.run(verify_almazom())
    if session:
        print("🎉 almazom user is ready! Now we can test messaging from almazom to almazomkz.")
    else:
        print("❌ Verification failed. Please try again.")
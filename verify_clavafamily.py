#!/usr/bin/env python3
"""
Quick phone verification for clavafamily user
"""
import asyncio
import sys
from telethon import TelegramClient
from telethon.sessions import StringSession

async def verify_clavafamily():
    print("📱 Starting phone verification for @clavafamily (+37455814423)")
    print("🔑 Using API credentials: 29950132")
    print("")

    client = TelegramClient(
        StringSession(''),  # Empty session
        29950132,
        'e0bf78283481e2341805e3e4e90d289a'
    )

    await client.connect()

    # Send verification code
    print("📨 Sending verification code to +37455814423...")
    sent = await client.send_code_request('+37455814423')

    print("✅ Verification code sent to your Telegram!")
    print("📱 Check your Telegram app for the code")
    print("")

    # Ask for code
    code = input("🔢 Enter verification code: ").strip()

    try:
        # Sign in with the code
        try:
            await client.sign_in('+37455814423', code)
        except Exception as e:
            error_msg = str(e).lower()
            if "two-step" in error_msg or "2fa" in error_msg or "password" in error_msg:
                print("🔒 Two-factor authentication detected!")
                password = input("🔑 Enter your 2FA password: ").strip()
                if password:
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
        creds_path = '/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/clavafamily/credentials.env'
        with open(creds_path, 'r') as f:
            content = f.read()

        # Replace API credentials and session
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if line.startswith('TELEGRAM_API_ID='):
                new_lines.append('TELEGRAM_API_ID=29950132')
            elif line.startswith('TELEGRAM_API_HASH='):
                new_lines.append('TELEGRAM_API_HASH=e0bf78283481e2341805e3e4e90d289a')
            elif line.startswith('TELEGRAM_SESSION='):
                new_lines.append(f'TELEGRAM_SESSION={session_string}')
            elif line.startswith('USER_DISPLAY_NAME='):
                new_lines.append('USER_DISPLAY_NAME=Клава. Тех поддержка')
            else:
                new_lines.append(line)

        with open(creds_path, 'w') as f:
            f.write('\n'.join(new_lines))

        print("✅ Credentials file updated successfully!")

        await client.disconnect()
        return session_string

    except Exception as e:
        print(f"❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        await client.disconnect()
        return None

if __name__ == "__main__":
    session = asyncio.run(verify_clavafamily())
    if session:
        print("🎉 Verification complete! You can now use clavafamily account.")
    else:
        print("❌ Verification failed. Please try again.")

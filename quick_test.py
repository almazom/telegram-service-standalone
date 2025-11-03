#!/usr/bin/env python3
"""
Quick test to create session for almazom
"""
import asyncio
import getpass
from telethon import TelegramClient
from telethon.sessions import StringSession

async def create_almazom_session():
    print("🚀 Creating session for almazom...")
    print("📱 Phone: +79033196728")
    print("🔑 API ID: 29041821")
    print("")

    client = TelegramClient(
        StringSession(''),
        29041821,
        '24a84068f6ea69d559a95926bf202106'
    )

    await client.connect()

    print("📨 Sending code to +79033196728...")
    await client.send_code_request('+79033196728')

    print("✅ Code sent! Check your Telegram app.")
    code = input("🔢 Enter code: ").strip()

    try:
        await client.sign_in(code)
    except Exception as e:
        if "password" in str(e).lower():
            print("🔒 2FA password needed!")
            password = getpass.getpass("🔑 Enter 2FA password: ")
            await client.sign_in(password=password)

    me = await client.get_me()
    session = client.session.save()

    print("")
    print("🎉 SUCCESS!")
    print(f"👤 {me.first_name} {me.last_name or ''}")
    print(f"🆔 @{me.username}")
    print(f"📞 {me.phone}")
    print("")

    # Update credentials
    creds_file = '/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE/users/almazom/credentials.env'
    with open(creds_file, 'r') as f:
        content = f.read()

    content = content.replace('TELEGRAM_SESSION=', f'TELEGRAM_SESSION={session}')
    content = content.replace('Status: API credentials ready - phone verification required', 'Status: ✅ SESSION ACTIVE - Ready to send messages')

    with open(creds_file, 'w') as f:
        f.write(content)

    print("✅ almazom credentials updated!")
    await client.disconnect()
    return True

if __name__ == "__main__":
    asyncio.run(create_almazom_session())
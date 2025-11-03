#!/bin/bash
# setup_telegram_service.sh - Setup script for Telegram Service Standalone
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TELEGRAM_DIR="$SCRIPT_DIR/scripts/telegram_tools/core"
MANAGER_DIR="$SCRIPT_DIR/scripts"

echo "🚀 Setting up Telegram Service Standalone..."

# Create necessary directories
echo "📁 Creating directory structure..."
mkdir -p "$SCRIPT_DIR"/{users,auth,config,logs,telegram_cache,telegram_media,telegram_verification}

# Make scripts executable
echo "🔧 Making scripts executable..."
chmod +x "$SCRIPT_DIR/telegram_manager.sh"
chmod +x "$MANAGER_DIR"/*.py

# Check Python dependencies
echo "🐍 Checking Python dependencies..."
python3 -c "import telethon" 2>/dev/null || {
    echo "📦 Installing Telethon..."
    pip3 install telethon cryptography
}

# Check for required Python modules
python3 -c "import sqlite3, json, pathlib" 2>/dev/null || {
    echo "❌ Python standard library modules missing. Please ensure Python 3.6+ is installed."
    exit 1
}

# Install additional dependencies if needed
python3 -c "import cryptography" 2>/dev/null || {
    echo "📦 Installing cryptography for secure credential storage..."
    pip3 install cryptography
}

# Initialize databases
echo "🗄️  Initializing databases..."
python3 "$MANAGER_DIR/user_manager.py" list >/dev/null 2>&1 || {
    echo "✅ User management database initialized"
}

python3 "$MANAGER_DIR/auth_manager.py" check-permission test test >/dev/null 2>&1 || {
    echo "✅ Authorization database initialized"
}

# Create default user if it doesn't exist
echo "👤 Setting up default user..."
if ! python3 "$MANAGER_DIR/user_manager.py" get default | grep -q "username"; then
    python3 "$MANAGER_DIR/user_manager.py" add default "+0000000000" "Default User"
    echo "✅ Default user created"
else
    echo "✅ Default user already exists"
fi

# Create sample configuration if it doesn't exist
if [[ ! -f "$SCRIPT_DIR/config/service.conf" ]]; then
    echo "⚙️  Creating sample configuration..."
    cat > "$SCRIPT_DIR/config/service.conf" << 'EOF'
[DEFAULT]
base_dir = $(pwd)
max_users = 50
session_timeout_hours = 24
encryption_enabled = true

[TELEGRAM]
api_timeout_seconds = 30
retry_attempts = 3

[SECURITY]
encrypt_credentials = true
require_phone_verification = true
EOF
fi

# Create .env template for default user
echo "📝 Creating credential template..."
DEFAULT_USER_DIR="$SCRIPT_DIR/users/default"
mkdir -p "$DEFAULT_USER_DIR"

if [[ ! -f "$DEFAULT_USER_DIR/credentials.env" ]]; then
    cat > "$DEFAULT_USER_DIR/credentials.env" << 'EOF'
# Telegram API Credentials
# Get these from https://my.telegram.org
TELEGRAM_API_ID=YOUR_API_ID_HERE
TELEGRAM_API_HASH=YOUR_API_HASH_HERE

# Session (will be filled during phone verification)
TELEGRAM_SESSION=

# User Information
USER_PHONE=YOUR_PHONE_NUMBER
USER_NAME=default
USER_DISPLAY_NAME=Default User
SESSION_NAME=default_session
EOF
fi

# Set proper permissions
echo "🔒 Setting secure permissions..."
chmod 700 "$SCRIPT_DIR/users"
chmod 700 "$SCRIPT_DIR/auth"
chmod 600 "$SCRIPT_DIR/config"/*.conf 2>/dev/null || true
chmod 600 "$DEFAULT_USER_DIR/credentials.env"

# Create symlink for easy access
echo "🔗 Creating convenience symlinks..."
ln -sf "$SCRIPT_DIR/telegram_manager.sh" "$SCRIPT_DIR/tgm" 2>/dev/null || true

# Test basic functionality
echo "🧪 Testing basic functionality..."
if python3 "$MANAGER_DIR/user_manager.py" list >/dev/null 2>&1; then
    echo "✅ User management system working"
else
    echo "❌ User management system test failed"
    exit 1
fi

echo ""
echo "🎉 Telegram Service Standalone setup completed!"
echo ""
echo "📋 Next steps:"
echo "1. Add your Telegram API credentials to users/default/credentials.env"
echo "2. Run phone verification: $SCRIPT_DIR/tgm verify start default"
echo "3. Start using the service: $SCRIPT_DIR/tgm --help"
echo ""
echo "🔐 Security notes:"
echo "- User credentials are stored in $SCRIPT_DIR/users/"
echo "- Authorization database is in $SCRIPT_DIR/auth/"
echo "- Audit logs are in $SCRIPT_DIR/logs/"
echo ""
echo "📖 Quick commands:"
echo "  $SCRIPT_DIR/tgm user list                    # List all users"
echo "  $SCRIPT_DIR/tgm --user default fetch @channel  # Fetch messages"
echo "  $SCRIPT_DIR/tgm audit stats                  # View statistics"
echo ""
echo "For help: $SCRIPT_DIR/tgm --help"
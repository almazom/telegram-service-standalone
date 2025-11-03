# Telegram Service Standalone

A multi-user Telegram management system with secure credential handling and advanced features.

## Overview

This system allows managing multiple Telegram accounts with features such as:
- Secure multi-user support with isolated credentials
- Phone verification workflow with 2FA support
- Message fetching, reading, and sending capabilities
- File sharing with captions
- JSON export with metadata
- Cache management system
- Moscow timezone awareness
- Comprehensive error handling

## Security

**Important**: This repository does not include any sensitive credentials. All user credentials, API keys, and session data are stored locally and are excluded from version control via `.gitignore`.

### Protected Directories and Files
- `users/` - Contains user-specific credentials and session data
- `auth/` - Authentication database and master keys
- `telegram_cache/` - Cached message data
- `*.env` - Environment files containing API credentials

## Setup

1. Run the setup script:
   ```bash
   ./setup_telegram_service.sh
   ```

2. Add your Telegram API credentials to `users/<username>/credentials.env`

3. Run phone verification:
   ```bash
   ./tgm verify start <username>
   ```

4. Complete verification with the code received on your phone:
   ```bash
   ./tgm verify complete <username> <code>
   ```

## Usage

### Basic Operations

- Send a message:
  ```bash
  ./tgm --user <username> send <target> <message>
  ```

- Fetch messages:
  ```bash
  ./tgm --user <username> fetch <channel> [limit]
  ```

- Read messages with filtering:
  ```bash
  ./tgm --user <username> read <channel> [filter]
  ```

### User Management

- List all users:
  ```bash
  ./tgm user list
  ```

- Add a new user:
  ```bash
  ./tgm user add <username> <phone> <display_name> [api_id] [api_hash]
  ```

## Active Users

Currently configured accounts:
- @clavafamily (Клава. Тех поддержка)
- @almazom (Almaz Bikchurin)
- @almazomkz (Almaz Bikchurin.kz)

## Requirements

- Python 3.6+
- Telethon library
- Cryptography library

Install dependencies:
```bash
pip3 install telethon cryptography
```
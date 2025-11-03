# Telegram Service Setup Guide

## Security Overview

This system implements robust security measures to protect Telegram credentials and user data:

1. **Isolated User Credentials**: Each user has their own credential file stored in `users/<username>/credentials.env`
2. **Git Exclusion**: All sensitive data is excluded from version control via `.gitignore`
3. **Encrypted Sessions**: Telegram sessions are stored in encrypted format
4. **Access Control**: Authorization system with different permission levels

## Initial Setup

1. Run the setup script:
   ```bash
   ./setup_telegram_service.sh
   ```

2. This will:
   - Create necessary directory structure
   - Set proper file permissions
   - Install required Python dependencies
   - Create a default user template

## Adding a New User

To add a new user to the system:

```bash
./tgm user add <username> <phone> <display_name> [api_id] [api_hash]
```

Example:
```bash
./tgm user add myuser "+1234567890" "My User" 123456 "abcdef1234567890"
```

This creates a user directory at `users/myuser/` with a template credentials file.

## Configuring Telegram API Credentials

1. Get your API credentials from https://my.telegram.org:
   - Go to "API development tools"
   - Create a new application if you don't have one
   - Note the `api_id` and `api_hash`

2. Edit the user's credential file:
   ```bash
   nano users/<username>/credentials.env
   ```

3. Fill in the required values:
   ```
   TELEGRAM_API_ID=your_api_id_here
   TELEGRAM_API_HASH=your_api_hash_here
   USER_PHONE=+your_phone_number
   ```

## Phone Verification Process

After configuring API credentials, you must verify the phone number:

1. Start the verification process:
   ```bash
   ./tgm verify start <username>
   ```

2. You'll receive a code on your phone via Telegram or SMS

3. Complete verification with the received code:
   ```bash
   ./tgm verify complete <username> <code>
   ```

4. If your account has 2FA enabled, you'll need to provide the password:
   ```bash
   ./tgm verify complete <username> <code> <password>
   ```

## Checking Verification Status

To check if a user is properly verified:
```bash
./tgm verify status <username>
```

## Revoking Session

To revoke a user's session (logout):
```bash
./tgm verify revoke <username>
```

This will require re-verification to use the account again.

## Usage Examples

### Sending Messages
```bash
./tgm --user myuser send @target_user "Hello from Telegram Service!"
```

### Fetching Messages
```bash
./tgm --user myuser fetch @channel_name 50
```

### Reading Messages with Filters
```bash
./tgm --user myuser read @channel_name today
```

## Security Best Practices

1. **Never commit credentials**: The `.gitignore` file protects credentials, but always double-check
2. **Use strong permissions**: The setup script sets secure permissions (700 for directories, 600 for files)
3. **Regular verification checks**: Periodically check verification status of accounts
4. **Monitor logs**: Check audit logs for suspicious activity
5. **Update credentials**: Rotate API credentials periodically

## Troubleshooting

### "No credentials found" Error
Ensure the user's credential file exists at `users/<username>/credentials.env` and contains valid API credentials.

### "Verification failed" Error
Check that:
- Phone number is in international format (+country_code_number)
- API credentials are correct
- You're entering the code exactly as received

### "Session expired" Error
Run the verification process again:
```bash
./tgm verify start <username>
```

## Directory Structure

```
telegram_service/
├── users/                  # User credentials (protected)
│   ├── myuser/
│   │   └── credentials.env
│   └── ...
├── auth/                   # Authentication database (protected)
│   ├── auth.db
│   └── .master_key
├── telegram_cache/         # Message cache (protected)
├── logs/                   # Audit logs
├── scripts/                # Core functionality
└── config/                 # Service configuration
```

All directories marked as "protected" are excluded from version control and should never be shared publicly.
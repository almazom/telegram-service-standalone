# Authentication & Error Handling Guide
# Telegram Service Multi-User API

## Table of Contents
1. [Authentication Overview](#authentication-overview)
2. [Authentication Methods](#authentication-methods)
3. [Token Management](#token-management)
4. [Error Handling](#error-handling)
5. [Error Codes Reference](#error-codes-reference)
6. [Security Best Practices](#security-best-practices)
7. [Rate Limiting](#rate-limiting)
8. [Common Issues & Solutions](#common-issues--solutions)

## Authentication Overview

The Telegram Service API uses multiple authentication methods to ensure security while providing flexibility for different use cases:

- **Bearer Token Authentication** - Primary method using JWT tokens
- **API Key Authentication** - For service-to-service communication
- **Username/Password** - For initial authentication to obtain tokens

### Authentication Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────▶│  API Login  │────▶│   Tokens    │
└─────────────┘     └─────────────┘     └─────────────┘
       │                    │                    │
       │                    │                    ▼
       │              ┌─────────────┐     ┌─────────────┐
       └─────────────▶│ API Request │────▶│   Response  │
                      └─────────────┘     └─────────────┘
```

## Authentication Methods

### 1. Bearer Token Authentication (Primary)

**Most Secure Method** - Use this for production applications

```bash
# Login to get tokens
curl -X POST https://api.telegram-service.com/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "password": "your_password"
  }'

# Response
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "Bearer",
    "expires_in": 86400,
    "user": {
      "id": 123,
      "username": "your_username",
      "authorization_level": "manager"
    }
  }
}

# Use token in subsequent requests
curl -X GET https://api.telegram-service.com/v1/users \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**Python Example:**
```python
from telegram_service_sdk import TelegramServiceClient

client = TelegramServiceClient("https://api.telegram-service.com/v1")

# Login
login_result = client.login("your_username", "your_password")
print(f"Access Token: {login_result['data']['access_token']}")

# Token is automatically used in subsequent requests
users = client.list_users()
```

**JavaScript Example:**
```javascript
const { TelegramServiceClient } = require('telegram-service-sdk');

const client = new TelegramServiceClient({
    baseUrl: 'https://api.telegram-service.com/v1'
});

// Login
const loginResult = await client.login('your_username', 'your_password');
console.log(`Access Token: ${loginResult.data.access_token}`);

// Token is automatically used in subsequent requests
const users = await client.listUsers();
```

### 2. API Key Authentication

**For Service-to-Service Communication** - Use this for server-to-server integrations

```bash
# Include API key in header
curl -X GET https://api.telegram-service.com/v1/users \
  -H "X-API-Key: your_api_key_here"
```

**Configuration:**
```python
client = TelegramServiceClient(
    base_url="https://api.telegram-service.com/v1",
    api_key="your_api_key_here"
)
```

### 3. Combined Authentication

**Enhanced Security** - Use both API key and bearer token for maximum security

```bash
curl -X POST https://api.telegram-service.com/v1/telegram/send \
  -H "X-API-Key: your_api_key_here" \
  -H "Authorization: Bearer your_access_token" \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "@example",
    "message": "Secure message",
    "user_context": "alice"
  }'
```

## Token Management

### Token Lifecycle

```javascript
// Token structure
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 86400,  // 24 hours
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Token Refresh

**Automatic Refresh (Recommended):**
```python
# SDK handles token refresh automatically
client = TelegramServiceClient("https://api.telegram-service.com/v1")
client.login("username", "password")

# Token will be refreshed automatically when needed
users = client.list_users()  # Works even if token expired
```

**Manual Refresh:**
```python
if client.is_token_expired():
    client.refresh_token()
```

### Token Storage Best Practices

**Secure Storage:**
```python
import os
from cryptography.fernet import Fernet

# Encrypt tokens before storing
key = Fernet.generate_key()
cipher = Fernet(key)

# Store encrypted token
encrypted_token = cipher.encrypt(access_token.encode())

# Retrieve and decrypt
decrypted_token = cipher.decrypt(encrypted_token).decode()
```

**Environment Variables:**
```bash
export TELEGRAM_SERVICE_TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
export TELEGRAM_SERVICE_API_KEY="your_api_key_here"
```

## Error Handling

### Error Response Structure

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": {
      "username": "Username must be between 3 and 50 characters",
      "phone_number": "Phone number must be in E.164 format"
    },
    "field": "username"
  }
}
```

### Error Handling by Language

**Python Error Handling:**
```python
from telegram_service_sdk import (
    TelegramServiceClient, 
    AuthenticationError, 
    ValidationError, 
    RateLimitError
)

try:
    client = TelegramServiceClient("https://api.telegram-service.com/v1")
    client.login("username", "wrong_password")
    
except AuthenticationError as e:
    print(f"Authentication failed: {e}")
    print(f"Error code: {e.code}")
    
except ValidationError as e:
    print(f"Validation error: {e}")
    # Handle field-specific errors
    if e.details:
        for field, error_msg in e.details.items():
            print(f"Field '{field}': {error_msg}")
            
except RateLimitError as e:
    print(f"Rate limited. Retry after {e.retry_after} seconds")
    # Implement exponential backoff
    import time
    time.sleep(e.retry_after)
    
except TelegramServiceError as e:
    print(f"API error: {e.message}")
    print(f"Error code: {e.code}")
```

**JavaScript Error Handling:**
```javascript
const { TelegramServiceClient, AuthenticationError, ValidationError } = require('telegram-service-sdk');

async function makeApiCall() {
    const client = new TelegramServiceClient({
        baseUrl: 'https://api.telegram-service.com/v1'
    });
    
    try {
        await client.login('username', 'wrong_password');
        
    } catch (error) {
        if (error instanceof AuthenticationError) {
            console.log(`Authentication failed: ${error.message}`);
            console.log(`Error code: ${error.code}`);
            
        } else if (error instanceof ValidationError) {
            console.log(`Validation error: ${error.message}`);
            // Handle field-specific errors
            if (error.details) {
                Object.entries(error.details).forEach(([field, errorMsg]) => {
                    console.log(`Field '${field}': ${errorMsg}`);
                });
            }
            
        } else if (error instanceof RateLimitError) {
            console.log(`Rate limited. Retry after ${error.retryAfter} seconds`);
            // Implement exponential backoff
            await new Promise(resolve => setTimeout(resolve, error.retryAfter * 1000));
            
        } else {
            console.log(`API error: ${error.message}`);
            console.log(`Error code: ${error.code}`);
        }
    }
}
```

## Error Codes Reference

### Authentication Errors (4xx)

| Code | HTTP Status | Description | Solution |
|------|-------------|-------------|----------|
| `UNAUTHORIZED` | 401 | Invalid or missing authentication | Check access token and login again |
| `INVALID_TOKEN` | 401 | Token is invalid or expired | Refresh token or login again |
| `INSUFFICIENT_PERMISSIONS` | 403 | User lacks required permissions | Check user authorization level |
| `ACCOUNT_LOCKED` | 403 | Account is locked due to security | Contact administrator |
| `TWO_FACTOR_REQUIRED` | 401 | 2FA code required | Provide 2FA code during login |

### Validation Errors (400)

| Code | HTTP Status | Description | Solution |
|------|-------------|-------------|----------|
| `VALIDATION_ERROR` | 400 | Invalid request parameters | Check field validation in error.details |
| `INVALID_PHONE_NUMBER` | 400 | Phone number format invalid | Use E.164 format (+1234567890) |
| `USERNAME_EXISTS` | 409 | Username already taken | Choose different username |
| `INVALID_API_CREDENTIALS` | 400 | Telegram API credentials invalid | Verify API ID and hash from my.telegram.org |
| `WEAK_PASSWORD` | 400 | Password doesn't meet requirements | Use stronger password (8+ chars, mixed case, numbers) |

### Operation Errors (400-404)

| Code | HTTP Status | Description | Solution |
|------|-------------|-------------|----------|
| `USER_NOT_FOUND` | 404 | User doesn't exist | Check username spelling |
| `NOT_AUTHORIZED` | 403 | Operation not permitted | Check user permissions |
| `VERIFICATION_REQUIRED` | 400 | Phone verification needed | Complete phone verification first |
| `INVALID_VERIFICATION_CODE` | 400 | Wrong verification code | Request new code and try again |
| `SESSION_EXPIRED` | 400 | Telegram session expired | Revoke and re-verify phone number |
| `CHANNEL_NOT_FOUND` | 404 | Telegram channel doesn't exist | Check channel name and permissions |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | Wait and retry with exponential backoff |

### System Errors (5xx)

| Code | HTTP Status | Description | Solution |
|------|-------------|-------------|----------|
| `INTERNAL_ERROR` | 500 | Server error | Retry after delay, contact support if persists |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable | Retry after delay |
| `DATABASE_ERROR` | 500 | Database operation failed | Retry after delay, contact support if persists |

## Security Best Practices

### 1. Secure Credential Storage

```python
# Never hardcode credentials
# ❌ BAD
api_key = "sk-1234567890abcdef"

# ✅ GOOD - Use environment variables
import os
api_key = os.getenv('TELEGRAM_SERVICE_API_KEY')

# ✅ BETTER - Use encrypted storage
from cryptography.fernet import Fernet
import keyring

# Store encrypted
key = Fernet.generate_key()
cipher = Fernet(key)
encrypted_token = cipher.encrypt(access_token.encode())
keyring.set_password("telegram_service", "token_key", key.decode())

# Retrieve
decrypted_token = cipher.decrypt(encrypted_token).decode()
```

### 2. Token Rotation

```python
import threading
import time

class TokenManager:
    def __init__(self, client):
        self.client = client
        self.refresh_thread = None
        self.stop_refresh = False
    
    def start_auto_refresh(self):
        """Start automatic token refresh"""
        def refresh_loop():
            while not self.stop_refresh:
                try:
                    if self.client.is_token_expired():
                        self.client.refresh_token()
                        print("Token refreshed automatically")
                    
                    # Check every 5 minutes
                    time.sleep(300)
                    
                except Exception as e:
                    print(f"Token refresh failed: {e}")
                    # Retry in 1 minute
                    time.sleep(60)
        
        self.refresh_thread = threading.Thread(target=refresh_loop, daemon=True)
        self.refresh_thread.start()
    
    def stop_auto_refresh(self):
        """Stop automatic token refresh"""
        self.stop_refresh = True
        if self.refresh_thread:
            self.refresh_thread.join()
```

### 3. Request Validation

```python
import re

def validate_phone_number(phone):
    """Validate phone number format"""
    pattern = r'^\+[1-9]\d{1,14}$'
    if not re.match(pattern, phone):
        raise ValueError("Phone number must be in E.164 format (+1234567890)")
    return phone

def validate_username(username):
    """Validate username format"""
    if not re.match(r'^[a-zA-Z0-9_-]{3,50}$', username):
        raise ValueError("Username must be 3-50 characters, alphanumeric, underscore, or hyphen")
    return username

def sanitize_input(text):
    """Sanitize user input"""
    # Remove potential XSS
    text = re.sub(r'<[^>]+>', '', text)
    # Limit length
    return text[:4096]  # Telegram message limit
```

### 4. Audit Logging

```python
import logging
from datetime import datetime

class SecurityAudit:
    def __init__(self, client):
        self.client = client
        self.logger = logging.getLogger('security_audit')
    
    def log_operation(self, operation, username, success, details=None):
        """Log security-relevant operations"""
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'username': username,
            'success': success,
            'details': details or {}
        }
        
        # Log locally
        self.logger.info(f"SECURITY: {operation} by {username} - {'SUCCESS' if success else 'FAILED'}")
        
        # Send to API audit log
        try:
            self.client.log_operation(operation, username, success, details)
        except Exception as e:
            self.logger.error(f"Failed to send audit log: {e}")
```

## Rate Limiting

### Rate Limit Headers

All responses include rate limiting headers:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642683600
X-RateLimit-Reset-After: 3600
```

### Rate Limit Tiers

| Tier | Requests/minute | Requests/hour | Description |
|------|----------------|---------------|-------------|
| Free | 60 | 1,000 | Basic tier for development |
| Pro | 300 | 10,000 | Professional tier |
| Enterprise | 1,000 | 50,000 | Enterprise tier |

### Exponential Backoff

```python
import time
import random

def exponential_backoff(attempt, base_delay=1, max_delay=60):
    """Calculate exponential backoff delay"""
    delay = min(base_delay * (2 ** attempt) + random.uniform(0, 1), max_delay)
    return delay

def make_request_with_retry(client, operation, max_retries=3):
    """Make API request with exponential backoff retry"""
    for attempt in range(max_retries + 1):
        try:
            return operation()
            
        except RateLimitError as e:
            if attempt < max_retries:
                delay = exponential_backoff(attempt)
                print(f"Rate limited. Waiting {delay:.1f} seconds...")
                time.sleep(delay)
            else:
                raise
                
        except Exception as e:
            if attempt < max_retries:
                delay = exponential_backoff(attempt)
                print(f"Request failed. Retrying in {delay:.1f} seconds...")
                time.sleep(delay)
            else:
                raise
```

## Common Issues & Solutions

### Issue 1: "Authentication Required" Error

**Problem:** Getting 401 Unauthorized errors

**Solutions:**
1. Check if you're logged in
2. Verify token hasn't expired
3. Ensure Authorization header is correct format
4. Check if API key is valid

```python
# Debug authentication
print(f"Access token present: {bool(client.access_token)}")
print(f"Token expired: {client.is_token_expired()}")
print(f"API key present: {bool(client.api_key)}")
```

### Issue 2: "Invalid Phone Number" Error

**Problem:** Phone verification fails

**Solutions:**
1. Use E.164 format (+1234567890)
2. Include country code
3. Remove spaces and special characters
4. Verify number is active

```python
# Format phone number correctly
def format_phone_number(number):
    # Remove all non-digits
    digits = re.sub(r'\D', '', number)
    
    # Add + if not present
    if not digits.startswith('+'):
        digits = '+' + digits
    
    # Validate format
    if not re.match(r'^\+[1-9]\d{1,14}$', digits):
        raise ValueError("Invalid phone number format")
    
    return digits
```

### Issue 3: Rate Limiting

**Problem:** Getting 429 Too Many Requests

**Solutions:**
1. Implement exponential backoff
2. Reduce request frequency
3. Upgrade to higher tier plan
4. Use batch operations where available

### Issue 4: Token Expiration

**Problem:** Operations fail due to expired tokens

**Solutions:**
1. Implement automatic token refresh
2. Check token expiration before operations
3. Handle refresh failures gracefully
4. Store refresh tokens securely

```python
# Robust token management
class TokenManager:
    def __init__(self, client):
        self.client = client
        self.refresh_lock = threading.Lock()
    
    def ensure_valid_token(self):
        """Ensure token is valid, refresh if needed"""
        with self.refresh_lock:
            if self.client.is_token_expired():
                try:
                    self.client.refresh_token()
                except Exception as e:
                    # If refresh fails, try login again
                    self.client.login(self.username, self.password)
```

### Issue 5: Network Timeouts

**Problem:** Requests timing out

**Solutions:**
1. Increase timeout values
2. Implement retry logic
3. Check network connectivity
4. Use connection pooling

```python
# Configure timeouts
client = TelegramServiceClient(
    base_url="https://api.telegram-service.com/v1",
    timeout=60  # Increase to 60 seconds
)

# Add retry logic
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def resilient_api_call():
    return client.list_users()
```

## Testing Authentication

### Test Script

```python
#!/usr/bin/env python3
"""Test authentication and error handling"""

from telegram_service_sdk import TelegramServiceClient, AuthenticationError, ValidationError
import sys

def test_authentication():
    """Test various authentication scenarios"""
    client = TelegramServiceClient("https://api.telegram-service.com/v1")
    
    print("Testing Authentication & Error Handling")
    print("=" * 50)
    
    # Test 1: Invalid credentials
    print("\n1. Testing invalid credentials...")
    try:
        client.login("invalid_user", "wrong_password")
        print("❌ Should have failed")
    except AuthenticationError as e:
        print(f"✅ Correctly caught: {e}")
    
    # Test 2: Valid login (replace with real credentials)
    print("\n2. Testing valid login...")
    try:
        # Replace with real credentials
        client.login("your_username", "your_password")
        print("✅ Login successful")
        
        # Test 3: Token validation
        print("\n3. Testing token validation...")
        print(f"Token expired: {client.is_token_expired()}")
        
        # Test 4: Make authenticated request
        print("\n4. Testing authenticated request...")
        users = client.list_users(limit=1)
        print(f"✅ Found {len(users['data']['users'])} users")
        
        # Test 5: Invalid request
        print("\n5. Testing invalid request...")
        try:
            client.create_user("", "", "")  # Invalid data
        except ValidationError as e:
            print(f"✅ Correctly caught validation error: {e}")
        
        # Logout
        print("\n6. Testing logout...")
        client.logout()
        print("✅ Logout successful")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = test_authentication()
    sys.exit(0 if success else 1)
```

## Security Checklist

### Before Production Deployment

- [ ] Use HTTPS for all API communications
- [ ] Store credentials securely (never in code)
- [ ] Implement token rotation
- [ ] Set up audit logging
- [ ] Configure rate limiting
- [ ] Validate all inputs
- [ ] Handle all error cases
- [ ] Implement retry logic with backoff
- [ ] Monitor for security events
- [ ] Keep SDK updated
- [ ] Review authorization levels
- [ ] Test error scenarios

### Monitoring & Alerting

```python
import logging
import smtplib
from email.mime.text import MimeText

class SecurityMonitor:
    def __init__(self):
        self.logger = logging.getLogger('security')
        self.failed_login_threshold = 5
        self.failed_logins = {}
    
    def log_failed_login(self, username, ip_address):
        """Log failed login attempts"""
        key = f"{username}:{ip_address}"
        self.failed_logins[key] = self.failed_logins.get(key, 0) + 1
        
        if self.failed_logins[key] >= self.failed_login_threshold:
            self.send_security_alert(f"Multiple failed logins for {username} from {ip_address}")
    
    def send_security_alert(self, message):
        """Send security alert notification"""
        self.logger.critical(f"SECURITY ALERT: {message}")
        # Implement email/SMS notification
```

This comprehensive guide covers all aspects of authentication and error handling for the Telegram Service Multi-User API. Follow these best practices to ensure secure and reliable integration.
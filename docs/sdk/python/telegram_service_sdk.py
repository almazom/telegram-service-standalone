# Telegram Service SDK - Python
# Complete Python SDK for Telegram Service Multi-User API

import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging

class TelegramServiceError(Exception):
    """Base exception for Telegram Service API errors"""
    pass

class AuthenticationError(TelegramServiceError):
    """Authentication-related errors"""
    pass

class ValidationError(TelegramServiceError):
    """Validation errors"""
    pass

class RateLimitError(TelegramServiceError):
    """Rate limiting errors"""
    pass

class TelegramServiceClient:
    """
    Python SDK for Telegram Service Multi-User API
    
    Complete client library for managing multiple Telegram users with
    secure authentication, role-based authorization, and comprehensive
    audit logging.
    
    Example:
        client = TelegramServiceClient(
            base_url="https://api.telegram-service.com/v1",
            api_key="your_api_key"
        )
        
        # Login
        client.login("username", "password")
        
        # Create user
        user = client.create_user(
            username="alice",
            phone_number="+1234567890",
            display_name="Alice Johnson"
        )
        
        # Send message
        message = client.send_message(
            channel="@example_channel",
            message="Hello from API!",
            user_context="alice"
        )
    """
    
    def __init__(self, base_url: str = "https://api.telegram-service.com/v1", 
                 api_key: str = None, timeout: int = 30):
        """
        Initialize Telegram Service client
        
        Args:
            base_url: API base URL
            api_key: Optional API key for enhanced security
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.access_token = None
        self.refresh_token = None
        self.token_expires_at = None
        
        # Set up logging
        self.logger = logging.getLogger(__name__)
        
        # Create session for connection pooling
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'TelegramService-PythonSDK/1.0.0'
        })
        
        if api_key:
            self.session.headers.update({'X-API-Key': api_key})
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, 
                     params: Dict = None, authenticated: bool = True) -> Dict:
        """
        Make HTTP request to API
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint
            data: Request body data
            params: Query parameters
            authenticated: Whether request requires authentication
            
        Returns:
            API response data
            
        Raises:
            Various TelegramServiceError subclasses
        """
        url = f"{self.base_url}{endpoint}"
        
        # Add authentication if required
        if authenticated and self.access_token:
            self.session.headers.update({
                'Authorization': f'Bearer {self.access_token}'
            })
        elif authenticated and not self.access_token:
            raise AuthenticationError("Access token required. Please login first.")
        
        try:
            self.logger.debug(f"Making {method} request to {url}")
            
            response = self.session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                timeout=self.timeout
            )
            
            # Handle different status codes
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                raise RateLimitError(f"Rate limit exceeded. Retry after {retry_after} seconds.")
            
            response_data = response.json()
            
            # Check for API errors
            if not response_data.get('success', False):
                error = response_data.get('error', {})
                error_code = error.get('code', 'UNKNOWN_ERROR')
                error_message = error.get('message', 'Unknown error occurred')
                
                if response.status_code == 400:
                    raise ValidationError(f"{error_code}: {error_message}")
                elif response.status_code == 401:
                    raise AuthenticationError(f"{error_code}: {error_message}")
                elif response.status_code == 403:
                    raise TelegramServiceError(f"{error_code}: {error_message}")
                elif response.status_code == 404:
                    raise TelegramServiceError(f"{error_code}: {error_message}")
                else:
                    raise TelegramServiceError(f"{error_code}: {error_message}")
            
            return response_data
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            raise TelegramServiceError(f"Request failed: {e}")
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON response: {e}")
            raise TelegramServiceError(f"Invalid JSON response: {e}")
    
    def login(self, username: str, password: str, two_factor_code: str = None) -> Dict:
        """
        Authenticate user and obtain access token
        
        Args:
            username: User's username
            password: User's password
            two_factor_code: Optional 2FA code
            
        Returns:
            Login response with tokens and user info
            
        Example:
            response = client.login("alice", "secure_password")
            print(f"Logged in as {response['data']['user']['username']}")
        """
        data = {
            "username": username,
            "password": password
        }
        
        if two_factor_code:
            data["two_factor_code"] = two_factor_code
        
        response = self._make_request('POST', '/auth/login', data=data, authenticated=False)
        
        # Store tokens
        if response.get('data'):
            token_data = response['data']
            self.access_token = token_data.get('access_token')
            self.refresh_token = token_data.get('refresh_token')
            
            # Calculate token expiration
            expires_in = token_data.get('expires_in', 86400)  # Default 24 hours
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        self.logger.info(f"Successfully logged in as {username}")
        return response
    
    def logout(self) -> Dict:
        """
        Logout current user and invalidate tokens
        
        Returns:
            Logout response
            
        Example:
            client.logout()
            print("Successfully logged out")
        """
        response = self._make_request('POST', '/auth/logout')
        
        # Clear tokens
        self.access_token = None
        self.refresh_token = None
        self.token_expires_at = None
        
        # Remove authorization header
        if 'Authorization' in self.session.headers:
            del self.session.headers['Authorization']
        
        self.logger.info("Successfully logged out")
        return response
    
    def refresh_token(self) -> Dict:
        """
        Refresh access token using refresh token
        
        Returns:
            Token refresh response
            
        Example:
            if client.is_token_expired():
                client.refresh_token()
        """
        if not self.refresh_token:
            raise AuthenticationError("No refresh token available")
        
        data = {"refresh_token": self.refresh_token}
        response = self._make_request('POST', '/auth/refresh', data=data)
        
        # Update tokens
        if response.get('data'):
            token_data = response['data']
            self.access_token = token_data.get('access_token')
            if token_data.get('refresh_token'):
                self.refresh_token = token_data.get('refresh_token')
            
            # Update expiration
            expires_in = token_data.get('expires_in', 86400)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        self.logger.info("Token refreshed successfully")
        return response
    
    def is_token_expired(self) -> bool:
        """Check if current access token is expired"""
        if not self.token_expires_at:
            return True
        return datetime.now() >= self.token_expires_at
    
    # User Management Methods
    def list_users(self, page: int = 1, limit: int = 20, 
                   authorization_level: str = None, is_active: bool = None) -> Dict:
        """
        List all users with optional filtering
        
        Args:
            page: Page number for pagination
            limit: Number of users per page
            authorization_level: Filter by authorization level
            is_active: Filter by active status
            
        Returns:
            User list with pagination info
            
        Example:
            users = client.list_users(limit=50)
            for user in users['data']['users']:
                print(f"{user['username']}: {user['display_name']}")
        """
        params = {
            'page': page,
            'limit': limit
        }
        
        if authorization_level:
            params['authorization_level'] = authorization_level
        
        if is_active is not None:
            params['is_active'] = is_active
        
        return self._make_request('GET', '/users', params=params)
    
    def create_user(self, username: str, phone_number: str, display_name: str,
                   api_id: str = None, api_hash: str = None, 
                   authorization_level: str = "user") -> Dict:
        """
        Create new user
        
        Args:
            username: Unique username
            phone_number: Phone number in E.164 format
            display_name: Display name
            api_id: Telegram API ID
            api_hash: Telegram API Hash
            authorization_level: User authorization level
            
        Returns:
            Created user details
            
        Example:
            user = client.create_user(
                username="alice",
                phone_number="+1234567890",
                display_name="Alice Johnson",
                api_id="12345",
                api_hash="abcdef123456"
            )
            print(f"Created user: {user['data']['username']}")
        """
        data = {
            "username": username,
            "phone_number": phone_number,
            "display_name": display_name,
            "authorization_level": authorization_level
        }
        
        if api_id:
            data["api_id"] = api_id
        
        if api_hash:
            data["api_hash"] = api_hash
        
        return self._make_request('POST', '/users', data=data)
    
    def get_user(self, username: str) -> Dict:
        """
        Get user details
        
        Args:
            username: Username to retrieve
            
        Returns:
            User details
            
        Example:
            user = client.get_user("alice")
            print(f"User: {user['data']['display_name']}")
            print(f"Status: {'Active' if user['data']['is_active'] else 'Inactive'}")
        """
        return self._make_request('GET', f'/users/{username}')
    
    def update_user(self, username: str, **kwargs) -> Dict:
        """
        Update user information
        
        Args:
            username: Username to update
            **kwargs: Fields to update (phone_number, display_name, authorization_level, is_active, api_id, api_hash)
            
        Returns:
            Updated user details
            
        Example:
            updated = client.update_user("alice", display_name="Alice Smith")
            print(f"Updated display name: {updated['data']['display_name']}")
        """
        allowed_fields = ['phone_number', 'display_name', 'authorization_level', 
                         'is_active', 'api_id', 'api_hash']
        
        data = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not data:
            raise ValueError("No valid fields to update")
        
        return self._make_request('PUT', f'/users/{username}', data=data)
    
    def delete_user(self, username: str) -> Dict:
        """
        Delete user (requires confirmation)
        
        Args:
            username: Username to delete
            
        Returns:
            Deletion confirmation
            
        Example:
            result = client.delete_user("alice")
            print(result['message'])
        """
        return self._make_request('DELETE', f'/users/{username}', params={'confirm': True})
    
    # Verification Methods
    def start_verification(self, username: str, api_id: str = None, api_hash: str = None) -> Dict:
        """
        Start phone verification process
        
        Args:
            username: Username to verify
            api_id: Optional Telegram API ID
            api_hash: Optional Telegram API Hash
            
        Returns:
            Verification initiation response
            
        Example:
            result = client.start_verification("alice")
            print(f"Code sent to: {result['data']['phone_number']}")
        """
        data = {}
        if api_id:
            data["api_id"] = api_id
        if api_hash:
            data["api_hash"] = api_hash
        
        return self._make_request('POST', f'/users/{username}/verification/start', data=data)
    
    def complete_verification(self, username: str, verification_code: str, 
                            password: str = None) -> Dict:
        """
        Complete phone verification
        
        Args:
            username: Username being verified
            verification_code: 5-6 digit verification code
            password: Optional 2FA password
            
        Returns:
            Verification completion response
            
        Example:
            result = client.complete_verification("alice", "123456")
            if result['data']['session_created']:
                print("Verification successful!")
        """
        data = {"verification_code": verification_code}
        if password:
            data["password"] = password
        
        return self._make_request('POST', f'/users/{username}/verification/complete', data=data)
    
    def get_verification_status(self, username: str) -> Dict:
        """
        Get verification status
        
        Args:
            username: Username to check
            
        Returns:
            Current verification status
            
        Example:
            status = client.get_verification_status("alice")
            print(f"Status: {status['data']['verification_status']}")
        """
        return self._make_request('GET', f'/users/{username}/verification/status')
    
    def revoke_session(self, username: str) -> Dict:
        """
        Revoke user session
        
        Args:
            username: Username whose session to revoke
            
        Returns:
            Session revocation confirmation
            
        Example:
            result = client.revoke_session("alice")
            print("Session revoked")
        """
        return self._make_request('POST', f'/users/{username}/verification/revoke')
    
    # Telegram Operations
    def send_message(self, channel: str, message: str, user_context: str,
                    media_url: str = None, silent: bool = False) -> Dict:
        """
        Send message to Telegram channel
        
        Args:
            channel: Channel name (with or without @)
            message: Message content (max 4096 chars)
            user_context: Username performing the operation
            media_url: Optional media URL to attach
            silent: Send silently (no notification)
            
        Returns:
            Message sending confirmation
            
        Example:
            result = client.send_message(
                channel="@mychannel",
                message="Hello from API!",
                user_context="alice"
            )
            print(f"Message sent with ID: {result['data']['message_id']}")
        """
        data = {
            "channel": channel,
            "message": message,
            "user_context": user_context,
            "silent": silent
        }
        
        if media_url:
            data["media_url"] = media_url
        
        return self._make_request('POST', '/telegram/send', data=data)
    
    def fetch_messages(self, channel: str, limit: int = 100, offset_id: int = 0,
                      user_context: str = None, use_anchor: bool = True) -> Dict:
        """
        Fetch messages from Telegram channel
        
        Args:
            channel: Channel name (with or without @)
            limit: Maximum messages to fetch (1-1000)
            offset_id: Message ID to start from (0 for latest)
            user_context: Username performing the operation
            use_anchor: Use temporal anchoring
            
        Returns:
            Fetched messages
            
        Example:
            messages = client.fetch_messages(
                channel="@newschannel",
                limit=50,
                user_context="john"
            )
            print(f"Fetched {messages['data']['message_count']} messages")
        """
        params = {
            "channel": channel,
            "limit": limit,
            "offset_id": offset_id,
            "use_anchor": use_anchor
        }
        
        if user_context:
            params["user_context"] = user_context
        
        return self._make_request('GET', '/telegram/fetch', params=params)
    
    def read_messages(self, channel: str, filter_type: str = "today", 
                     search: str = None, user_context: str = None,
                     from_date: str = None, to_date: str = None) -> Dict:
        """
        Read filtered messages
        
        Args:
            channel: Channel name (with or without @)
            filter_type: Filter type (today, yesterday, week, month, all)
            search: Search term for message content
            user_context: Username performing the operation
            from_date: Filter from date (ISO 8601)
            to_date: Filter to date (ISO 8601)
            
        Returns:
            Filtered messages
            
        Example:
            messages = client.read_messages(
                channel="@mychannel",
                filter_type="today",
                user_context="alice"
            )
            print(f"Found {messages['data']['message_count']} messages today")
        """
        params = {
            "channel": channel,
            "filter": filter_type
        }
        
        if search:
            params["search"] = search
        
        if user_context:
            params["user_context"] = user_context
        
        if from_date:
            params["from_date"] = from_date
        
        if to_date:
            params["to_date"] = to_date
        
        return self._make_request('GET', '/telegram/read', params=params)
    
    # Audit Methods
    def get_audit_logs(self, username: str = None, operation: str = None,
                      start_date: str = None, end_date: str = None,
                      success_only: bool = None, limit: int = 100) -> Dict:
        """
        Get audit logs with filtering
        
        Args:
            username: Filter by username
            operation: Filter by operation type
            start_date: Filter from date (ISO 8601)
            end_date: Filter to date (ISO 8601)
            success_only: Show only successful operations
            limit: Maximum logs to return
            
        Returns:
            Audit logs
            
        Example:
            logs = client.get_audit_logs(username="alice", limit=20)
            for log in logs['data']['logs']:
                print(f"{log['timestamp']}: {log['operation']} - {log['username']}")
        """
        params = {'limit': limit}
        
        if username:
            params['username'] = username
        
        if operation:
            params['operation'] = operation
        
        if start_date:
            params['start_date'] = start_date
        
        if end_date:
            params['end_date'] = end_date
        
        if success_only is not None:
            params['success_only'] = success_only
        
        return self._make_request('GET', '/audit/logs', params=params)
    
    def get_audit_statistics(self, days: int = 30) -> Dict:
        """
        Get audit statistics
        
        Args:
            days: Number of days to analyze (1-365)
            
        Returns:
            Operation statistics
            
        Example:
            stats = client.get_audit_statistics(days=7)
            print(f"Success rate: {stats['data']['success_rate']:.1f}%")
        """
        params = {'days': days}
        return self._make_request('GET', '/audit/statistics', params=params)
    
    def get_security_events(self, severity: str = None, limit: int = 50) -> Dict:
        """
        Get security events
        
        Args:
            severity: Filter by severity (low, medium, high, critical)
            limit: Maximum events to return
            
        Returns:
            Security events
            
        Example:
            events = client.get_security_events(severity="high", limit=10)
            for event in events['data']:
                print(f"{event['event_type']}: {event['severity']}")
        """
        params = {'limit': limit}
        
        if severity:
            params['severity'] = severity
        
        return self._make_request('GET', '/audit/security-events', params=params)


# Convenience functions for quick usage
def quick_send_message(api_url: str, api_key: str, channel: str, message: str, 
                      user_context: str, username: str = None, password: str = None) -> Dict:
    """
    Quick function to send a message without full client setup
    
    Args:
        api_url: API base URL
        api_key: API key for authentication
        channel: Channel to send to
        message: Message content
        user_context: User context
        username: Username (if not using API key)
        password: Password (if not using API key)
        
    Returns:
        Message sending result
        
    Example:
        result = quick_send_message(
            api_url="https://api.telegram-service.com/v1",
            api_key="your_api_key",
            channel="@mychannel",
            message="Hello from quick function!",
            user_context="alice"
        )
    """
    client = TelegramServiceClient(api_url, api_key)
    
    if username and password:
        client.login(username, password)
    
    return client.send_message(channel, message, user_context)


def quick_create_user(api_url: str, username: str, password: str,
                     new_username: str, phone_number: str, display_name: str,
                     api_id: str = None, api_hash: str = None) -> Dict:
    """
    Quick function to create a user
    
    Args:
        api_url: API base URL
        username: Admin username
        password: Admin password
        new_username: New user username
        phone_number: New user phone number
        display_name: New user display name
        api_id: Optional API ID
        api_hash: Optional API Hash
        
    Returns:
        User creation result
        
    Example:
        result = quick_create_user(
            api_url="https://api.telegram-service.com/v1",
            username="admin",
            password="admin_password",
            new_username="bob",
            phone_number="+1234567890",
            display_name="Bob Smith"
        )
    """
    client = TelegramServiceClient(api_url)
    client.login(username, password)
    
    return client.create_user(new_username, phone_number, display_name, api_id, api_hash)


# Example usage and testing
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Example usage
    print("Telegram Service Python SDK Example")
    print("=" * 50)
    
    # Initialize client
    client = TelegramServiceClient(
        base_url="https://api.telegram-service.com/v1",
        api_key="your_api_key_here"
    )
    
    try:
        # Login
        print("1. Logging in...")
        login_result = client.login("admin_user", "admin_password")
        print(f"✅ Logged in as {login_result['data']['user']['username']}")
        
        # Create user
        print("\n2. Creating user...")
        user_result = client.create_user(
            username="alice_demo",
            phone_number="+1234567890",
            display_name="Alice Demo",
            api_id="12345",
            api_hash="abcdef123456789"
        )
        print(f"✅ Created user: {user_result['data']['username']}")
        
        # List users
        print("\n3. Listing users...")
        users = client.list_users(limit=10)
        print(f"✅ Found {len(users['data']['users'])} users")
        
        # Send message
        print("\n4. Sending message...")
        message = client.send_message(
            channel="@test_channel",
            message="Hello from Python SDK! 🐍",
            user_context="alice_demo"
        )
        print(f"✅ Message sent with ID: {message['data']['message_id']}")
        
        # Get audit logs
        print("\n5. Getting audit logs...")
        logs = client.get_audit_logs(limit=5)
        print(f"✅ Found {len(logs['data']['logs'])} log entries")
        
        print("\n🎉 All operations completed successfully!")
        
    except TelegramServiceError as e:
        print(f"❌ Error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        # Logout
        try:
            client.logout()
            print("\n✅ Logged out successfully")
        except:
            pass
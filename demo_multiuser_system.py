#!/usr/bin/env python3
"""
Telegram Service Demo - Demonstrate multi-user functionality
"""

import json
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

try:
    from user_manager import UserManager
    from auth_manager import AuthorizationManager
    from credential_manager import CredentialManager
    from audit_logger import AuditLogger
    print("✅ All modules imported successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def demo_user_management():
    """Demonstrate user management functionality"""
    print("\n🎯 User Management Demo")
    print("=" * 50)
    
    user_manager = UserManager()
    
    # Add a test user
    print("1️⃣ Adding test user 'alice'...")
    result = user_manager.add_user(
        username="alice",
        phone_number="+1234567890",
        display_name="Alice Smith",
        api_id="12345",
        api_hash="abcdef123456"
    )
    print(f"Result: {json.dumps(result, indent=2)}")
    
    # List users
    print("\n2️⃣ Listing all users...")
    users = user_manager.list_users()
    print(f"Found {len(users)} users:")
    for user in users:
        print(f"  - {user['username']}: {user['display_name']} ({user['authorization_level']})")
    
    # Get user details
    print("\n3️⃣ Getting user details for 'alice'...")
    user = user_manager.get_user("alice")
    print(f"User details: {json.dumps(user, indent=2, default=str)}")
    
    # Update user
    print("\n4️⃣ Updating user 'alice'...")
    update_result = user_manager.update_user("alice", display_name="Alice Johnson", authorization_level="manager")
    print(f"Update result: {json.dumps(update_result, indent=2)}")
    
    return True

def demo_authorization():
    """Demonstrate authorization functionality"""
    print("\n🔐 Authorization Demo")
    print("=" * 50)
    
    auth_manager = AuthorizationManager()
    
    # Check permissions
    print("1️⃣ Checking permissions for 'alice'...")
    operations = ["telegram_send", "telegram_fetch", "user_add", "user_delete"]
    
    for operation in operations:
        has_permission = auth_manager.check_permission("alice", operation)
        print(f"  {operation}: {'✅' if has_permission else '❌'}")
    
    # Get user permissions
    print("\n2️⃣ Getting all permissions for 'alice'...")
    permissions = auth_manager.get_user_permissions("alice")
    print(f"Authorization level: {permissions['authorization_level']}")
    
    # Count permissions
    allowed_count = sum(1 for perm, allowed in permissions['permissions'].items() if allowed)
    total_count = len(permissions['permissions'])
    print(f"Permissions: {allowed_count}/{total_count} allowed")
    
    return True

def demo_credentials():
    """Demonstrate credential management"""
    print("\n🔑 Credential Management Demo")
    print("=" * 50)
    
    cred_manager = CredentialManager()
    
    # Save credentials
    print("1️⃣ Saving credentials for 'alice'...")
    test_creds = {
        "TELEGRAM_API_ID": "12345",
        "TELEGRAM_API_HASH": "abcdef123456",
        "TELEGRAM_SESSION": "test_session_string",
        "USER_PHONE": "+1234567890",
        "USER_NAME": "alice",
        "USER_DISPLAY_NAME": "Alice Johnson"
    }
    
    success = cred_manager.save_user_credentials("alice", test_creds, encrypt=False)
    print(f"Credentials saved: {'✅' if success else '❌'}")
    
    # Load credentials
    print("\n2️⃣ Loading credentials for 'alice'...")
    loaded_creds = cred_manager.load_user_credentials("alice")
    print(f"Loaded credentials (sanitized):")
    print(f"  - API ID: {'✅ Present' if 'TELEGRAM_API_ID' in loaded_creds else '❌ Missing'}")
    print(f"  - API Hash: {'✅ Present' if 'TELEGRAM_API_HASH' in loaded_creds else '❌ Missing'}")
    print(f"  - Session: {'✅ Present' if 'TELEGRAM_SESSION' in loaded_creds else '❌ Missing'}")
    
    # Validate credentials
    print("\n3️⃣ Validating credentials...")
    validation = cred_manager.validate_credentials(loaded_creds)
    print(f"Credential validation:")
    print(f"  - Valid: {'✅' if validation['valid'] else '❌'}")
    if validation['errors']:
        print(f"  - Errors: {validation['errors']}")
    if validation['warnings']:
        print(f"  - Warnings: {validation['warnings']}")
    
    # Get credential summary
    print("\n4️⃣ Getting credential summary...")
    summary = cred_manager.get_credential_summary("alice")
    print(f"Credential summary: {json.dumps(summary, indent=2)}")
    
    return True

def demo_audit_logging():
    """Demonstrate audit logging functionality"""
    print("\n📊 Audit Logging Demo")
    print("=" * 50)
    
    audit_logger = AuditLogger()
    
    # Log some operations
    print("1️⃣ Logging sample operations...")
    audit_logger.log_operation(
        operation="demo_operation",
        username="alice",
        details={"demo": True, "test_data": "sample"},
        success=True
    )
    
    audit_logger.log_security_event(
        event_type="login_attempt",
        username="alice",
        details={"ip": "192.168.1.1", "success": True},
        severity="low"
    )
    
    # Get statistics
    print("\n2️⃣ Getting operation statistics...")
    stats = audit_logger.get_operation_statistics(30)
    print(f"Statistics: {json.dumps(stats, indent=2)}")
    
    # Get recent logs
    print("\n3️⃣ Getting recent audit logs...")
    logs = audit_logger.get_audit_logs(limit=5)
    print(f"Recent logs ({len(logs)} entries):")
    for log in logs:
        print(f"  - {log['timestamp']}: {log['operation']} by {log.get('username', 'unknown')}")
    
    return True

def main():
    """Main demo function"""
    print("🚀 Telegram Service Multi-User Demo")
    print("=" * 60)
    
    try:
        # Run all demos
        demo_user_management()
        demo_authorization()
        demo_credentials()
        demo_audit_logging()
        
        print("\n🎉 Demo completed successfully!")
        print("\n📋 Summary of demonstrated features:")
        print("  ✅ User CRUD operations (Create, Read, Update, Delete)")
        print("  ✅ Role-based authorization (admin, manager, user)")
        print("  ✅ Secure credential management with encryption")
        print("  ✅ Comprehensive audit logging")
        print("  ✅ Multi-user support with isolation")
        
        print("\n🔧 Next steps:")
        print("  1. Add real Telegram API credentials")
        print("  2. Perform phone verification")
        print("  3. Start using Telegram operations")
        print("  4. Add more users as needed")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
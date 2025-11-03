#!/usr/bin/env python3
"""
Audit Logger for Telegram Service
Comprehensive logging of all operations for security and debugging
"""

import json
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import hashlib

class AuditLogger:
    """Comprehensive audit logging system"""
    
    def __init__(self, base_dir: str = "/home/almaz/MCP/FALLBACK_SCRIPTS/TELEGRAM_SERVICE_STANDALONE"):
        self.base_dir = Path(base_dir)
        self.logs_dir = self.base_dir / "logs"
        self.auth_dir = self.base_dir / "auth"
        self.db_path = self.auth_dir / "auth.db"
        
        # Ensure directories exist
        self.logs_dir.mkdir(exist_ok=True)
        self.auth_dir.mkdir(exist_ok=True)
        
        # Set up file logging
        self.setup_file_logging()
    
    def setup_file_logging(self):
        """Set up file-based logging"""
        log_file = self.logs_dir / f"telegram_service_{datetime.now().strftime('%Y%m%d')}.log"
        
        # Create logger
        self.logger = logging.getLogger('telegram_service')
        self.logger.setLevel(logging.INFO)
        
        # Create file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        
        # Add handler to logger
        self.logger.addHandler(file_handler)
    
    def log_operation(self, operation: str, user_id: int = None, username: str = None, 
                     details: Dict = None, success: bool = True, 
                     ip_address: str = None, user_agent: str = None) -> bool:
        """Log an operation to the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO audit_log (user_id, operation, details, timestamp, success, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, operation, json.dumps(details) if details else None, 
                  datetime.now(), success, ip_address, user_agent))
            
            conn.commit()
            conn.close()
            
            # Also log to file
            log_message = f"Operation: {operation}"
            if username:
                log_message += f" | User: {username}"
            if details:
                log_message += f" | Details: {json.dumps(details)}"
            log_message += f" | Success: {success}"
            
            if success:
                self.logger.info(log_message)
            else:
                self.logger.error(log_message)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to log operation: {e}")
            return False
    
    def log_security_event(self, event_type: str, username: str = None, 
                          details: Dict = None, severity: str = "medium") -> bool:
        """Log security-related events"""
        try:
            security_details = {
                "event_type": event_type,
                "severity": severity,
                "details": details or {}
            }
            
            # Log as operation with special security flag
            return self.log_operation(
                operation=f"SECURITY_{event_type}",
                username=username,
                details=security_details,
                success=(severity != "high")  # High severity = failed security event
            )
            
        except Exception as e:
            self.logger.error(f"Failed to log security event: {e}")
            return False
    
    def log_telegram_operation(self, operation: str, username: str, channel: str = None,
                              message_count: int = None, details: Dict = None,
                              success: bool = True) -> bool:
        """Log Telegram-specific operations"""
        try:
            telegram_details = {
                "operation": operation,
                "channel": channel,
                "message_count": message_count,
                "details": details or {}
            }
            
            return self.log_operation(
                operation=f"TELEGRAM_{operation}",
                username=username,
                details=telegram_details,
                success=success
            )
            
        except Exception as e:
            self.logger.error(f"Failed to log Telegram operation: {e}")
            return False
    
    def get_audit_logs(self, username: str = None, operation: str = None,
                      start_date: str = None, end_date: str = None,
                      success_only: bool = None, limit: int = 100) -> List[Dict]:
        """Retrieve audit logs with filtering options"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build query
            query = """
                SELECT al.id, al.user_id, u.username, al.operation, al.details,
                       al.timestamp, al.success, al.ip_address, al.user_agent
                FROM audit_log al
                LEFT JOIN users u ON al.user_id = u.id
                WHERE 1=1
            """
            
            params = []
            
            if username:
                query += " AND u.username = ?"
                params.append(username)
            
            if operation:
                query += " AND al.operation = ?"
                params.append(operation)
            
            if start_date:
                query += " AND al.timestamp >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND al.timestamp <= ?"
                params.append(end_date)
            
            if success_only is not None:
                query += " AND al.success = ?"
                params.append(success_only)
            
            query += " ORDER BY al.timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            logs = []
            for row in cursor.fetchall():
                logs.append({
                    "id": row[0],
                    "user_id": row[1],
                    "username": row[2],
                    "operation": row[3],
                    "details": json.loads(row[4]) if row[4] else None,
                    "timestamp": row[5],
                    "success": bool(row[6]),
                    "ip_address": row[7],
                    "user_agent": row[8]
                })
            
            conn.close()
            return logs
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve audit logs: {e}")
            return []
    
    def get_security_events(self, severity: str = None, limit: int = 50) -> List[Dict]:
        """Get security-related events"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = """
                SELECT al.id, al.user_id, u.username, al.operation, al.details,
                       al.timestamp, al.success, al.ip_address
                FROM audit_log al
                LEFT JOIN users u ON al.user_id = u.id
                WHERE al.operation LIKE 'SECURITY_%'
            """
            
            params = []
            
            if severity:
                query += " AND al.details LIKE ?"
                params.append(f'%"severity": "{severity}"%')
            
            query += " ORDER BY al.timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            events = []
            for row in cursor.fetchall():
                details = json.loads(row[4]) if row[4] else {}
                events.append({
                    "id": row[0],
                    "user_id": row[1],
                    "username": row[2],
                    "event_type": row[3].replace("SECURITY_", ""),
                    "details": details.get("details", {}),
                    "severity": details.get("severity", "unknown"),
                    "timestamp": row[5],
                    "ip_address": row[7]
                })
            
            conn.close()
            return events
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve security events: {e}")
            return []
    
    def get_operation_statistics(self, days: int = 30) -> Dict:
        """Get operation statistics for the specified number of days"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Calculate date range
            from datetime import timedelta
            start_date = datetime.now() - timedelta(days=days)
            
            # Get total operations
            cursor.execute('''
                SELECT COUNT(*) FROM audit_log 
                WHERE timestamp >= ?
            ''', (start_date,))
            
            total_operations = cursor.fetchone()[0]
            
            # Get successful operations
            cursor.execute('''
                SELECT COUNT(*) FROM audit_log 
                WHERE timestamp >= ? AND success = 1
            ''', (start_date,))
            
            successful_operations = cursor.fetchone()[0]
            
            # Get operations by type
            cursor.execute('''
                SELECT operation, COUNT(*) as count
                FROM audit_log 
                WHERE timestamp >= ?
                GROUP BY operation
                ORDER BY count DESC
            ''', (start_date,))
            
            operations_by_type = dict(cursor.fetchall())
            
            # Get top users
            cursor.execute('''
                SELECT u.username, COUNT(*) as count
                FROM audit_log al
                JOIN users u ON al.user_id = u.id
                WHERE al.timestamp >= ?
                GROUP BY u.username
                ORDER BY count DESC
                LIMIT 10
            ''', (start_date,))
            
            top_users = dict(cursor.fetchall())
            
            # Get security events count
            cursor.execute('''
                SELECT COUNT(*) FROM audit_log 
                WHERE timestamp >= ? AND operation LIKE 'SECURITY_%'
            ''', (start_date,))
            
            security_events = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "period_days": days,
                "total_operations": total_operations,
                "successful_operations": successful_operations,
                "failed_operations": total_operations - successful_operations,
                "success_rate": (successful_operations / total_operations * 100) if total_operations > 0 else 0,
                "operations_by_type": operations_by_type,
                "top_users": top_users,
                "security_events": security_events
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get operation statistics: {e}")
            return {}
    
    def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        """Clean up audit logs older than specified days"""
        try:
            from datetime import timedelta
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM audit_log WHERE timestamp < ?', (cutoff_date,))
            deleted_count = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            self.logger.info(f"Cleaned up {deleted_count} old audit log entries")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Failed to cleanup old logs: {e}")
            return 0
    
    def generate_audit_report(self, output_file: str = None) -> str:
        """Generate a comprehensive audit report"""
        try:
            if not output_file:
                output_file = self.logs_dir / f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Get statistics
            stats = self.get_operation_statistics(30)
            
            # Get recent security events
            security_events = self.get_security_events(limit=20)
            
            # Get recent operations
            recent_ops = self.get_audit_logs(limit=50)
            
            # Get top operations
            top_ops = self.get_audit_logs(limit=100)
            operation_counts = {}
            for op in top_ops:
                op_type = op["operation"]
                operation_counts[op_type] = operation_counts.get(op_type, 0) + 1
            
            report = {
                "generated_at": datetime.now().isoformat(),
                "summary": {
                    "total_operations_30d": stats.get("total_operations", 0),
                    "success_rate": stats.get("success_rate", 0),
                    "security_events": len(security_events),
                    "unique_operations": len(operation_counts)
                },
                "statistics": stats,
                "security_events": security_events,
                "recent_operations": recent_ops,
                "operation_breakdown": operation_counts
            }
            
            # Write report to file
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            return str(output_file)
            
        except Exception as e:
            self.logger.error(f"Failed to generate audit report: {e}")
            return None


def main():
    """Command-line interface for audit logger"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python audit_logger.py <command> [args...]")
        print("Commands: stats, security, report, cleanup")
        sys.exit(1)
    
    audit_logger = AuditLogger()
    command = sys.argv[1]
    
    try:
        if command == "stats":
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
            stats = audit_logger.get_operation_statistics(days)
            print(json.dumps(stats, indent=2))
        
        elif command == "security":
            severity = sys.argv[2] if len(sys.argv) > 2 else None
            limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
            events = audit_logger.get_security_events(severity, limit)
            print(json.dumps(events, indent=2))
        
        elif command == "report":
            output_file = sys.argv[2] if len(sys.argv) > 2 else None
            report_file = audit_logger.generate_audit_report(output_file)
            if report_file:
                print(f"Audit report generated: {report_file}")
            else:
                print("Failed to generate audit report")
        
        elif command == "cleanup":
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
            deleted = audit_logger.cleanup_old_logs(days)
            print(f"Cleaned up {deleted} old log entries")
        
        else:
            print(f"Unknown command: {command}")
            print("Available commands: stats, security, report, cleanup")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
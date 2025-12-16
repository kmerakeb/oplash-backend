import logging
import json
from datetime import datetime

class SecurityLogger:
    """Centralized security event logging"""
    
    def __init__(self):
        self.logger = logging.getLogger('security')
    
    def log_login_attempt(self, username, ip_address, success, user_agent=''):
        """Log all login attempts"""
        self.logger.info(json.dumps({
            'event': 'login_attempt',
            'username': username,
            'ip_address': ip_address,
            'success': success,
            'user_agent': user_agent,
            'timestamp': datetime.utcnow().isoformat()
        }))
    
    def log_password_change(self, user_id, ip_address):
        """Log password changes"""
        self.logger.warning(json.dumps({
            'event': 'password_change',
            'user_id': user_id,
            'ip_address': ip_address,
            'timestamp': datetime.utcnow().isoformat()
        }))
    
    def log_suspicious_activity(self, user_id, activity_type, details):
        """Log suspicious activities"""
        self.logger.critical(json.dumps({
            'event': 'suspicious_activity',
            'user_id': user_id,
            'activity_type': activity_type,
            'details': details,
            'timestamp': datetime.utcnow().isoformat()
        }))
    
    def log_data_export(self, user_id, export_type):
        """Log GDPR data exports"""
        self.logger.info(json.dumps({
            'event': 'data_export',
            'user_id': user_id,
            'export_type': export_type,
            'timestamp': datetime.utcnow().isoformat()
        }))

# Initialize singleton
security_logger = SecurityLogger()
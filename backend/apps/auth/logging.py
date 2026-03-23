"""
Middleware and logging utilities for activity tracking and system monitoring (RF-24).
"""
import logging
import time
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpRequest
from apps.analytics.models import SystemLog


class ActivityLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log all user activities and API requests.
    Records login/logout, exercise submissions, report generation, etc.
    """
    
    def process_request(self, request: HttpRequest):
        """Record request start time."""
        request.start_time = time.time()
        return None
    
    def process_response(self, request: HttpRequest, response):
        """Log API activity."""
        # Skip static/media files
        if request.path.startswith('/static/') or request.path.startswith('/media/'):
            return response
        
        # Extract information
        user = request.user if request.user.is_authenticated else None
        method = request.method
        path = request.path
        status_code = response.status_code
        
        # Calculate response time
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
        else:
            duration = 0
        
        # Determine action based on path and method
        action = self._determine_action(path, method, status_code)
        
        # Log level based on status code
        if status_code >= 500:
            level = 'error'
        elif status_code >= 400:
            level = 'warning'
        else:
            level = 'info'
        
        # Get client IP
        ip_address = self._get_client_ip(request)
        
        # Create log entry
        try:
            SystemLog.objects.create(
                action=action,
                level=level,
                user=user,
                description=f"{method} {path} - {status_code}",
                ip_address=ip_address,
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                metadata={
                    'method': method,
                    'status_code': status_code,
                    'duration_seconds': round(duration, 3),
                    'path': path,
                }
            )
        except Exception as e:
            # Don't let logging errors crash the application
            logging.error(f"Error logging activity: {e}")
        
        return response
    
    @staticmethod
    def _get_client_ip(request: HttpRequest) -> str:
        """Extract client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @staticmethod
    def _determine_action(path: str, method: str, status_code: int) -> str:
        """Determine action type based on request path and method."""
        path_lower = path.lower()
        
        # Authentication actions
        if 'login' in path_lower or 'token' in path_lower:
            if method == 'POST' and status_code == 200:
                return 'user_login'
            elif method == 'DELETE' or (method == 'POST' and 'logout' in path_lower):
                return 'user_logout'
        
        # Exercise actions
        if 'exercise' in path_lower or 'interaction' in path_lower:
            if method == 'POST':
                return 'exercise_completed'
        
        # Recommendation actions
        if 'recommendation' in path_lower:
            if method == 'POST':
                return 'recommendation_generated'
        
        # Report actions
        if 'report' in path_lower:
            if method == 'POST':
                return 'report_generated'
        
        # User management
        if 'user' in path_lower or 'students' in path_lower or 'professor' in path_lower:
            if method == 'POST':
                return 'user_created'
            elif method in ['PUT', 'PATCH']:
                return 'user_modified'
        
        # Configuration changes
        if 'config' in path_lower or 'settings' in path_lower:
            if method in ['POST', 'PUT', 'PATCH']:
                return 'config_changed'
        
        # Backup actions
        if 'backup' in path_lower:
            if method == 'POST':
                return 'backup_started'
        
        # Default to admin action if method is not GET/HEAD/OPTIONS
        if method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            return 'admin_action'
        
        # Default
        return 'admin_action'


# ===== LOGGING UTILITIES =====

class SystemActivityLogger:
    """Utility class for logging system activities."""
    
    @staticmethod
    def log_user_login(user, ip_address: str = None):
        """Log user login."""
        SystemLog.objects.create(
            action='user_login',
            level='info',
            user=user,
            description=f"Usuario {user.email} inició sesión",
            ip_address=ip_address,
            metadata={'user_id': user.id, 'email': user.email}
        )
    
    @staticmethod
    def log_user_logout(user, ip_address: str = None):
        """Log user logout."""
        SystemLog.objects.create(
            action='user_logout',
            level='info',
            user=user,
            description=f"Usuario {user.email} cerró sesión",
            ip_address=ip_address,
            metadata={'user_id': user.id, 'email': user.email}
        )
    
    @staticmethod
    def log_exercise_completed(user, exercise, score: float, time_spent: int):
        """Log exercise completion."""
        SystemLog.objects.create(
            action='exercise_completed',
            level='info',
            user=user,
            description=f"Ejercicio completado: {exercise.title}",
            metadata={
                'user_id': user.id,
                'exercise_id': exercise.id,
                'exercise_title': exercise.title,
                'score': score,
                'time_spent_seconds': time_spent
            }
        )
    
    @staticmethod
    def log_report_generated(user, report_type: str, group_id: int = None, student_id: int = None):
        """Log report generation."""
        SystemLog.objects.create(
            action='report_generated',
            level='info',
            user=user,
            description=f"Reporte generado: {report_type}",
            metadata={
                'user_id': user.id,
                'report_type': report_type,
                'group_id': group_id,
                'student_id': student_id
            }
        )
    
    @staticmethod
    def log_admin_action(user, action_description: str, metadata: dict = None):
        """Log administrative action."""
        SystemLog.objects.create(
            action='admin_action',
            level='info',
            user=user,
            description=action_description,
            metadata=metadata or {}
        )
    
    @staticmethod
    def log_config_change(user, setting_name: str, old_value, new_value):
        """Log configuration change."""
        SystemLog.objects.create(
            action='config_changed',
            level='info',
            user=user,
            description=f"Configuración modificada: {setting_name}",
            metadata={
                'user_id': user.id,
                'setting_name': setting_name,
                'old_value': str(old_value),
                'new_value': str(new_value)
            }
        )
    
    @staticmethod
    def log_error(error_message: str, error_type: str = 'error', user = None, metadata: dict = None):
        """Log system error."""
        SystemLog.objects.create(
            action='error',
            level='error',
            user=user,
            description=error_message,
            metadata=metadata or {'error_type': error_type}
        )


# ===== MONITORING AND ALERTS =====

class SystemMonitor:
    """Monitor system health and performance."""
    
    @staticmethod
    def check_system_health() -> dict:
        """Check overall system health."""
        from apps.analytics.models_admin import PerformanceMetricSystem
        from apps.analytics.models import SystemLog
        
        recent_metrics = PerformanceMetricSystem.objects.order_by('-timestamp').first()
        recent_errors = SystemLog.objects.filter(level='error').order_by('-timestamp')[:10]
        
        health_status = {
            'status': 'healthy',
            'timestamp': str(__import__('django.utils.timezone', fromlist=['now']).now()),
            'cpu_usage': recent_metrics.cpu_usage_percent if recent_metrics else 0,
            'memory_usage': recent_metrics.memory_usage_percent if recent_metrics else 0,
            'active_users': recent_metrics.active_users if recent_metrics else 0,
            'recent_errors': recent_errors.count(),
        }
        
        # Determine overall status
        if recent_metrics:
            if recent_metrics.cpu_usage_percent > 80 or recent_metrics.memory_usage_percent > 80:
                health_status['status'] = 'warning'
            if recent_metrics.cpu_usage_percent > 95 or recent_metrics.memory_usage_percent > 95:
                health_status['status'] = 'critical'
        
        if recent_errors.count() > 10:
            health_status['status'] = 'warning'
        
        return health_status

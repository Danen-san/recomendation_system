"""
Authentication, permissions, and role-based access control (RF-22).
"""
from rest_framework import permissions
from rest_framework_simplejwt.exception import AuthenticationFailed


class IsStudent(permissions.BasePermission):
    """Permission to check if user is a student."""
    
    message = 'Solo estudiantes pueden acceder a este recurso.'
    
    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'student' and
            hasattr(request.user, 'student_profile')
        )


class IsProfessor(permissions.BasePermission):
    """Permission to check if user is a professor."""
    
    message = 'Solo profesores pueden acceder a este recurso.'
    
    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'professor' and
            hasattr(request.user, 'professor_profile')
        )


class IsAdmin(permissions.BasePermission):
    """Permission to check if user is an admin."""
    
    message = 'Solo administradores pueden acceder a este recurso.'
    
    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class IsProfessorOrReadOnly(permissions.BasePermission):
    """
    Permission to allow professors to modify, others read-only.
    """
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'professor'
        )


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Permission to allow owners (students) or admins to access own data.
    """
    
    def has_object_permission(self, request, view, obj):
        # Allow admins full access
        if request.user.role == 'admin':
            return True
        
        # Students can only access their own data
        if hasattr(obj, 'student'):
            return obj.student.user == request.user
        elif hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False


class CanAccessGroup(permissions.BasePermission):
    """
    Permission to check if professor owns or student is in group.
    """
    
    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':
            return True
        
        if request.user.role == 'professor':
            # Professor can access their groups
            return obj.professor == request.user
        
        if request.user.role == 'student':
            # Student can access groups they're enrolled in
            student = request.user.student_profile
            return obj.enrollments.filter(student=student).exists()
        
        return False


class HasGroupRecommendationPermission(permissions.BasePermission):
    """
    Permission for group recommendation configuration (RF-21).
    """
    
    def has_object_permission(self, request, view, obj):
        # Only professor of the group can modify their config
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        
        return obj.professor == request.user


# ===== ROLE-BASED ACCESS CONTROL UTILITIES =====

class RoleBasedAccessControl:
    """
    Utility class for managing role-based access control.
    """
    
    ROLE_PERMISSIONS = {
        'student': [
            'view_own_exercises',
            'submit_solution',
            'view_own_recommendations',
            'view_own_progress',
            'download_own_reports',
        ],
        'professor': [
            'view_students',
            'view_group_progress',
            'generate_reports',
            'manage_group',
            'configure_recommendations',
            'view_analytics',
        ],
        'admin': [
            'manage_users',
            'manage_groups',
            'manage_exercises',
            'generate_reports',
            'system_settings',
            'view_logs',
            'manage_backups',
            'monitor_system',
        ]
    }
    
    @classmethod
    def has_permission(cls, user, permission: str) -> bool:
        """Check if user has specific permission."""
        if not user.is_authenticated:
            return False
        
        if not hasattr(user, 'role'):
            return False
        
        permissions = cls.ROLE_PERMISSIONS.get(user.role, [])
        return permission in permissions
    
    @classmethod
    def get_user_permissions(cls, user) -> list:
        """Get all permissions for user."""
        if not user.is_authenticated:
            return []
        
        return cls.ROLE_PERMISSIONS.get(user.role, [])


# ===== DECORATORS FOR PERMISSION CHECKING =====

def require_role(*allowed_roles):
    """Decorator to require specific roles."""
    from functools import wraps
    from rest_framework.response import Response
    from rest_framework import status
    
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self, request, *args, **kwargs):
            if not request.user or not request.user.is_authenticated:
                return Response(
                    {'error': 'Autenticación requerida'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            if request.user.role not in allowed_roles:
                return Response(
                    {'error': f'Se requieren uno de los siguientes roles: {", ".join(allowed_roles)}'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(self, request, *args, **kwargs)
        
        return wrapper
    
    return decorator


def require_permission(permission: str):
    """Decorator to require specific permission."""
    from functools import wraps
    from rest_framework.response import Response
    from rest_framework import status
    
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self, request, *args, **kwargs):
            if not RoleBasedAccessControl.has_permission(request.user, permission):
                return Response(
                    {'error': f'Permiso requerido: {permission}'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(self, request, *args, **kwargs)
        
        return wrapper
    
    return decorator

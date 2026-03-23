"""
Administrative models for system configuration, backups, and monitoring.
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator


User = get_user_model()


class AdminConfig(models.Model):
    """System configuration for administrators."""
    
    BACKUP_FREQUENCY_CHOICES = (
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
    )
    
    # Backup configuration
    automatic_backups_enabled = models.BooleanField(default=True)
    backup_frequency = models.CharField(
        max_length=20,
        choices=BACKUP_FREQUENCY_CHOICES,
        default='daily'
    )
    backup_retention_days = models.IntegerField(
        default=30,
        validators=[MinValueValidator(7)]
    )
    backup_storage_path = models.CharField(
        max_length=500,
        default='/backups/',
        help_text="Path where backups will be stored"
    )
    
    # Performance settings
    max_concurrent_users = models.IntegerField(default=1000)
    max_recommendation_response_time_ms = models.IntegerField(default=2000)
    
    # Security settings
    session_timeout_minutes = models.IntegerField(default=30)
    enforce_https = models.BooleanField(default=True)
    
    # Created and updated
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'admin_config'
        verbose_name = 'Configuración Administrativa'
        verbose_name_plural = 'Configuraciones Administrativas'
    
    def __str__(self):
        return "Configuración del Sistema"


class BackupLog(models.Model):
    """Record of database backups."""
    
    STATUS_CHOICES = (
        ('pending', 'Pendiente'),
        ('running', 'En ejecución'),
        ('success', 'Exitoso'),
        ('failed', 'Error'),
    )
    
    backup_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    file_path = models.CharField(max_length=500, blank=True)
    file_size_mb = models.FloatField(null=True, blank=True)
    
    error_message = models.TextField(blank=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    
    class Meta:
        db_table = 'backup_logs'
        verbose_name = 'Registro de Respaldo'
        verbose_name_plural = 'Registros de Respaldo'
        ordering = ['-backup_date']
    
    def __str__(self):
        return f"Backup {self.backup_date.strftime('%Y-%m-%d %H:%M')} - {self.status}"


class SystemLog(models.Model):
    """Activity logs for system operations."""
    
    LOG_ACTION_CHOICES = (
        ('user_login', 'Inicio de sesión'),
        ('user_logout', 'Cierre de sesión'),
        ('exercise_completed', 'Ejercicio completado'),
        ('recommendation_generated', 'Recomendación generada'),
        ('report_generated', 'Reporte generado'),
        ('user_created', 'Usuario creado'),
        ('user_modified', 'Usuario modificado'),
        ('config_changed', 'Configuración modificada'),
        ('backup_started', 'Respaldo iniciado'),
        ('backup_completed', 'Respaldo completado'),
        ('admin_action', 'Acción administrativa'),
        ('error', 'Error del sistema'),
    )
    
    LOG_LEVEL_CHOICES = (
        ('info', 'Información'),
        ('warning', 'Advertencia'),
        ('error', 'Error'),
        ('critical', 'Crítico'),
    )
    
    timestamp = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=50, choices=LOG_ACTION_CHOICES)
    level = models.CharField(max_length=20, choices=LOG_LEVEL_CHOICES, default='info')
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs'
    )
    
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Additional data in JSON for flexibility
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'system_logs'
        verbose_name = 'Registro del Sistema'
        verbose_name_plural = 'Registros del Sistema'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp', 'action']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['level']),
        ]
    
    def __str__(self):
        user_str = f" - {self.user}" if self.user else ""
        return f"{self.get_action_display()}{user_str} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"


class PerformanceMetricSystem(models.Model):
    """System-wide performance metrics."""
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Request metrics
    total_requests = models.IntegerField(default=0)
    requests_per_second = models.FloatField(default=0)
    average_response_time_ms = models.FloatField(default=0)
    
    # System metrics
    cpu_usage_percent = models.FloatField(default=0, validators=[MinValueValidator(0)])
    memory_usage_percent = models.FloatField(default=0, validators=[MinValueValidator(0)])
    database_connection_count = models.IntegerField(default=0)
    
    # Recommendation metrics
    avg_recommendation_time_ms = models.FloatField(default=0)
    recommendations_generated = models.IntegerField(default=0)
    
    # Users
    active_users = models.IntegerField(default=0)
    total_users = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'system_performance_metrics'
        verbose_name = 'Métrica de Rendimiento del Sistema'
        verbose_name_plural = 'Métricas de Rendimiento del Sistema'
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Métricas {self.timestamp.strftime('%Y-%m-%d %H:%M')}"

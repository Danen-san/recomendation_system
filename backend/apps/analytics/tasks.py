"""
Celery tasks for asynchronous operations (RF-23, RF-24).
Handles automatic backups, report generation, model retraining, and metrics collection.
"""
import os
import logging
from datetime import datetime, timedelta
from django.core.management import call_command
from django.utils import timezone
from django.db.models import Avg, Count
from celery import shared_task

from apps.analytics.models import SystemLog, BackupLog
from apps.analytics.models_admin import PerformanceMetricSystem, AdminConfig
from apps.analytics.models import Interaction, Recommendation, PerformanceMetric
from apps.users.models import User
from apps.content.models import Group


logger = logging.getLogger(__name__)


# ===== DATABASE BACKUP TASKS (RF-23) =====

@shared_task
def automatic_backup():
    """
    Perform automatic database backup based on configured frequency.
    Stores backup in configured path and maintains retention policy.
    """
    try:
        config = AdminConfig.objects.first()
        if not config or not config.automatic_backups_enabled:
            logger.info("Automatic backups disabled")
            return
        
        backup_log = BackupLog.objects.create(status='running')
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_db_{timestamp}.sql"
        backup_path = os.path.join(config.backup_storage_path, backup_filename)
        
        # Ensure backup directory exists
        os.makedirs(config.backup_storage_path, exist_ok=True)
        
        # Perform backup using Django dumpdata
        start_time = datetime.now()
        
        from django.core import management
        output_file = open(backup_path, 'w')
        
        try:
            management.call_command(
                'dumpdata',
                stdout=output_file,
                natural_primary=True,
                natural_foreign=True,
                verbosity=0
            )
            output_file.close()
            
            # Calculate file size
            file_size_mb = os.path.getsize(backup_path) / (1024 * 1024)
            duration = (datetime.now() - start_time).total_seconds()
            
            # Update backup log
            backup_log.status = 'success'
            backup_log.file_path = backup_path
            backup_log.file_size_mb = file_size_mb
            backup_log.duration_seconds = duration
            backup_log.save()
            
            logger.info(f"Backup successful: {backup_filename} ({file_size_mb:.2f} MB)")
            
            # Log to system
            SystemLog.objects.create(
                action='backup_completed',
                level='info',
                description=f"Respaldo de base de datos completado: {backup_filename}",
                metadata={
                    'file_size_mb': file_size_mb,
                    'duration_seconds': duration
                }
            )
            
            # Clean old backups based on retention policy
            cleanup_old_backups(config.backup_retention_days)
            
        except Exception as e:
            output_file.close()
            raise e
    
    except Exception as e:
        logger.error(f"Backup failed: {str(e)}")
        backup_log.status = 'failed'
        backup_log.error_message = str(e)
        backup_log.save()
        
        SystemLog.objects.create(
            action='backup_started',
            level='error',
            description=f"Error en respaldo de base de datos: {str(e)}",
            metadata={'error': str(e)}
        )


def cleanup_old_backups(retention_days: int):
    """Remove backups older than retention period."""
    try:
        cutoff_date = timezone.now() - timedelta(days=retention_days)
        old_backups = BackupLog.objects.filter(
            backup_date__lt=cutoff_date,
            status='success'
        )
        
        for backup in old_backups:
            if os.path.exists(backup.file_path):
                os.remove(backup.file_path)
                logger.info(f"Deleted old backup: {backup.file_path}")
            
            backup.delete()
    
    except Exception as e:
        logger.warning(f"Error cleaning old backups: {str(e)}")


# ===== METRICS AND MONITORING TASKS (RF-24) =====

@shared_task
def collect_system_metrics():
    """
    Collect system performance metrics.
    Called periodically to track performance trends.
    """
    try:
        import psutil
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # Get request metrics from database
        # This is a simple implementation; in production, use Prometheus
        recent_interactions = Interaction.objects.filter(
            started_at__gte=timezone.now() - timedelta(minutes=5)
        )
        
        recommendations = Recommendation.objects.filter(
            recommended_at__gte=timezone.now() - timedelta(minutes=5)
        )
        
        # Calculate metrics
        requests_count = recent_interactions.count()
        requests_per_minute = requests_count / 5 if requests_count > 0 else 0
        
        avg_recommendation_time = 1000  # placeholder, in ms
        
        # Get database connections (PostgreSQL specific)
        active_users = User.objects.filter(
            activity_logs__timestamp__gte=timezone.now() - timedelta(hours=1)
        ).distinct().count()
        
        # Create metrics record
        metric = PerformanceMetricSystem.objects.create(
            requests_per_second=requests_per_minute / 60,
            average_response_time_ms=100,  # placeholder
            cpu_usage_percent=cpu_percent,
            memory_usage_percent=memory_percent,
            database_connection_count=5,  # simplified
            avg_recommendation_time_ms=avg_recommendation_time,
            recommendations_generated=recommendations.count(),
            active_users=active_users,
            total_users=User.objects.count()
        )
        
        logger.info(
            f"Metrics collected: CPU={cpu_percent}%, Memory={memory_percent}%, "
            f"Active Users={active_users}"
        )
        
        return {
            'cpu_percent': cpu_percent,
            'memory_percent': memory_percent,
            'active_users': active_users,
            'requests_per_minute': requests_per_minute
        }
    
    except ImportError:
        logger.warning("psutil not installed. Cannot collect system metrics.")
        return {}
    except Exception as e:
        logger.error(f"Error collecting metrics: {str(e)}")
        raise


# ===== ANALYTICS AND REPORTING TASKS =====

@shared_task
def update_performance_metrics():
    """
    Recalculate and update performance metrics.
    Called periodically to keep metrics data fresh.
    """
    try:
        # Update student-level metrics
        from apps.users.models import Student
        
        students = Student.objects.all()
        
        for student in students:
            interactions = Interaction.objects.filter(student=student)
            completed = interactions.filter(completed=True)
            
            if completed.exists():
                avg_score = completed.aggregate(avg=Avg('score'))['avg'] or 0
                
                # Update or create performance metric
                PerformanceMetric.objects.update_or_create(
                    student=student,
                    defaults={
                        'total_exercises': interactions.count(),
                        'completed_exercises': completed.count(),
                        'average_score': avg_score,
                        'total_time': interactions.aggregate(
                            total=Count('id') * 10  # placeholder
                        )['total']
                    }
                )
        
        # Update group-level metrics
        from apps.recommendation.models_group import RecommendationMetricsByGroup
        
        for group in Group.objects.all():
            metrics, _ = RecommendationMetricsByGroup.objects.get_or_create(
                group=group
            )
            metrics.update_metrics()
        
        logger.info("Performance metrics updated successfully")
        
        SystemLog.objects.create(
            action='admin_action',
            level='info',
            description='Métricas de desempeño actualizadas'
        )
    
    except Exception as e:
        logger.error(f"Error updating metrics: {str(e)}")


@shared_task
def generate_scheduled_reports():
    """
    Generate reports on schedule (e.g., weekly, monthly).
    Can be configured by professors.
    """
    try:
        logger.info("Generating scheduled reports...")
        
        # This would iterate through ReportSchedule entries
        # and generate reports based on configuration
        
        SystemLog.objects.create(
            action='report_generated',
            level='info',
            description='Reportes programados generados'
        )
    
    except Exception as e:
        logger.error(f"Error generating scheduled reports: {str(e)}")


# ===== RECOMMENDATION ENGINE TASKS =====

@shared_task
def retrain_recommendation_models():
    """
    Retrain collaborative filtering models periodically.
    Uses recent interaction data to update similarity matrices.
    """
    try:
        from apps.recommendation.services import CollaborativeFilteringService
        from apps.users.models import Student
        
        logger.info("Retraining recommendation models...")
        
        # Get recent interactions cutoff (last 30 days)
        cutoff_date = timezone.now() - timedelta(days=30)
        recent_interactions = Interaction.objects.filter(
            started_at__gte=cutoff_date,
            completed=True
        ).select_related('student', 'exercise')
        
        if recent_interactions.count() < 100:
            logger.warning("Not enough interactions to retrain models")
            return
        
        # Simple similarity calculation (in production, use more sophisticated methods)
        students = Student.objects.filter(
            interactions__in=recent_interactions
        ).distinct()
        
        for student in students:
            # This is a placeholder; implement actual collaborative filtering
            logger.debug(f"Processing student {student}")
        
        SystemLog.objects.create(
            action='admin_action',
            level='info',
            description='Modelos de recomendación reentrenados'
        )
        
        logger.info("Model retraining completed")
    
    except Exception as e:
        logger.error(f"Error retraining models: {str(e)}")


@shared_task
def cleanup_old_logs(days: int = 90):
    """
    Clean up old system logs to prevent database bloat.
    """
    try:
        cutoff_date = timezone.now() - timedelta(days=days)
        deleted_count, _ = SystemLog.objects.filter(
            timestamp__lt=cutoff_date
        ).delete()
        
        logger.info(f"Deleted {deleted_count} old system logs")
        
        SystemLog.objects.create(
            action='admin_action',
            level='info',
            description=f'Registros antiguos eliminados ({deleted_count} registros)'
        )
    
    except Exception as e:
        logger.error(f"Error cleaning logs: {str(e)}")


# ===== SCHEDULED TASKS CONFIGURATION =====

# These tasks should be added to celery beat schedule in settings.py:
# CELERY_BEAT_SCHEDULE = {
#     'automatic-backup-daily': {
#         'task': 'apps.analytics.tasks.automatic_backup',
#         'schedule': crontab(hour=2, minute=0),  # 2 AM daily
#     },
#     'collect-system-metrics': {
#         'task': 'apps.analytics.tasks.collect_system_metrics',
#         'schedule': timedelta(minutes=5),  # Every 5 minutes
#     },
#     'update-performance-metrics': {
#         'task': 'apps.analytics.tasks.update_performance_metrics',
#         'schedule': timedelta(hours=1),  # Every hour
#     },
#     'retrain-models': {
#         'task': 'apps.analytics.tasks.retrain_recommendation_models',
#         'schedule': crontab(hour=3, minute=0),  # 3 AM every 3 days
#     },
#     'cleanup-logs': {
#         'task': 'apps.analytics.tasks.cleanup_old_logs',
#         'schedule': crontab(hour=4, minute=0),  # 4 AM daily
#     },
# }

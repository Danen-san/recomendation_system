"""
Configuration additions for Celery beat schedule, logging, and Prometheus integration.
Add these to your settings.py file.
"""

# ===== CELERY BEAT SCHEDULE =====
# Add to settings.py following the CELERY_TIMEZONE setting

# from celery.schedules import crontab
# from datetime import timedelta

CELERY_BEAT_SCHEDULE = {
    # Database backups (RF-23)
    'automatic-backup-daily': {
        'task': 'apps.analytics.tasks.automatic_backup',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
        'options': {'queue': 'default', 'priority': 9}
    },
    
    # System metrics collection (RF-24)
    'collect-system-metrics': {
        'task': 'apps.analytics.tasks.collect_system_metrics',
        'schedule': timedelta(minutes=5),  # Every 5 minutes
        'options': {'queue': 'default', 'priority': 5}
    },
    
    # Update performance metrics
    'update-performance-metrics': {
        'task': 'apps.analytics.tasks.update_performance_metrics',
        'schedule': crontab(hour='*/1'),  # Every hour
        'options': {'queue': 'default', 'priority': 5}
    },
    
    # Retrain recommendation models
    'retrain-recommendation-models': {
        'task': 'apps.analytics.tasks.retrain_recommendation_models',
        'schedule': crontab(hour=3, minute=0, day_of_week='0'),  # Sunday 3 AM
        'options': {'queue': 'default', 'priority': 7}
    },
    
    # Clean up old logs
    'cleanup-old-logs': {
        'task': 'apps.analytics.tasks.cleanup_old_logs',
        'schedule': crontab(hour=4, minute=0),  # 4 AM daily
        'options': {'queue': 'default', 'priority': 3}
    },
    
    # Generate scheduled reports
    'generate-scheduled-reports': {
        'task': 'apps.analytics.tasks.generate_scheduled_reports',
        'schedule': crontab(hour=5, minute=0),  # 5 AM daily
        'options': {'queue': 'default', 'priority': 5}
    },
}

# ===== INSTALLED APPS ADDITIONS =====
# Add to INSTALLED_APPS in settings.py:
# 'django_celery_beat',  # For scheduled tasks
# 'django_prometheus',   # For Prometheus metrics

# ===== MIDDLEWARE ADDITIONS =====
# Add to MIDDLEWARE in settings.py:
# 'apps.auth.logging.ActivityLoggingMiddleware',
# 'django_prometheus.middleware.PrometheusBeforeMiddleware',
# 'django_prometheus.middleware.PrometheusAfterMiddleware',

# ===== PROMETHEUS CONFIGURATION =====
# Add to your settings.py or separate prometheus_config.py:

PROMETHEUS_EXPORT_MIGRATIONS = False
PROMETHEUS_USE_EXEMPLARS = True

# ===== ADDITIONAL SETTINGS =====

# System administration settings
ADMIN_CONFIG = {
    'BACKUP_STORAGE_PATH': '/backups/',
    'BACKUP_RETENTION_DAYS': 30,
    'MAX_CONCURRENT_USERS': 1000,
    'SESSION_TIMEOUT_MINUTES': 30,
    'ENFORCE_HTTPS': True,
}

# Performance thresholds (for monitoring/alerts)
PERFORMANCE_THRESHOLDS = {
    'RECOMMENDATION_MAX_TIME_MS': 2000,  # RF requirement: < 2 seconds
    'API_MAX_RESPONSE_TIME_MS': 5000,
    'CPU_WARNING_THRESHOLD': 75,
    'CPU_CRITICAL_THRESHOLD': 90,
    'MEMORY_WARNING_THRESHOLD': 75,
    'MEMORY_CRITICAL_THRESHOLD': 90,
}

# Logging levels and handlers
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {message}',
            'style': '{',
        },
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s'
        }
    },
    'filters': {
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/recomendation_system/django.log',
            'maxBytes': 1024 * 1024 * 10,  # 10MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'error_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/recomendation_system/errors.log',
            'maxBytes': 1024 * 1024 * 10,
            'backupCount': 10,
            'formatter': 'verbose',
            'level': 'ERROR',
        },
        'activity_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/recomendation_system/activity.log',
            'maxBytes': 1024 * 1024 * 20,  # 20MB
            'backupCount': 15,
            'formatter': 'json',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file', 'error_file'],
            'level': 'INFO',
            'propagate': True,
        },
        'apps.analytics.tasks': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.analytics.models': {
            'handlers': ['activity_file'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.auth.logging': {
            'handlers': ['activity_file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.recommendation.services': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# ===== SECURITY & AUTH SETTINGS =====
# Already in your settings but here's the complete config:

# Password validation with stricter requirements
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 12,  # Enforce 12 character minimum
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Session security
SESSION_COOKIE_SECURE = True  # Only send over HTTPS
SESSION_COOKIE_HTTPONLY = True  # No JavaScript access
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True

# JWT expiration times
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# ===== RECOMMENDED DOCKER ENVIRONMENT VARIABLES =====
"""
Add these to your .env file (already configured in settings with env()):

# Database
DB_ENGINE=django.db.backends.postgresql
DB_NAME=recomendation_system
DB_USER=postgres
DB_PASSWORD=<secure_password>
DB_HOST=postgres
DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# RabbitMQ
RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672//

# JWT
JWT_EXPIRATION_HOURS=24
JWT_ALGORITHM=HS256

# Security
SECRET_KEY=<generate_with_python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'>
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,yourdomain.com

# Backup
BACKUP_STORAGE_PATH=/backups

# Session
SESSION_TIMEOUT_MINUTES=30

# Monitoring
ENABLE_PROMETHEUS=True
PROMETHEUS_METRICS_PORT=9090
"""

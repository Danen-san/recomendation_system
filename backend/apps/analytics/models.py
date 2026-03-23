from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.users.models import Student
from apps.content.models import Exercise, Group


class Interaction(models.Model):
    """Record of student-exercise interactions."""
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='interactions')
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='interactions')
    
    completed = models.BooleanField(default=False)
    attempts = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    time_spent = models.IntegerField(help_text="Tiempo (segundos)", validators=[MinValueValidator(0)])
    score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    code_submitted = models.TextField(blank=True)
    feedback = models.TextField(blank=True)
    
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'interactions'
        verbose_name = 'Interacción'
        verbose_name_plural = 'Interacciones'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['student', 'started_at']),
            models.Index(fields=['exercise', 'started_at']),
        ]
    
    def __str__(self):
        return f"{self.student} - {self.exercise} ({self.started_at.date()})"


class Recommendation(models.Model):
    """Record of recommendations made to students."""
    
    ALGORITHM_CHOICES = (
        ('collaborative', 'Filtrado Colaborativo'),
        ('content_based', 'Basado en Contenido'),
        ('hybrid', 'Híbrido'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='recommendations')
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='recommendations')
    
    algorithm = models.CharField(max_length=30, choices=ALGORITHM_CHOICES)
    confidence_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Puntuación de confianza (0-100)"
    )
    
    accepted = models.BooleanField(null=True, blank=True, help_text="Si el usuario aceptó la recomendación")
    ranking_position = models.IntegerField(default=0)
    
    recommended_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'recommendations'
        verbose_name = 'Recomendación'
        verbose_name_plural = 'Recomendaciones'
        ordering = ['-recommended_at']
        unique_together = ['student', 'exercise', 'recommended_at']
    
    def __str__(self):
        return f"{self.student} <- {self.exercise} ({self.get_algorithm_display()})"


class PerformanceMetric(models.Model):
    """Performance metrics aggregated by student, group, or topic."""
    
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='performance_metrics',
        null=True,
        blank=True
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='performance_metrics',
        null=True,
        blank=True
    )
    
    total_exercises = models.IntegerField(default=0)
    completed_exercises = models.IntegerField(default=0)
    average_score = models.FloatField(default=0.0)
    total_time = models.IntegerField(default=0)
    
    calculated_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'performance_metrics'
        verbose_name = 'Métrica de Desempeño'
        verbose_name_plural = 'Métricas de Desempeño'
    
    def __str__(self):
        if self.student:
            return f"Métricas de {self.student}"
        elif self.group:
            return f"Métricas de {self.group}"
        return "Métrica de Desempeño"


class Report(models.Model):
    """Generated reports for professors."""
    
    REPORT_TYPE_CHOICES = (
        ('student_progress', 'Progreso del Estudiante'),
        ('group_performance', 'Desempeño del Grupo'),
        ('topic_analysis', 'Análisis por Tema'),
        ('recommendations_report', 'Reporte de Recomendaciones'),
    )
    
    report_type = models.CharField(max_length=50, choices=REPORT_TYPE_CHOICES)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='reports')
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    
    data = models.JSONField(default=dict)
    file_path = models.FileField(upload_to='reports/', null=True, blank=True)
    
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'reports'
        verbose_name = 'Reporte'
        verbose_name_plural = 'Reportes'
        ordering = ['-generated_at']
    
    def __str__(self):
        return self.title

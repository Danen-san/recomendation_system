"""
Group-specific recommendation configuration models.
Allows professors to customize recommendation parameters for their groups (RF-21).
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.content.models import Group

User = get_user_model()


class GroupRecommendationConfig(models.Model):
    """
    Per-group customization of recommendation algorithm parameters.
    Allows professors to adjust weights and settings for their specific group (RF-21).
    """
    
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name='recommendation_config'
    )
    professor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='group_configs',
        limit_choices_to={'role': 'professor'}
    )
    
    # Algorithm weights
    collaborative_weight = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="Peso del filtrado colaborativo (0-1)"
    )
    content_based_weight = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="Peso del filtrado basado en contenido (0-1)"
    )
    
    # Recommendation parameters
    max_recommendations = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Número máximo de recomendaciones por estudiante"
    )
    
    # Cold start thresholds
    min_interactions_collaborative = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1)],
        help_text="Mínimo de interacciones para usar filtrado colaborativo"
    )
    min_interactions_content = models.IntegerField(
        default=3,
        validators=[MinValueValidator(1)],
        help_text="Mínimo de interacciones para usar filtrado basado en contenido"
    )
    
    # Filtering options
    exclude_completed = models.BooleanField(
        default=True,
        help_text="Excluir ejercicios ya completados"
    )
    exclude_low_difficulty = models.BooleanField(
        default=False,
        help_text="Excluir ejercicios muy fáciles para el estudiante"
    )
    prefer_weak_concepts = models.BooleanField(
        default=True,
        help_text="Priorizar ejercicios sobre conceptos débiles"
    )
    
    # Difficulty level constraints
    min_difficulty = models.CharField(
        max_length=20,
        choices=[('easy', 'Fácil'), ('medium', 'Medio'), ('hard', 'Difícil')],
        default='easy',
        help_text="Dificultad mínima de ejercicios recomendados"
    )
    max_difficulty = models.CharField(
        max_length=20,
        choices=[('easy', 'Fácil'), ('medium', 'Medio'), ('hard', 'Difícil')],
        default='hard',
        help_text="Dificultad máxima de ejercicios recomendados"
    )
    
    # Metrics
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_modified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='modified_group_configs'
    )
    
    class Meta:
        db_table = 'group_recommendation_configs'
        verbose_name = 'Configuración de Recomendación del Grupo'
        verbose_name_plural = 'Configuraciones de Recomendación del Grupo'
    
    def __str__(self):
        return f"Config recomendación: {self.group}"
    
    def normalize_weights(self):
        """Normalize weights to sum to 1."""
        total = self.collaborative_weight + self.content_based_weight
        if total > 0:
            self.collaborative_weight /= total
            self.content_based_weight /= total
            self.save()


class RecommendationMetricsByGroup(models.Model):
    """
    Aggregated recommendation metrics by group.
    Helps professors see effectiveness of their algorithm configuration.
    """
    
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name='recommendation_metrics'
    )
    
    total_recommendations = models.IntegerField(default=0)
    accepted_recommendations = models.IntegerField(default=0)
    rejected_recommendations = models.IntegerField(default=0)
    
    acceptance_rate = models.FloatField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    avg_time_to_completion_minutes = models.FloatField(default=0)
    avg_score_on_recommendations = models.FloatField(default=0)
    
    last_generated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'recommendation_metrics_by_group'
        verbose_name = 'Métrica de Recomendación del Grupo'
        verbose_name_plural = 'Métricas de Recomendación del Grupo'
    
    def __str__(self):
        return f"Métricas de recomendaciones: {self.group}"
    
    def update_metrics(self):
        """Recalculate metrics from interactions and recommendations."""
        from apps.analytics.models import Interaction, Recommendation
        
        # Get all students in group
        students = self.group.enrollments.values_list('student__id', flat=True)
        
        # Count recommendations
        recs = Recommendation.objects.filter(student_id__in=students)
        self.total_recommendations = recs.count()
        self.accepted_recommendations = recs.filter(accepted=True).count()
        self.rejected_recommendations = recs.filter(accepted=False).count()
        
        # Calculate acceptance rate
        if self.total_recommendations > 0:
            self.acceptance_rate = (self.accepted_recommendations / self.total_recommendations) * 100
        
        # Calculate average metrics
        interactions_after_recommendation = Interaction.objects.filter(
            student_id__in=students,
            completed=True,
            completed_at__isnull=False
        )
        
        if interactions_after_recommendation.exists():
            from django.db.models import Avg, F
            avg_score = interactions_after_recommendation.aggregate(
                avg_score=Avg('score')
            )['avg_score']
            self.avg_score_on_recommendations = avg_score or 0
        
        self.save()

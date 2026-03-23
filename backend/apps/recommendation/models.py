from django.db import models
from apps.users.models import Student
from apps.content.models import Exercise
from django.core.validators import MinValueValidator, MaxValueValidator


class RecommendationConfig(models.Model):
    """Configuration for recommendation algorithms."""
    
    name = models.CharField(max_length=100, unique=True)
    
    # Algorithm weights
    collaborative_weight = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    content_based_weight = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    
    # Cold start handling
    min_interactions_collaborative = models.IntegerField(default=5)
    min_interactions_content = models.IntegerField(default=3)
    
    # Number of recommendations
    max_recommendations = models.IntegerField(default=5, validators=[MinValueValidator(1)])
    
    # Filtering options
    exclude_completed = models.BooleanField(default=True)
    exclude_low_difficulty = models.BooleanField(default=False)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'recommendation_configs'
        verbose_name = 'Configuración de Recomendación'
        verbose_name_plural = 'Configuraciones de Recomendación'
    
    def __str__(self):
        return self.name
    
    def normalize_weights(self):
        """Normalize weights to sum to 1 if both weights are set."""
        total = self.collaborative_weight + self.content_based_weight
        if total > 0:
            self.collaborative_weight /= total
            self.content_based_weight /= total


class StudentSimilarity(models.Model):
    """Precomputed similarity scores between students for collaborative filtering."""
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='similarities_as_student')
    similar_student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='similarities_as_similar'
    )
    similarity_score = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    
    calculated_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'student_similarities'
        verbose_name = 'Similitud de Estudiante'
        verbose_name_plural = 'Similitudes de Estudiante'
        unique_together = ['student', 'similar_student']
        indexes = [
            models.Index(fields=['student', 'similarity_score']),
        ]
    
    def __str__(self):
        return f"{self.student} <-> {self.similar_student}: {self.similarity_score:.2%}"


class ExerciseVector(models.Model):
    """TF-IDF vectors for content-based filtering."""
    
    exercise = models.OneToOneField(Exercise, on_delete=models.CASCADE, related_name='vector')
    vector = models.JSONField(default=list, help_text="Vector de características (TF-IDF)")
    
    calculated_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'exercise_vectors'
        verbose_name = 'Vector de Ejercicio'
        verbose_name_plural = 'Vectores de Ejercicio'
    
    def __str__(self):
        return f"Vector para {self.exercise}"

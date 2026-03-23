from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Topic(models.Model):
    """Programming topics/chapters."""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'topics'
        verbose_name = 'Tema'
        verbose_name_plural = 'Temas'
        ordering = ['order']
    
    def __str__(self):
        return self.name


class Concept(models.Model):
    """Programming concepts."""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='concepts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'concepts'
        verbose_name = 'Concepto'
        verbose_name_plural = 'Conceptos'
    
    def __str__(self):
        return self.name


class Exercise(models.Model):
    """Programming exercises."""
    
    DIFFICULTY_CHOICES = (
        ('easy', 'Fácil'),
        ('medium', 'Medio'),
        ('hard', 'Difícil'),
    )
    
    LANGUAGE_CHOICES = (
        ('python', 'Python'),
        ('java', 'Java'),
        ('cpp', 'C++'),
        ('javascript', 'JavaScript'),
    )
    
    title = models.CharField(max_length=300)
    description = models.TextField()
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES)
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, related_name='exercises')
    concepts = models.ManyToManyField(Concept, related_name='exercises')
    
    problem_statement = models.TextField(help_text="Enunciado del problema")
    problem_example = models.TextField(blank=True, help_text="Ejemplo de entrada/salida")
    model_solution = models.TextField(help_text="Solución modelo")
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES, default='python')
    
    estimated_time = models.IntegerField(help_text="Tiempo estimado en minutos", validators=[MinValueValidator(1)])
    test_cases = models.JSONField(default=list, help_text="Test cases como JSON")
    
    is_published = models.BooleanField(default=True)
    views_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'exercises'
        verbose_name = 'Ejercicio'
        verbose_name_plural = 'Ejercicios'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['difficulty', 'topic']),
            models.Index(fields=['is_published']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_difficulty_display()})"


class Resource(models.Model):
    """Educational resources (videos, readings, links)."""
    
    TYPE_CHOICES = (
        ('video', 'Video'),
        ('reading', 'Lectura'),
        ('link', 'Enlace'),
        ('document', 'Documento'),
    )
    
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    url = models.URLField(max_length=500)
    
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='resources', null=True, blank=True)
    exercises = models.ManyToManyField(Exercise, related_name='resources', blank=True)
    concepts = models.ManyToManyField(Concept, related_name='resources', blank=True)
    
    duration_minutes = models.IntegerField(null=True, blank=True)
    is_published = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'resources'
        verbose_name = 'Recurso'
        verbose_name_plural = 'Recursos'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} ({self.get_resource_type_display()})"


class Group(models.Model):
    """Class groups."""
    
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    professor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'professor'}, related_name='groups')
    year = models.IntegerField()
    semester = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(2)])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'groups'
        verbose_name = 'Grupo'
        verbose_name_plural = 'Grupos'
        unique_together = ['name', 'year', 'semester']
    
    def __str__(self):
        return f"{self.name} ({self.year}-S{self.semester})"


class Enrollment(models.Model):
    """Student enrollment in groups."""
    
    from django.contrib.auth import get_user_model
    from apps.users.models import Student
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollments')
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='enrollments')
    enrollment_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'enrollments'
        verbose_name = 'Matrícula'
        verbose_name_plural = 'Matrículas'
        unique_together = ['student', 'group']
    
    def __str__(self):
        return f"{self.student} en {self.group}"

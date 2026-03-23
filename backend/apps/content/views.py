from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Topic, Concept, Exercise, Resource, Group, Enrollment
from .serializers import (
    TopicSerializer, ConceptSerializer, ExerciseSerializer, 
    ResourceSerializer, GroupSerializer, EnrollmentSerializer
)


class TopicViewSet(viewsets.ModelViewSet):
    """ViewSet for managing programming topics."""
    queryset = Topic.objects.filter(is_active=True)
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['is_active']
    search_fields = ['name']
    ordering_fields = ['order', 'name']
    ordering = ['order']


class ConceptViewSet(viewsets.ModelViewSet):
    """ViewSet for managing programming concepts."""
    queryset = Concept.objects.all()
    serializer_class = ConceptSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['topic']
    search_fields = ['name', 'description']


class ExerciseViewSet(viewsets.ModelViewSet):
    """ViewSet for managing exercises."""
    queryset = Exercise.objects.filter(is_published=True)
    serializer_class = ExerciseSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['difficulty', 'topic', 'language']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'difficulty', 'estimated_time']
    ordering = ['-created_at']
    
    @action(detail=True, methods=['post'])
    def increment_views(self, request, pk=None):
        """Increment view count for an exercise."""
        exercise = self.get_object()
        exercise.views_count += 1
        exercise.save(update_fields=['views_count'])
        return Response({'views_count': exercise.views_count})


class ResourceViewSet(viewsets.ModelViewSet):
    """ViewSet for managing educational resources."""
    queryset = Resource.objects.filter(is_published=True)
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['resource_type', 'topic']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class GroupViewSet(viewsets.ModelViewSet):
    """ViewSet for managing class groups."""
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['professor', 'year', 'semester']
    search_fields = ['name']
    ordering_fields = ['year', 'semester', 'name']
    ordering = ['-year', '-semester']


class EnrollmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing student enrollments."""
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['group', 'student']
    ordering_fields = ['enrollment_date']
    ordering = ['-enrollment_date']

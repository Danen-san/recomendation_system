from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Interaction, Recommendation, PerformanceMetric, Report
from .serializers import (
    InteractionSerializer, RecommendationSerializer,
    PerformanceMetricSerializer, ReportSerializer
)


class InteractionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing student-exercise interactions."""
    queryset = Interaction.objects.all()
    serializer_class = InteractionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['student', 'exercise', 'completed']
    search_fields = ['exercise__title']
    ordering_fields = ['started_at', 'time_spent', 'score']
    ordering = ['-started_at']
    
    @action(detail=False, methods=['get'])
    def student_history(self, request):
        """Get current student's interaction history."""
        student = request.user.student_profile if hasattr(request.user, 'student_profile') else None
        if not student:
            return Response({'error': 'Usuario no es estudiante'}, status=status.HTTP_400_BAD_REQUEST)
        
        interactions = Interaction.objects.filter(student=student).order_by('-started_at')
        serializer = self.get_serializer(interactions, many=True)
        return Response(serializer.data)


class RecommendationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing recommendations."""
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['student', 'algorithm', 'accepted']
    ordering_fields = ['recommended_at', 'confidence_score']
    ordering = ['-recommended_at']
    
    @action(detail=True, methods=['post'])
    def mark_as_accepted(self, request, pk=None):
        """Mark a recommendation as accepted."""
        recommendation = self.get_object()
        recommendation.accepted = True
        recommendation.save()
        return Response({'status': 'Recomendación marcada como aceptada'})


class PerformanceMetricViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing performance metrics."""
    queryset = PerformanceMetric.objects.all()
    serializer_class = PerformanceMetricSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['student', 'group']
    ordering_fields = ['updated_at', 'average_score']
    ordering = ['-updated_at']


class ReportViewSet(viewsets.ModelViewSet):
    """ViewSet for managing reports."""
    queryset = Report.objects.all()
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['report_type', 'group', 'student']
    search_fields = ['title', 'description']
    ordering_fields = ['generated_at']
    ordering = ['-generated_at']
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download report file if available."""
        report = self.get_object()
        if report.file_path:
            return Response({'file_url': report.file_path.url})
        return Response(
            {'error': 'No hay archivo disponible para este reporte'},
            status=status.HTTP_404_NOT_FOUND
        )

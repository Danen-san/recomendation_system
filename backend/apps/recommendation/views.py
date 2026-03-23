from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from .models import RecommendationConfig, StudentSimilarity, ExerciseVector
from .serializers import (
    RecommendationConfigSerializer,
    StudentSimilaritySerializer,
    ExerciseVectorSerializer
)
from .services import HybridRecommendationService
from apps.analytics.models import Recommendation
from apps.analytics.serializers import RecommendationSerializer


class RecommendationConfigViewSet(viewsets.ModelViewSet):
    """ViewSet for managing recommendation configurations."""
    queryset = RecommendationConfig.objects.filter(is_active=True)
    serializer_class = RecommendationConfigSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['is_active']
    
    @action(detail=False, methods=['get'])
    def active_config(self, request):
        """Get the active recommendation configuration."""
        config = RecommendationConfig.objects.filter(is_active=True).first()
        if config:
            serializer = self.get_serializer(config)
            return Response(serializer.data)
        return Response(
            {'error': 'No active configuration found'},
            status=status.HTTP_404_NOT_FOUND
        )


class StudentSimilarityViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing student similarities."""
    queryset = StudentSimilarity.objects.all()
    serializer_class = StudentSimilaritySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['student', 'similar_student']


class ExerciseVectorViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing exercise vectors."""
    queryset = ExerciseVector.objects.all()
    serializer_class = ExerciseVectorSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['exercise']


class RecommendationViewSet(viewsets.ViewSet):
    """Custom ViewSet for generating recommendations."""
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def get_for_student(self, request):
        """
        Get recommendations for current student.
        Query params:
        - n: number of recommendations (default: 5)
        """
        student = request.user.student_profile if hasattr(request.user, 'student_profile') else None
        if not student:
            return Response(
                {'error': 'El usuario no es estudiante'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        n = int(request.query_params.get('n', 5))
        
        # Get recommendations using hybrid service
        service = HybridRecommendationService()
        recommendations = service.get_recommendations(student, n=n)
        
        # Save recommendations to database
        service.save_recommendations(student, recommendations)
        
        # Return recommendation data with exercise details
        from apps.content.models import Exercise
        from apps.content.serializers import ExerciseSerializer
        
        result = []
        for rec in recommendations:
            exercise = Exercise.objects.get(id=rec['exercise_id'])
            result.append({
                'exercise': ExerciseSerializer(exercise).data,
                'confidence_score': rec['score'],
                'algorithm': rec['algorithm'],
                'ranking_position': result.__len__() + 1
            })
        
        return Response(result)
    
    @action(detail=False, methods=['post'])
    def mark_accepted(self, request):
        """
        Mark a recommendation as accepted.
        Body: {"recommendation_id": int}
        """
        rec_id = request.data.get('recommendation_id')
        if not rec_id:
            return Response(
                {'error': 'recommendation_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            recommendation = Recommendation.objects.get(id=rec_id)
            recommendation.accepted = True
            recommendation.save()
            
            serializer = RecommendationSerializer(recommendation)
            return Response(serializer.data)
        except Recommendation.DoesNotExist:
            return Response(
                {'error': 'Recomendación no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

"""
ViewSets for professor dashboard and analytics (RF-18, RF-19).
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.db.models import Avg, Count, Q, F
from django.utils import timezone

from apps.users.models import Student
from apps.content.models import Group
from apps.analytics.models import Interaction, PerformanceMetric, Recommendation
from apps.recommendation.models_group import GroupRecommendationConfig, RecommendationMetricsByGroup
from .serializers_dashboard import (
    StudentProgressSerializer, StudentDetailedSerializer,
    GroupPerformanceSerializer, GroupDashboardSerializer,
    AdjustableParametersSerializer, RecommendationMetricsByGroupSerializer,
    InteractionDetailedSerializer
)


class ProfessorPermissionMixin:
    """Mixin to check if user is a professor."""
    
    def check_professor_permission(self, user):
        """Check if user is a professor."""
        if not hasattr(user, 'professor_profile') or user.role != 'professor':
            raise PermissionDenied("Solo profesores pueden acceder a este recurso")
    
    def check_group_ownership(self, user, group):
        """Check if professor owns the group."""
        if group.professor != user:
            raise PermissionDenied("No tienes permiso para acceder a este grupo")


class ProfessorDashboardViewSet(viewsets.ViewSet, ProfessorPermissionMixin):
    """
    ViewSet for professor dashboard (RF-18).
    Provides overview of student progress, group performance, and analytics.
    """
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def my_groups(self, request):
        """Get all groups taught by current professor."""
        self.check_professor_permission(request.user)
        
        groups = Group.objects.filter(professor=request.user)
        data = []
        
        for group in groups:
            performance = self._get_group_performance(group)
            data.append(performance)
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def group_dashboard(self, request):
        """
        Get complete dashboard for a specific group (RF-18).
        Query params: group_id
        """
        self.check_professor_permission(request.user)
        
        group_id = request.query_params.get('group_id')
        if not group_id:
            return Response(
                {'error': 'group_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return Response(
                {'error': 'Grupo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        self.check_group_ownership(request.user, group)
        
        # Get group performance
        group_performance = self._get_group_performance(group)
        
        # Get student progress list
        students_enrollment = group.enrollments.all().select_related('student__user')
        student_progress = []
        for enrollment in students_enrollment:
            student = enrollment.student
            progress = self._get_student_progress(student)
            student_progress.append(progress)
        
        # Get weak areas across group
        weakness_areas = self._get_group_weakness_areas(group)
        
        # Get recommendation metrics
        rec_metrics = RecommendationMetricsByGroup.objects.filter(group=group).first()
        
        dashboard_data = {
            'group': group_performance,
            'student_list': student_progress,
            'weakness_areas': weakness_areas,
            'recommendations_metrics': {
                'acceptance_rate': rec_metrics.acceptance_rate if rec_metrics else 0,
                'total_recommendations': rec_metrics.total_recommendations if rec_metrics else 0,
                'avg_score_on_recommendations': rec_metrics.avg_score_on_recommendations if rec_metrics else 0,
            }
        }
        
        return Response(dashboard_data)
    
    @action(detail=False, methods=['get'])
    def student_detail(self, request):
        """
        Get detailed information about a specific student (RF-19).
        Query params: student_id, group_id
        """
        self.check_professor_permission(request.user)
        
        student_id = request.query_params.get('student_id')
        group_id = request.query_params.get('group_id')
        
        if not student_id or not group_id:
            return Response(
                {'error': 'student_id y group_id son requeridos'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            group = Group.objects.get(id=group_id)
            student = Student.objects.get(id=student_id)
        except Group.DoesNotExist:
            return Response(
                {'error': 'Grupo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Student.DoesNotExist:
            return Response(
                {'error': 'Estudiante no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        self.check_group_ownership(request.user, group)
        
        # Verify student is in group
        if not group.enrollments.filter(student=student).exists():
            raise PermissionDenied("Este estudiante no pertenece al grupo")
        
        # Get detailed student information
        detail_data = self._get_student_detail(student, group)
        
        return Response(detail_data)
    
    @action(detail=False, methods=['get'])
    def low_performers(self, request):
        """Get list of low-performing students in a group."""
        self.check_professor_permission(request.user)
        
        group_id = request.query_params.get('group_id')
        threshold = float(request.query_params.get('threshold', 60))  # Default 60%
        
        if not group_id:
            return Response(
                {'error': 'group_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return Response({'error': 'Grupo no encontrado'}, status=status.HTTP_404_NOT_FOUND)
        
        self.check_group_ownership(request.user, group)
        
        # Get low performers
        low_performers = []
        for enrollment in group.enrollments.all().select_related('student'):
            student = enrollment.student
            avg_score = Interaction.objects.filter(
                student=student,
                completed=True
            ).aggregate(avg=Avg('score'))['avg'] or 0
            
            if avg_score < threshold:
                low_performers.append({
                    'student_id': student.id,
                    'student_name': student.user.get_full_name(),
                    'student_code': student.student_code,
                    'average_score': avg_score,
                    'exercises_completed': Interaction.objects.filter(
                        student=student,
                        completed=True
                    ).count()
                })
        
        # Sort by score
        low_performers.sort(key=lambda x: x['average_score'])
        
        return Response(low_performers)
    
    # Private helper methods
    
    def _get_group_performance(self, group):
        """Calculate overall group performance metrics."""
        enrollments = group.enrollments.all().select_related('student')
        
        if not enrollments.exists():
            return {
                'group_id': group.id,
                'group_name': group.name,
                'professor_name': group.professor.get_full_name(),
                'total_students': 0,
                'average_score': 0,
                'completion_rate': 0,
                'students_by_performance': {},
                'score_distribution': {},
                'difficulty_distribution': {},
                'topic_distribution': {},
                'low_performers': [],
                'at_risk_students': []
            }
        
        # Get all interactions for group students
        students = [e.student for e in enrollments]
        interactions = Interaction.objects.filter(student__in=students)
        
        # Calculate metrics
        completed_interactions = interactions.filter(completed=True)
        avg_score = completed_interactions.aggregate(avg=Avg('score'))['avg'] or 0
        total_interactions = interactions.count()
        completed_count = completed_interactions.count()
        completion_rate = (completed_count / total_interactions * 100) if total_interactions > 0 else 0
        
        # Performance distribution
        performance_ranges = {
            'excellent': 0,  # 90-100
            'good': 0,       # 70-89
            'average': 0,    # 50-69
            'poor': 0        # < 50
        }
        
        students_by_performance = {
            'excellent': [],
            'good': [],
            'average': [],
            'poor': []
        }
        
        for student in students:
            student_avg = Interaction.objects.filter(
                student=student,
                completed=True
            ).aggregate(avg=Avg('score'))['avg'] or 0
            
            if student_avg >= 90:
                category = 'excellent'
            elif student_avg >= 70:
                category = 'good'
            elif student_avg >= 50:
                category = 'average'
            else:
                category = 'poor'
            
            performance_ranges[category] += 1
            students_by_performance[category].append({
                'student_id': student.id,
                'name': student.user.get_full_name(),
                'score': student_avg
            })
        
        # Difficulty distribution
        difficulty_dist = interactions.filter(
            completed=True
        ).values('exercise__difficulty').annotate(count=Count('id'))
        
        difficulty_distribution = {
            'easy': 0,
            'medium': 0,
            'hard': 0
        }
        for item in difficulty_dist:
            difficulty_distribution[item['exercise__difficulty']] = item['count']
        
        # Topic distribution
        topic_dist = interactions.filter(
            completed=True
        ).values('exercise__topic__name').annotate(
            count=Count('id'),
            avg_score=Avg('score')
        )
        
        topic_distribution = {}
        for item in topic_dist:
            topic_name = item['exercise__topic__name'] or 'Sin tema'
            topic_distribution[topic_name] = {
                'count': item['count'],
                'average_score': item['avg_score']
            }
        
        return {
            'group_id': group.id,
            'group_name': group.name,
            'professor_name': group.professor.get_full_name(),
            'total_students': len(students),
            'average_score': round(avg_score, 2),
            'completion_rate': round(completion_rate, 2),
            'students_by_performance': students_by_performance,
            'score_distribution': performance_ranges,
            'difficulty_distribution': difficulty_distribution,
            'topic_distribution': topic_distribution,
        }
    
    def _get_student_progress(self, student):
        """Get simple progress info for a student."""
        interactions = Interaction.objects.filter(student=student)
        completed = interactions.filter(completed=True)
        
        avg_score = completed.aggregate(avg=Avg('score'))['avg'] or 0
        total = interactions.count()
        completion_rate = (completed.count() / total * 100) if total > 0 else 0
        
        # Difficulty distribution
        difficulty_dist = {}
        for item in completed.values('exercise__difficulty').annotate(count=Count('id')):
            difficulty_dist[item['exercise__difficulty']] = item['count']
        
        # Concept and topic mastery
        concepts_mastery = {}
        topics_mastery = {}
        
        for interaction in completed:
            exercise = interaction.exercise
            score = interaction.score or 0
            
            for concept in exercise.concepts.all():
                if concept.id not in concepts_mastery:
                    concepts_mastery[concept.id] = {'name': concept.name, 'scores': []}
                concepts_mastery[concept.id]['scores'].append(score)
            
            if exercise.topic:
                if exercise.topic.id not in topics_mastery:
                    topics_mastery[exercise.topic.id] = {'name': exercise.topic.name, 'scores': []}
                topics_mastery[exercise.topic.id]['scores'].append(score)
        
        # Calculate averages
        for key in concepts_mastery:
            concepts_mastery[key] = {
                'name': concepts_mastery[key]['name'],
                'mastery': sum(concepts_mastery[key]['scores']) / len(concepts_mastery[key]['scores'])
            }
        
        for key in topics_mastery:
            topics_mastery[key] = {
                'name': topics_mastery[key]['name'],
                'mastery': sum(topics_mastery[key]['scores']) / len(topics_mastery[key]['scores'])
            }
        
        last_activity = interactions.order_by('-started_at').first()
        
        return {
            'student_id': student.id,
            'student_name': student.user.get_full_name(),
            'student_code': student.student_code,
            'total_exercises_completed': completed.count(),
            'average_score': round(avg_score, 2),
            'completion_rate': round(completion_rate, 2),
            'exercises_by_difficulty': difficulty_dist,
            'concepts_mastery': concepts_mastery,
            'topics_mastery': topics_mastery,
            'last_activity': last_activity.started_at if last_activity else None,
            'current_level': student.current_level
        }
    
    def _get_student_detail(self, student, group):
        """Get detailed information about a student."""
        interactions = Interaction.objects.filter(student=student)
        completed = interactions.filter(completed=True)
        
        avg_score = completed.aggregate(avg=Avg('score'))['avg'] or 0
        total_time = interactions.aggregate(total=Count('time_spent') * 0)['total']
        
        # Calculate metrics
        total = interactions.count()
        completed_count = completed.count()
        completion_rate = (completed_count / total * 100) if total > 0 else 0
        
        if completed_count > 0:
            avg_time = interactions.filter(
                completed=True
            ).aggregate(avg=Avg('time_spent'))['avg'] or 0
        else:
            avg_time = 0
        
        # Concept analysis
        concepts_mastery = {}
        weak_concepts = []
        strong_concepts = []
        
        for interaction in completed:
            exercise = interaction.exercise
            score = interaction.score or 0
            
            for concept in exercise.concepts.all():
                if concept.id not in concepts_mastery:
                    concepts_mastery[concept.id] = {'name': concept.name, 'scores': []}
                concepts_mastery[concept.id]['scores'].append(score)
        
        for key in concepts_mastery:
            avg = sum(concepts_mastery[key]['scores']) / len(concepts_mastery[key]['scores'])
            concepts_mastery[key] = {'name': concepts_mastery[key]['name'], 'mastery': avg}
            
            if avg < 60:
                weak_concepts.append(concepts_mastery[key]['name'])
            elif avg >= 80:
                strong_concepts.append(concepts_mastery[key]['name'])
        
        # Topics mastery
        topics_mastery = {}
        topic_distribution = {}
        
        for item in completed.values('exercise__topic__name').annotate(
            count=Count('id'),
            avg_score=Avg('score')
        ):
            topic_name = item['exercise__topic__name'] or 'Sin tema'
            topics_mastery[topic_name] = item['avg_score']
            topic_distribution[topic_name] = item['count']
        
        # Recent interactions
        recent = completed.order_by('-completed_at')[:10]
        recent_interactions = InteractionDetailedSerializer(recent, many=True).data
        
        # Recommendations
        pending_recs = Recommendation.objects.filter(
            student=student,
            accepted__isnull=True
        )[:5]
        
        accepted_recs = Recommendation.objects.filter(
            student=student,
            accepted=True
        )[:5]
        
        # Preferred difficulty
        difficulty_counts = {}
        for item in completed.values('exercise__difficulty').annotate(count=Count('id')):
            difficulty_counts[item['exercise__difficulty']] = item['count']
        
        preferred = max(difficulty_counts, key=difficulty_counts.get) if difficulty_counts else 'medium'
        
        # Learning pace
        if completed_count > 0:
            if avg_time < 5 * 60:  # 5 minutes
                pace = 'rápido'
            elif avg_time > 20 * 60:  # 20 minutes
                pace = 'lento'
            else:
                pace = 'normal'
        else:
            pace = 'desconocido'
        
        return {
            'student_id': student.id,
            'student_name': student.user.get_full_name(),
            'student_code': student.student_code,
            'email': student.user.email,
            'total_exercises': total,
            'completed_exercises': completed_count,
            'average_score': round(avg_score, 2),
            'total_time_spent': interactions.aggregate(total=Count('time_spent'))['total'],
            'completion_rate': round(completion_rate, 2),
            'concepts_mastery': concepts_mastery,
            'weak_concepts': weak_concepts,
            'strong_concepts': strong_concepts,
            'topics_mastery': topics_mastery,
            'topic_distribution': topic_distribution,
            'recent_interactions': recent_interactions,
            'preferred_difficulty': preferred,
            'learning_pace': pace,
            'average_time_per_exercise': round(avg_time / 60, 2),  # in minutes
            'pending_recommendations': pending_recs.count(),
            'accepted_recommendations': accepted_recs.count(),
        }
    
    def _get_group_weakness_areas(self, group):
        """Identify weak areas (concepts/topics) across the group."""
        students = [e.student for e in group.enrollments.all()]
        interactions = Interaction.objects.filter(student__in=students, completed=True)
        
        weakness_areas = {}
        
        # Analyze by concept
        for item in interactions.values('exercise__concepts__name').annotate(
            avg_score=Avg('score'),
            count=Count('id')
        ).filter(count__gte=5):  # At least 5 interactions
            concept_name = item['exercise__concepts__name']
            if item['avg_score'] < 70:
                weakness_areas[concept_name] = {
                    'type': 'concept',
                    'average_score': item['avg_score'],
                    'interactions_count': item['count']
                }
        
        return weakness_areas


class GroupRecommendationConfigViewSet(viewsets.ModelViewSet, ProfessorPermissionMixin):
    """
    ViewSet for group-specific recommendation configuration (RF-21).
    Allows professors to adjust algorithm parameters per group.
    """
    queryset = GroupRecommendationConfig.objects.all()
    serializer_class = AdjustableParametersSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter configs for current professor's groups only."""
        if hasattr(self.request.user, 'professor_profile'):
            return GroupRecommendationConfig.objects.filter(
                professor=self.request.user
            )
        return GroupRecommendationConfig.objects.none()
    
    def perform_create(self, serializer):
        """Create config with current professor."""
        serializer.save(professor=self.request.user)
    
    def perform_update(self, serializer):
        """Update config and track modification."""
        serializer.save(last_modified_by=self.request.user)
    
    @action(detail=False, methods=['post'])
    def apply_to_all_groups(self, request):
        """
        Apply same configuration to all professor's groups.
        Request body: config parameters
        """
        self.check_professor_permission(request.user)
        
        groups = Group.objects.filter(professor=request.user)
        
        created_count = 0
        for group in groups:
            config, created = GroupRecommendationConfig.objects.update_or_create(
                group=group,
                defaults={
                    'professor': request.user,
                    'collaborative_weight': request.data.get('collaborative_weight', 0.5),
                    'content_based_weight': request.data.get('content_based_weight', 0.5),
                    'max_recommendations': request.data.get('max_recommendations', 5),
                    'exclude_completed': request.data.get('exclude_completed', True),
                    'prefer_weak_concepts': request.data.get('prefer_weak_concepts', True),
                }
            )
            if created:
                created_count += 1
        
        return Response({
            'message': f'Configuración aplicada a {created_count} grupos',
            'total_groups': groups.count()
        })
    
    @action(detail=False, methods=['get'])
    def reset_to_default(self, request):
        """Reset a group's configuration to default values."""
        group_id = request.query_params.get('group_id')
        
        if not group_id:
            return Response(
                {'error': 'group_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return Response(
                {'error': 'Grupo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        self.check_group_ownership(request.user, group)
        
        config, _ = GroupRecommendationConfig.objects.get_or_create(group=group)
        config.collaborative_weight = 0.5
        config.content_based_weight = 0.5
        config.max_recommendations = 5
        config.exclude_completed = True
        config.prefer_weak_concepts = True
        config.save()
        
        serializer = self.get_serializer(config)
        return Response(serializer.data)

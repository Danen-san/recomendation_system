from rest_framework import serializers
from .models import Interaction, Recommendation, PerformanceMetric, Report


class InteractionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.user.get_full_name', read_only=True)
    exercise_title = serializers.CharField(source='exercise.title', read_only=True)
    
    class Meta:
        model = Interaction
        fields = [
            'id', 'student', 'student_name', 'exercise', 'exercise_title',
            'completed', 'attempts', 'time_spent', 'score', 'feedback',
            'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'started_at', 'completed_at']


class RecommendationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.user.get_full_name', read_only=True)
    exercise_title = serializers.CharField(source='exercise.title', read_only=True)
    
    class Meta:
        model = Recommendation
        fields = [
            'id', 'student', 'student_name', 'exercise', 'exercise_title',
            'algorithm', 'confidence_score', 'accepted', 'ranking_position',
            'recommended_at'
        ]
        read_only_fields = ['id', 'recommended_at']


class PerformanceMetricSerializer(serializers.ModelSerializer):
    student_info = serializers.SerializerMethodField()
    group_info = serializers.SerializerMethodField()
    
    class Meta:
        model = PerformanceMetric
        fields = [
            'id', 'student', 'student_info', 'group', 'group_info',
            'total_exercises', 'completed_exercises', 'average_score',
            'total_time', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']
    
    def get_student_info(self, obj):
        if obj.student:
            return {
                'id': obj.student.id,
                'name': obj.student.user.get_full_name()
            }
        return None
    
    def get_group_info(self, obj):
        if obj.group:
            return {
                'id': obj.group.id,
                'name': obj.group.name
            }
        return None


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'title', 'description',
            'group', 'student', 'data', 'generated_at'
        ]
        read_only_fields = ['id', 'generated_at']

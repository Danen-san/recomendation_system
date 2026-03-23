"""
Serializers for professor dashboard and student analytics (RF-18, RF-19).
"""
from rest_framework import serializers
from apps.users.models import Student, Professor
from apps.content.models import Group
from apps.analytics.models import Interaction, PerformanceMetric, Report, Recommendation
from apps.recommendation.models_group import GroupRecommendationConfig, RecommendationMetricsByGroup


class StudentProgressSerializer(serializers.Serializer):
    """Serializer for student progress overview."""
    
    student_id = serializers.IntegerField()
    student_name = serializers.CharField()
    student_code = serializers.CharField()
    
    total_exercises_completed = serializers.IntegerField()
    average_score = serializers.FloatField()
    completion_rate = serializers.FloatField()
    
    exercises_by_difficulty = serializers.DictField()
    concepts_mastery = serializers.DictField()
    topics_mastery = serializers.DictField()
    
    last_activity = serializers.DateTimeField()
    current_level = serializers.IntegerField()


class StudentDetailedSerializer(serializers.Serializer):
    """Detailed serializer for individual student view (RF-19)."""
    
    student_id = serializers.IntegerField()
    student_name = serializers.CharField()
    student_code = serializers.CharField()
    email = serializers.EmailField()
    
    # Overall statistics
    total_exercises = serializers.IntegerField()
    completed_exercises = serializers.IntegerField()
    average_score = serializers.FloatField()
    total_time_spent = serializers.IntegerField()  # in seconds
    completion_rate = serializers.FloatField()
    
    # Concept and topic analysis
    concepts_mastery = serializers.DictField()
    weak_concepts = serializers.ListField()
    strong_concepts = serializers.ListField()
    
    topics_mastery = serializers.DictField()
    topic_distribution = serializers.DictField()
    
    # Recent activity
    recent_interactions = serializers.ListField()
    
    # Learning patterns
    preferred_difficulty = serializers.CharField()
    learning_pace = serializers.CharField()  # fast, normal, slow
    average_time_per_exercise = serializers.FloatField()
    
    # Recommendations
    pending_recommendations = serializers.ListField()
    accepted_recommendations = serializers.ListField()


class InteractionDetailedSerializer(serializers.ModelSerializer):
    """Detailed serializer for interactions."""
    
    exercise_title = serializers.CharField(source='exercise.title', read_only=True)
    exercise_difficulty = serializers.CharField(source='exercise.get_difficulty_display', read_only=True)
    exercise_topic = serializers.CharField(source='exercise.topic.name', read_only=True, allow_null=True)
    
    class Meta:
        model = Interaction
        fields = [
            'id', 'exercise', 'exercise_title', 'exercise_difficulty', 'exercise_topic',
            'completed', 'attempts', 'time_spent', 'score', 'started_at', 'completed_at'
        ]


class GroupPerformanceSerializer(serializers.Serializer):
    """Serializer for group performance overview (RF-18)."""
    
    group_id = serializers.IntegerField()
    group_name = serializers.CharField()
    professor_name = serializers.CharField()
    
    total_students = serializers.IntegerField()
    average_score = serializers.FloatField()
    completion_rate = serializers.FloatField()
    
    students_by_performance = serializers.DictField()
    
    # Distribution
    score_distribution = serializers.DictField()
    difficulty_distribution = serializers.DictField()
    topic_distribution = serializers.DictField()
    
    # Low performers
    low_performers = serializers.ListField()  # students with score < 60%
    at_risk_students = serializers.ListField()  # students with completion < 50%


class GroupDashboardSerializer(serializers.Serializer):
    """Complete dashboard data for professor (RF-18)."""
    
    group = GroupPerformanceSerializer()
    student_list = StudentProgressSerializer(many=True)
    weakness_areas = serializers.DictField()  # concepts with low mastery across group
    recommendations_effectiveness = serializers.DictField()


class AdjustableParametersSerializer(serializers.ModelSerializer):
    """Serializer for group-specific recommendation parameters (RF-21)."""
    
    group_name = serializers.CharField(source='group.name', read_only=True)
    
    class Meta:
        model = GroupRecommendationConfig
        fields = [
            'id', 'group', 'group_name',
            'collaborative_weight', 'content_based_weight',
            'max_recommendations',
            'min_interactions_collaborative', 'min_interactions_content',
            'exclude_completed', 'exclude_low_difficulty', 'prefer_weak_concepts',
            'min_difficulty', 'max_difficulty',
            'is_active', 'updated_at'
        ]
        read_only_fields = ['id', 'group_name', 'updated_at']


class RecommendationMetricsByGroupSerializer(serializers.ModelSerializer):
    """Serializer for recommendation metrics by group."""
    
    group_name = serializers.CharField(source='group.name', read_only=True)
    
    class Meta:
        model = RecommendationMetricsByGroup
        fields = [
            'id', 'group', 'group_name',
            'total_recommendations', 'accepted_recommendations', 'rejected_recommendations',
            'acceptance_rate',
            'avg_time_to_completion_minutes', 'avg_score_on_recommendations',
            'last_generated_at'
        ]
        read_only_fields = [
            'id', 'group_name', 'total_recommendations', 'accepted_recommendations',
            'rejected_recommendations', 'acceptance_rate', 'last_generated_at'
        ]

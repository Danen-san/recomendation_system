from rest_framework import serializers
from .models import RecommendationConfig, StudentSimilarity, ExerciseVector


class RecommendationConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationConfig
        fields = [
            'id', 'name', 'collaborative_weight', 'content_based_weight',
            'min_interactions_collaborative', 'min_interactions_content',
            'max_recommendations', 'exclude_completed', 'exclude_low_difficulty',
            'is_active'
        ]


class StudentSimilaritySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.user.get_full_name', read_only=True)
    similar_student_name = serializers.CharField(source='similar_student.user.get_full_name', read_only=True)
    
    class Meta:
        model = StudentSimilarity
        fields = [
            'id', 'student', 'student_name', 'similar_student',
            'similar_student_name', 'similarity_score', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']


class ExerciseVectorSerializer(serializers.ModelSerializer):
    exercise_title = serializers.CharField(source='exercise.title', read_only=True)
    
    class Meta:
        model = ExerciseVector
        fields = ['id', 'exercise', 'exercise_title', 'vector', 'updated_at']
        read_only_fields = ['id', 'updated_at']

from rest_framework import serializers
from .models import Topic, Concept, Exercise, Resource, Group, Enrollment


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ['id', 'name', 'description', 'order', 'is_active']


class ConceptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Concept
        fields = ['id', 'name', 'description', 'topic']


class ExerciseSerializer(serializers.ModelSerializer):
    concept_names = serializers.SerializerMethodField()
    topic_name = serializers.CharField(source='topic.name', read_only=True)
    
    class Meta:
        model = Exercise
        fields = [
            'id', 'title', 'description', 'difficulty', 'topic', 'topic_name',
            'concepts', 'concept_names', 'problem_statement', 'language',
            'estimated_time', 'is_published', 'views_count', 'created_at'
        ]
        read_only_fields = ['id', 'views_count', 'created_at']
    
    def get_concept_names(self, obj):
        return [concept.name for concept in obj.concepts.all()]


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = [
            'id', 'title', 'description', 'resource_type', 'url',
            'topic', 'duration_minutes', 'is_published', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class GroupSerializer(serializers.ModelSerializer):
    professor_name = serializers.CharField(source='professor.get_full_name', read_only=True)
    
    class Meta:
        model = Group
        fields = ['id', 'name', 'description', 'professor', 'professor_name', 'year', 'semester']


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.user.get_full_name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'student_name', 'group', 'group_name', 'enrollment_date']
        read_only_fields = ['id', 'enrollment_date']

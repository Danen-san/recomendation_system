from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Student, Professor

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'is_active']
        read_only_fields = ['id']


class StudentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Student
        fields = ['id', 'user', 'student_code', 'learning_style', 'current_level', 'total_score']
        read_only_fields = ['id', 'total_score']


class ProfessorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Professor
        fields = ['id', 'user', 'department', 'specialization']
        read_only_fields = ['id']

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.contrib.auth import get_user_model
from .models import Student, Professor
from .serializers import UserSerializer, StudentSerializer, ProfessorSerializer

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing users with role-based access control.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['created_at', 'username']
    ordering = ['-created_at']
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """Get current user information."""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    def get_permissions(self):
        """Set permissions based on action."""
        if self.action == 'create':
            permission_classes = [IsAdminUser]
        elif self.action == 'me':
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]


class StudentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing student profiles.
    """
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['learning_style', 'current_level']
    search_fields = ['user__username', 'student_code', 'user__first_name', 'user__last_name']
    ordering_fields = ['created_at', 'total_score', 'current_level']
    ordering = ['-created_at']


class ProfessorViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing professor profiles.
    """
    queryset = Professor.objects.all()
    serializer_class = ProfessorSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['department']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'department']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

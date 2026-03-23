"""
ViewSet for report generation and download (RF-20).
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from datetime import timedelta

from apps.users.models import Student
from apps.content.models import Group
from apps.analytics.models import Report
from .serializers import ReportSerializer
from .report_generator import ReportGenerator


class ReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet for generating and downloading performance reports (RF-20).
    Supports PDF and CSV formats for student, group, and topic reports.
    """
    queryset = Report.objects.all()
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter reports based on user role."""
        user = self.request.user
        
        if user.role == 'professor' and hasattr(user, 'professor_profile'):
            # Professors can see reports for their groups
            return Report.objects.filter(group__professor=user)
        elif user.role == 'student' and hasattr(user, 'student_profile'):
            # Students can see their own reports
            return Report.objects.filter(student=user.student_profile)
        elif user.role == 'admin':
            # Admins can see all reports
            return Report.objects.all()
        
        return Report.objects.none()
    
    @action(detail=False, methods=['post'])
    def student_progress_report(self, request):
        """
        Generate a student progress report (PDF or CSV).
        
        Request parameters:
        - student_id: ID of the student
        - group_id: ID of the group (professor only)
        - format: 'pdf' or 'csv' (default: 'pdf')
        - start_date: YYYY-MM-DD (optional, default: 90 days ago)
        - end_date: YYYY-MM-DD (optional, default: today)
        """
        self.request.user
        student_id = request.data.get('student_id')
        group_id = request.data.get('group_id')
        format_type = request.data.get('format', 'pdf').lower()
        
        if not student_id:
            return Response(
                {'error': 'student_id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Estudiante no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check permissions
        if request.user.role == 'student':
            if student != request.user.student_profile:
                raise PermissionDenied("No puedes ver reportes de otros estudiantes")
        elif request.user.role == 'professor':
            if not group_id:
                return Response(
                    {'error': 'group_id es requerido para profesores'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                group = Group.objects.get(id=group_id)
            except Group.DoesNotExist:
                return Response(
                    {'error': 'Grupo no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            if group.professor != request.user:
                raise PermissionDenied("No tienes permiso para este grupo")
            
            if not group.enrollments.filter(student=student).exists():
                raise PermissionDenied("El estudiante no pertenece a tu grupo")
        
        # Parse dates
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if start_date:
            from datetime import datetime
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        else:
            start_date = timezone.now() - timedelta(days=90)
        
        if end_date:
            from datetime import datetime
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
        else:
            end_date = timezone.now()
        
        # Generate report
        try:
            generator = ReportGenerator()
            
            if format_type == 'csv':
                response = generator.generate_student_progress_csv(
                    student, start_date, end_date
                )
            else:  # pdf
                response = generator.generate_student_progress_pdf(
                    student, start_date, end_date
                )
            
            return response
        except Exception as e:
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def group_performance_report(self, request):
        """
        Generate a group performance report (PDF or CSV).
        
        Request parameters:
        - group_id: ID of the group (required)
        - format: 'pdf' or 'csv' (default: 'pdf')
        - start_date: YYYY-MM-DD (optional, default: 90 days ago)
        - end_date: YYYY-MM-DD (optional, default: today)
        """
        group_id = request.data.get('group_id')
        format_type = request.data.get('format', 'pdf').lower()
        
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
        
        # Check permissions
        if request.user.role == 'professor':
            if group.professor != request.user:
                raise PermissionDenied("No tienes permiso para este grupo")
        elif request.user.role != 'admin':
            raise PermissionDenied("Solo profesores y administradores pueden generar reportes de grupo")
        
        # Parse dates
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if start_date:
            from datetime import datetime
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        else:
            start_date = timezone.now() - timedelta(days=90)
        
        if end_date:
            from datetime import datetime
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
        else:
            end_date = timezone.now()
        
        # Generate report
        try:
            generator = ReportGenerator()
            
            if format_type == 'csv':
                response = generator.generate_group_performance_csv(
                    group, start_date, end_date
                )
            else:  # pdf
                response = generator.generate_group_performance_pdf(
                    group, start_date, end_date
                )
            
            return response
        except Exception as e:
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def topic_analysis_report(self, request):
        """
        Generate a topic analysis report (CSV format).
        Shows performance by topic and concept.
        
        Request parameters:
        - group_id: ID of the group (required)
        - start_date: YYYY-MM-DD (optional, default: 90 days ago)
        - end_date: YYYY-MM-DD (optional, default: today)
        """
        group_id = request.data.get('group_id')
        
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
        
        # Check permissions
        if request.user.role == 'professor':
            if group.professor != request.user:
                raise PermissionDenied("No tienes permiso para este grupo")
        elif request.user.role != 'admin':
            raise PermissionDenied("Solo profesores y administradores pueden generar reportes")
        
        # Parse dates
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if start_date:
            from datetime import datetime
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        else:
            start_date = timezone.now() - timedelta(days=90)
        
        if end_date:
            from datetime import datetime
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
        else:
            end_date = timezone.now()
        
        # Generate report
        try:
            generator = ReportGenerator()
            response = generator.generate_topic_analysis_csv(
                group, start_date, end_date
            )
            
            return response
        except Exception as e:
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        Download a previously generated report file.
        """
        report = self.get_object()
        
        if not report.file_path:
            return Response(
                {'error': 'Este reporte no tiene archivo asociado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            # Return file URL for download
            return Response({'file_url': report.file_path.url})
        except Exception as e:
            return Response(
                {'error': f'Error descargando archivo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def report_list(self, request):
        """List available reports for current user."""
        reports = self.get_queryset()
        serializer = self.get_serializer(reports, many=True)
        return Response(serializer.data)

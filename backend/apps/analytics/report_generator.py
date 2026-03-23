"""
Report generation service for PDF and CSV exports (RF-20).
Generates performance reports by student, group, topic, and time period.
"""
import csv
import io
from datetime import datetime, timedelta
from typing import Optional

from django.db.models import Avg, Count, Sum, Q
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from apps.users.models import Student
from apps.content.models import Group, Topic
from apps.analytics.models import Interaction, Report, Recommendation


class ReportGenerator:
    """Service to generate performance reports in PDF/CSV format."""
    
    # Report types
    STUDENT_PROGRESS_REPORT = 'student_progress'
    GROUP_PERFORMANCE_REPORT = 'group_performance'
    TOPIC_ANALYSIS_REPORT = 'topic_analysis'
    RECOMMENDATIONS_REPORT = 'recommendations_report'
    
    def __init__(self):
        if not REPORTLAB_AVAILABLE:
            raise ImportError(
                "reportlab no está instalado. "
                "Instala con: pip install reportlab"
            )
    
    # ===== CSV REPORT GENERATION =====
    
    def generate_student_progress_csv(
        self,
        student: Student,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> HttpResponse:
        """
        Generate CSV report for individual student progress.
        Includes exercises completed, scores, time spent, concepts covered.
        """
        if not start_date:
            start_date = timezone.now() - timedelta(days=90)
        if not end_date:
            end_date = timezone.now()
        
        # Get interactions in date range
        interactions = Interaction.objects.filter(
            student=student,
            started_at__date__gte=start_date.date(),
            started_at__date__lte=end_date.date()
        ).select_related('exercise__topic').prefetch_related('exercise__concepts')
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            'Estudiante:', student.user.get_full_name(),
            'Código:', student.student_code
        ])
        writer.writerow([
            'Reporte Generado:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ])
        writer.writerow([
            'Período:', f"{start_date.date()} a {end_date.date()}"
        ])
        writer.writerow([])
        
        # Summary
        completed_count = interactions.filter(completed=True).count()
        avg_score = interactions.filter(completed=True).aggregate(
            avg=Avg('score')
        )['avg'] or 0
        total_time = interactions.aggregate(
            total=Sum('time_spent')
        )['total'] or 0
        
        writer.writerow(['RESUMEN'])
        writer.writerow(['Total de ejercicios intentados:', interactions.count()])
        writer.writerow(['Ejercicios completados:', completed_count])
        writer.writerow(['Puntuación promedio:', f"{avg_score:.2f}%"])
        writer.writerow(['Tiempo total dedicado:', self._format_time(total_time)])
        writer.writerow([])
        
        # Detailed list
        writer.writerow(['DETALLE DE EJERCICIOS'])
        writer.writerow([
            'Fecha', 'Ejercicio', 'Tema', 'Dificultad',
            'Completado', 'Intentos', 'Tiempo (min)', 'Puntuación', 'Conceptos'
        ])
        
        for interaction in interactions.order_by('-started_at'):
            exercise = interaction.exercise
            concepts = ', '.join([c.name for c in exercise.concepts.all()])
            
            writer.writerow([
                interaction.started_at.strftime('%Y-%m-%d %H:%M'),
                exercise.title,
                exercise.topic.name if exercise.topic else '-',
                exercise.get_difficulty_display(),
                'Sí' if interaction.completed else 'No',
                interaction.attempts,
                round(interaction.time_spent / 60, 2),
                f"{interaction.score:.2f}%" if interaction.score else '-',
                concepts
            ])
        
        # Concept mastery
        writer.writerow([])
        writer.writerow(['DOMINIO DE CONCEPTOS'])
        writer.writerow(['Concepto', 'Ejercicios', 'Puntuación Promedio'])
        
        concepts_data = {}
        for interaction in interactions.filter(completed=True):
            for concept in interaction.exercise.concepts.all():
                if concept.id not in concepts_data:
                    concepts_data[concept.id] = {
                        'name': concept.name,
                        'scores': []
                    }
                if interaction.score is not None:
                    concepts_data[concept.id]['scores'].append(interaction.score)
        
        for concept_id, data in concepts_data.items():
            if data['scores']:
                avg = sum(data['scores']) / len(data['scores'])
                writer.writerow([
                    data['name'],
                    len(data['scores']),
                    f"{avg:.2f}%"
                ])
        
        # Create HTTP response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = (
            f"attachment; filename=reporte_estudiante_{student.student_code}_"
            f"{datetime.now().strftime('%Y%m%d')}.csv"
        )
        response.write(output.getvalue())
        return response
    
    def generate_group_performance_csv(
        self,
        group: Group,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> HttpResponse:
        """
        Generate CSV report for group performance.
        Includes per-student metrics, topic distribution, difficulty analysis.
        """
        if not start_date:
            start_date = timezone.now() - timedelta(days=90)
        if not end_date:
            end_date = timezone.now()
        
        # Get all students in group
        students = [e.student for e in group.enrollments.all()]
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(['Grupo:', group.name])
        writer.writerow(['Profesor:', group.professor.get_full_name()])
        writer.writerow(['Período Académico:', f"{group.year} - Semestre {group.semester}"])
        writer.writerow([
            'Reporte Generado:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ])
        writer.writerow([
            'Período de Análisis:', f"{start_date.date()} a {end_date.date()}"
        ])
        writer.writerow([])
        
        # Group summary
        all_interactions = Interaction.objects.filter(
            student__in=students,
            started_at__date__gte=start_date.date(),
            started_at__date__lte=end_date.date()
        )
        
        completed_interactions = all_interactions.filter(completed=True)
        group_avg = completed_interactions.aggregate(avg=Avg('score'))['avg'] or 0
        completion_rate = (
            completed_interactions.count() / all_interactions.count() * 100
            if all_interactions.count() > 0 else 0
        )
        
        writer.writerow(['RESUMEN DEL GRUPO'])
        writer.writerow(['Total de estudiantes:', len(students)])
        writer.writerow(['Total de ejercicios intentados:', all_interactions.count()])
        writer.writerow(['Total de ejercicios completados:', completed_interactions.count()])
        writer.writerow(['Puntuación promedio del grupo:', f"{group_avg:.2f}%"])
        writer.writerow(['Tasa de completación:', f"{completion_rate:.2f}%"])
        writer.writerow([])
        
        # Per-student report
        writer.writerow(['DESEMPEÑO POR ESTUDIANTE'])
        writer.writerow([
            'Código', 'Nombre', 'Intentados', 'Completados', 'Puntuación Prom.',
            'Tasa Completación', 'Tiempo Total (min)', 'Último Acceso'
        ])
        
        for student in students:
            student_interactions = all_interactions.filter(student=student)
            student_completed = student_interactions.filter(completed=True)
            
            student_avg = student_completed.aggregate(avg=Avg('score'))['avg'] or 0
            student_completion = (
                student_completed.count() / student_interactions.count() * 100
                if student_interactions.count() > 0 else 0
            )
            total_time = student_interactions.aggregate(
                total=Sum('time_spent')
            )['total'] or 0
            
            last_interaction = student_interactions.order_by('-started_at').first()
            last_access = last_interaction.started_at.strftime('%Y-%m-%d') if last_interaction else '-'
            
            writer.writerow([
                student.student_code,
                student.user.get_full_name(),
                student_interactions.count(),
                student_completed.count(),
                f"{student_avg:.2f}%",
                f"{student_completion:.2f}%",
                round(total_time / 60, 2),
                last_access
            ])
        
        # Topic analysis
        writer.writerow([])
        writer.writerow(['ANÁLISIS POR TEMA'])
        writer.writerow(['Tema', 'Ejercicios', 'Completados', 'Puntuación Promedio'])
        
        for topic in Topic.objects.filter(is_active=True):
            topic_interactions = all_interactions.filter(exercise__topic=topic)
            if topic_interactions.exists():
                topic_completed = topic_interactions.filter(completed=True)
                topic_avg = topic_completed.aggregate(avg=Avg('score'))['avg'] or 0
                
                writer.writerow([
                    topic.name,
                    topic_interactions.count(),
                    topic_completed.count(),
                    f"{topic_avg:.2f}%"
                ])
        
        # Create HTTP response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = (
            f"attachment; filename=reporte_grupo_{group.id}_"
            f"{datetime.now().strftime('%Y%m%d')}.csv"
        )
        response.write(output.getvalue())
        return response
    
    def generate_topic_analysis_csv(
        self,
        group: Group,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> HttpResponse:
        """
        Generate CSV report analyzing performance by topic.
        Shows concept mastery, exercise completion by topic, student progress.
        """
        if not start_date:
            start_date = timezone.now() - timedelta(days=90)
        if not end_date:
            end_date = timezone.now()
        
        students = [e.student for e in group.enrollments.all()]
        all_interactions = Interaction.objects.filter(
            student__in=students,
            completed=True,
            started_at__date__gte=start_date.date(),
            started_at__date__lte=end_date.date()
        )
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(['Grupo:', group.name])
        writer.writerow(['Análisis por Tema'])
        writer.writerow(['Período:', f"{start_date.date()} a {end_date.date()}"])
        writer.writerow([])
        
        # Per-topic analysis
        writer.writerow(['ANÁLISIS Detallado POR TEMA'])
        
        for topic in Topic.objects.filter(is_active=True):
            topic_interactions = all_interactions.filter(exercise__topic=topic)
            
            if not topic_interactions.exists():
                continue
            
            writer.writerow([f"Tema: {topic.name}"])
            writer.writerow(['Descripción:', topic.description if topic.description else '-'])
            
            # Topic stats
            topic_avg = topic_interactions.aggregate(avg=Avg('score'))['avg'] or 0
            writer.writerow([
                'Total de ejercicios completados:', topic_interactions.count(),
                'Puntuación promedio:', f"{topic_avg:.2f}%"
            ])
            
            # Concepts in topic
            writer.writerow(['Conceptos cubiertos:'])
            concepts = topic.concepts.all()
            for concept in concepts:
                concept_interactions = topic_interactions.filter(
                    exercise__concepts=concept
                )
                if concept_interactions.exists():
                    concept_avg = concept_interactions.aggregate(
                        avg=Avg('score')
                    )['avg'] or 0
                    writer.writerow([
                        '', concept.name,
                        concept_interactions.count(),
                        f"{concept_avg:.2f}%"
                    ])
            
            writer.writerow([])
        
        # Create HTTP response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = (
            f"attachment; filename=reporte_temas_grupo_{group.id}_"
            f"{datetime.now().strftime('%Y%m%d')}.csv"
        )
        response.write(output.getvalue())
        return response
    
    # ===== PDF REPORT GENERATION =====
    
    def generate_student_progress_pdf(
        self,
        student: Student,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> HttpResponse:
        """Generate PDF report for student progress."""
        if not start_date:
            start_date = timezone.now() - timedelta(days=90)
        if not end_date:
            end_date = timezone.now()
        
        # Prepare data
        interactions = Interaction.objects.filter(
            student=student,
            started_at__date__gte=start_date.date(),
            started_at__date__lte=end_date.date()
        ).select_related('exercise__topic')
        
        completed = interactions.filter(completed=True)
        
        data = {
            'student_name': student.user.get_full_name(),
            'student_code': student.student_code,
            'email': student.user.email,
            'report_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'period_start': start_date.strftime('%Y-%m-%d'),
            'period_end': end_date.strftime('%Y-%m-%d'),
            'total_exercises': interactions.count(),
            'completed_exercises': completed.count(),
            'avg_score': completed.aggregate(avg=Avg('score'))['avg'] or 0,
            'total_time': self._format_time(
                interactions.aggregate(total=Sum('time_spent'))['total'] or 0
            ),
            'interactions': interactions.order_by('-started_at'),
        }
        
        # Create PDF
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = (
            f"attachment; filename=reporte_estudiante_{student.student_code}_"
            f"{datetime.now().strftime('%Y%m%d')}.pdf"
        )
        
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title = Paragraph(
            f"Reporte de Progreso - {student.user.get_full_name()}",
            styles['Heading1']
        )
        elements.append(title)
        elements.append(Spacer(1, 0.3 * inch))
        
        # Summary table
        summary_data = [
            ['Estudiante', data['student_name']],
            ['Código', data['student_code']],
            ['Período', f"{data['period_start']} a {data['period_end']}"],
            ['Ejercicios Completados', f"{data['completed_exercises']}/{data['total_exercises']}"],
            ['Puntuación Promedio', f"{data['avg_score']:.2f}%"],
            ['Tiempo Total', data['total_time']],
        ]
        
        summary_table = Table(summary_data, colWidths=[2*inch, 4*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3 * inch))
        
        # Details section
        elements.append(Paragraph("Detalle de Ejercicios", styles['Heading2']))
        
        detail_data = [['Fecha', 'Ejercicio', 'Tema', 'Puntuación', 'Tiempo']]
        for interaction in data['interactions'][:20]:  # Limit to 20 items
            detail_data.append([
                interaction.started_at.strftime('%Y-%m-%d'),
                interaction.exercise.title[:30],
                interaction.exercise.topic.name if interaction.exercise.topic else '-',
                f"{interaction.score:.0f}%" if interaction.score else '-',
                f"{round(interaction.time_spent / 60, 1)} min"
            ])
        
        detail_table = Table(detail_data, colWidths=[1*inch, 2.5*inch, 1*inch, 0.8*inch, 0.7*inch])
        detail_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        
        elements.append(detail_table)
        
        # Build PDF
        doc.build(elements)
        return response
    
    def generate_group_performance_pdf(
        self,
        group: Group,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> HttpResponse:
        """Generate PDF report for group performance."""
        # Similar to student PDF but with group aggregate data
        if not start_date:
            start_date = timezone.now() - timedelta(days=90)
        if not end_date:
            end_date = timezone.now()
        
        students = [e.student for e in group.enrollments.all()]
        all_interactions = Interaction.objects.filter(
            student__in=students,
            started_at__date__gte=start_date.date(),
            started_at__date__lte=end_date.date()
        )
        
        completed = all_interactions.filter(completed=True)
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = (
            f"attachment; filename=reporte_grupo_{group.id}_"
            f"{datetime.now().strftime('%Y%m%d')}.pdf"
        )
        
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title = Paragraph(f"Reporte de Desempeño - {group.name}", styles['Heading1'])
        elements.append(title)
        elements.append(Spacer(1, 0.3 * inch))
        
        # Summary
        summary_data = [
            ['Grupo', group.name],
            ['Profesor', group.professor.get_full_name()],
            ['Total de Estudiantes', len(students)],
            ['Puntuación Promedio', f"{completed.aggregate(avg=Avg('score'))['avg'] or 0:.2f}%"],
        ]
        
        summary_table = Table(summary_data)
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(summary_table)
        
        # Build PDF
        doc.build(elements)
        return response
    
    # ===== HELPER METHODS =====
    
    @staticmethod
    def _format_time(seconds: int) -> str:
        """Format seconds to human-readable time format."""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

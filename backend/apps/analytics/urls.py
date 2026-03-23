
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    InteractionViewSet, RecommendationViewSet,
    PerformanceMetricViewSet, ReportViewSet as AnalyticsReportViewSet
)
from .views_dashboard import ProfessorDashboardViewSet, GroupRecommendationConfigViewSet
from .views_reports import ReportViewSet

router = DefaultRouter()
router.register(r'interactions', InteractionViewSet, basename='interaction')
router.register(r'recommendations', RecommendationViewSet, basename='recommendation')
router.register(r'metrics', PerformanceMetricViewSet, basename='metric')
router.register(r'reports', ReportViewSet, basename='report')
router.register(r'dashboard', ProfessorDashboardViewSet, basename='dashboard')
router.register(r'group-config', GroupRecommendationConfigViewSet, basename='group-config')

urlpatterns = [
    path('', include(router.urls)),
]

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TopicViewSet, ConceptViewSet, ExerciseViewSet, 
    ResourceViewSet, GroupViewSet, EnrollmentViewSet
)

router = DefaultRouter()
router.register(r'topics', TopicViewSet, basename='topic')
router.register(r'concepts', ConceptViewSet, basename='concept')
router.register(r'exercises', ExerciseViewSet, basename='exercise')
router.register(r'resources', ResourceViewSet, basename='resource')
router.register(r'groups', GroupViewSet, basename='group')
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')

urlpatterns = [
    path('', include(router.urls)),
]

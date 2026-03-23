from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RecommendationConfigViewSet,
    StudentSimilarityViewSet,
    ExerciseVectorViewSet,
    RecommendationViewSet
)

router = DefaultRouter()
router.register(r'configs', RecommendationConfigViewSet, basename='config')
router.register(r'similarities', StudentSimilarityViewSet, basename='similarity')
router.register(r'vectors', ExerciseVectorViewSet, basename='vector')
router.register(r'recommendations', RecommendationViewSet, basename='recommendation')

urlpatterns = [
    path('', include(router.urls)),
]

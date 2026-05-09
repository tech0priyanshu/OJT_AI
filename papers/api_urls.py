from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'papers', api_views.PaperViewSet, basename='api-paper')

urlpatterns = [
    path('', include(router.urls)),
]

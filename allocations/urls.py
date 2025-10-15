from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'hostels', views.HostelViewSet, basename='hostel')
router.register(r'courses', views.CourseViewSet, basename='course')
router.register(r'statistics', views.AllocationStatisticsViewSet, basename='statistics')

urlpatterns = [
    path('', include(router.urls)),
]

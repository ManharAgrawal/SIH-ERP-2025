from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'student-results', views.StudentResultViewSet, basename='student-result')
router.register(r'announcements', views.ResultAnnouncementViewSet, basename='result-announcement')

urlpatterns = [
    path('', include(router.urls)),
]

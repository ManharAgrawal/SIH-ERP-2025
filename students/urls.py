from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'students', views.StudentViewSet, basename='student')
router.register(r'hostel-applications', views.HostelApplicationViewSet, basename='hostel-application')
router.register(r'payment', views.PaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),
]

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'books', views.BookViewSet, basename='book')
router.register(r'cards', views.LibraryCardViewSet, basename='library-card')
router.register(r'issues', views.BookIssueViewSet, basename='book-issue')
router.register(r'fines', views.FinePaymentViewSet, basename='fine-payment')
router.register(r'reservations', views.BookReservationViewSet, basename='book-reservation')
router.register(r'statistics', views.LibraryStatisticsViewSet, basename='library-statistics')

urlpatterns = [
    path('', include(router.urls)),
]

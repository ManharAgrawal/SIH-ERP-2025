from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ChatbotViewSet, KnowledgeBaseViewSet, ChatFeedbackViewSet

router = DefaultRouter()
router.register(r'chat', ChatbotViewSet, basename='chatbot')
router.register(r'knowledge-base', KnowledgeBaseViewSet, basename='knowledge-base')
router.register(r'feedback', ChatFeedbackViewSet, basename='chat-feedback')

urlpatterns = [
    path('', include(router.urls)),
]

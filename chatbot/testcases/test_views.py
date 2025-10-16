"""
Test cases for chatbot views and API endpoints
"""
import pytest
import json
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from chatbot.models import ChatSession, ChatMessage, KnowledgeBase, ChatFeedback

User = get_user_model()


@pytest.fixture
def api_client():
    """Fixture for API client"""
    return APIClient()


@pytest.fixture
def authenticated_user(django_user_model):
    """Fixture for authenticated user"""
    user = django_user_model.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )
    return user


@pytest.fixture
def admin_user(django_user_model):
    """Fixture for admin user"""
    user = django_user_model.objects.create_user(
        username='admin',
        email='admin@example.com',
        password='adminpass123',
        is_staff=True,
        is_superuser=True
    )
    return user


@pytest.mark.django_db
class TestChatbotViewSet:
    """Test cases for ChatbotViewSet"""
    
    def test_chat_endpoint_unauthenticated(self, api_client):
        """Test that unauthenticated users cannot access chat endpoint"""
        url = '/api/chatbot/chat/chat/'
        response = api_client.post(url, {'message': 'Hello'})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_chat_endpoint_authenticated(self, api_client, authenticated_user):
        """Test chat endpoint with authenticated user"""
        api_client.force_authenticate(user=authenticated_user)
        url = '/api/chatbot/chat/chat/'
        
        response = api_client.post(url, {
            'message': 'How do I apply for hostel?'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'session_id' in response.data
        assert 'user_message' in response.data
        assert 'assistant_message' in response.data
        assert response.data['user_message'] == 'How do I apply for hostel?'
    
    def test_chat_with_existing_session(self, api_client, authenticated_user):
        """Test chat with existing session"""
        api_client.force_authenticate(user=authenticated_user)
        
        # Create a session
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session-123'
        )
        
        url = '/api/chatbot/chat/chat/'
        response = api_client.post(url, {
            'message': 'What about fees?',
            'session_id': 'test-session-123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['session_id'] == 'test-session-123'
    
    def test_chat_empty_message(self, api_client, authenticated_user):
        """Test chat with empty message"""
        api_client.force_authenticate(user=authenticated_user)
        url = '/api/chatbot/chat/chat/'
        
        response = api_client.post(url, {'message': ''})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_get_sessions(self, api_client, authenticated_user):
        """Test getting all sessions for a user"""
        api_client.force_authenticate(user=authenticated_user)
        
        # Create some sessions
        ChatSession.objects.create(
            user=authenticated_user,
            session_id='session-1'
        )
        ChatSession.objects.create(
            user=authenticated_user,
            session_id='session-2'
        )
        
        url = '/api/chatbot/chat/sessions/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2
    
    def test_get_specific_session(self, api_client, authenticated_user):
        """Test getting a specific session"""
        api_client.force_authenticate(user=authenticated_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        ChatMessage.objects.create(
            session=session,
            role='user',
            content='Hello'
        )
        
        url = f'/api/chatbot/chat/session/{session.session_id}/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['session_id'] == 'test-session'
        assert len(response.data['messages']) == 1
    
    def test_create_new_session(self, api_client, authenticated_user):
        """Test creating a new session"""
        api_client.force_authenticate(user=authenticated_user)
        
        url = '/api/chatbot/chat/new_session/'
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'session_id' in response.data
    
    def test_delete_session(self, api_client, authenticated_user):
        """Test deleting a session"""
        api_client.force_authenticate(user=authenticated_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        url = f'/api/chatbot/chat/session/{session.session_id}/'
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not ChatSession.objects.filter(session_id='test-session').exists()
    
    def test_clear_session(self, api_client, authenticated_user):
        """Test clearing messages in a session"""
        api_client.force_authenticate(user=authenticated_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        ChatMessage.objects.create(
            session=session,
            role='user',
            content='Message 1'
        )
        ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Message 2'
        )
        
        url = f'/api/chatbot/chat/session/{session.session_id}/clear/'
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert session.messages.count() == 0


@pytest.mark.django_db
class TestKnowledgeBaseViewSet:
    """Test cases for KnowledgeBaseViewSet"""
    
    def test_list_knowledge_base(self, api_client, authenticated_user):
        """Test listing knowledge base entries"""
        api_client.force_authenticate(user=authenticated_user)
        
        KnowledgeBase.objects.create(
            category='hostel',
            question='How to apply?',
            answer='Go to hostel section...',
            created_by=authenticated_user
        )
        
        url = '/api/chatbot/knowledge-base/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_create_knowledge_base_as_admin(self, api_client, admin_user):
        """Test creating knowledge base entry as admin"""
        api_client.force_authenticate(user=admin_user)
        
        url = '/api/chatbot/knowledge-base/'
        data = {
            'category': 'application',
            'question': 'How to submit application?',
            'answer': 'Fill the form and submit...',
            'keywords': ['application', 'submit', 'form'],
            'priority': 5
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['question'] == 'How to submit application?'
    
    def test_create_knowledge_base_as_regular_user(self, api_client, authenticated_user):
        """Test that regular users cannot create knowledge base entries"""
        api_client.force_authenticate(user=authenticated_user)
        
        url = '/api/chatbot/knowledge-base/'
        data = {
            'category': 'general',
            'question': 'Test question',
            'answer': 'Test answer'
        }
        
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_search_knowledge_base(self, api_client, authenticated_user):
        """Test searching knowledge base"""
        api_client.force_authenticate(user=authenticated_user)
        
        KnowledgeBase.objects.create(
            category='hostel',
            question='How to apply for hostel?',
            answer='Go to hostel section and fill the form',
            keywords=['hostel', 'apply'],
            created_by=authenticated_user
        )
        
        url = '/api/chatbot/knowledge-base/search/?q=hostel'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
    
    def test_get_categories(self, api_client, authenticated_user):
        """Test getting knowledge base categories"""
        api_client.force_authenticate(user=authenticated_user)
        
        KnowledgeBase.objects.create(
            category='hostel',
            question='Question 1',
            answer='Answer 1',
            created_by=authenticated_user
        )
        
        url = '/api/chatbot/knowledge-base/categories/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'categories' in response.data


@pytest.mark.django_db
class TestChatFeedbackViewSet:
    """Test cases for ChatFeedbackViewSet"""
    
    def test_submit_feedback(self, api_client, authenticated_user):
        """Test submitting feedback for a message"""
        api_client.force_authenticate(user=authenticated_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        message = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Here is the answer'
        )
        
        url = '/api/chatbot/feedback/'
        data = {
            'message_id': message.id,
            'rating': 5,
            'comment': 'Very helpful!'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['rating'] == 5
        assert response.data['comment'] == 'Very helpful!'
    
    def test_submit_feedback_invalid_rating(self, api_client, authenticated_user):
        """Test submitting feedback with invalid rating"""
        api_client.force_authenticate(user=authenticated_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        message = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Answer'
        )
        
        url = '/api/chatbot/feedback/'
        data = {
            'message_id': message.id,
            'rating': 6  # Invalid rating
        }
        
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_get_feedback_statistics_as_admin(self, api_client, admin_user, authenticated_user):
        """Test getting feedback statistics as admin"""
        api_client.force_authenticate(user=admin_user)
        
        session = ChatSession.objects.create(
            user=authenticated_user,
            session_id='test-session'
        )
        
        message = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Answer'
        )
        
        ChatFeedback.objects.create(
            message=message,
            user=authenticated_user,
            rating=5
        )
        
        url = '/api/chatbot/feedback/statistics/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'average_rating' in response.data
        assert 'total_feedback' in response.data
        assert 'rating_distribution' in response.data
    
    def test_get_feedback_statistics_as_regular_user(self, api_client, authenticated_user):
        """Test that regular users cannot access feedback statistics"""
        api_client.force_authenticate(user=authenticated_user)
        
        url = '/api/chatbot/feedback/statistics/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

"""
Test cases for chatbot serializers
"""
import pytest
from django.contrib.auth import get_user_model
from chatbot.models import ChatSession, ChatMessage, KnowledgeBase, ChatFeedback
from chatbot.serializers import (
    ChatMessageSerializer,
    ChatSessionSerializer,
    ChatRequestSerializer,
    KnowledgeBaseSerializer,
    ChatFeedbackSerializer,
    ChatFeedbackCreateSerializer
)

User = get_user_model()


@pytest.mark.django_db
class TestChatMessageSerializer:
    """Test cases for ChatMessageSerializer"""
    
    def test_serialize_chat_message(self, django_user_model):
        """Test serializing a chat message"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session = ChatSession.objects.create(
            user=user,
            session_id='test-session'
        )
        
        message = ChatMessage.objects.create(
            session=session,
            role='user',
            content='Hello, chatbot!'
        )
        
        serializer = ChatMessageSerializer(message)
        data = serializer.data
        
        assert data['role'] == 'user'
        assert data['content'] == 'Hello, chatbot!'
        assert 'timestamp' in data
        assert 'id' in data


@pytest.mark.django_db
class TestChatSessionSerializer:
    """Test cases for ChatSessionSerializer"""
    
    def test_serialize_chat_session(self, django_user_model):
        """Test serializing a chat session"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session = ChatSession.objects.create(
            user=user,
            session_id='test-session-123'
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
        
        serializer = ChatSessionSerializer(session)
        data = serializer.data
        
        assert data['session_id'] == 'test-session-123'
        assert data['message_count'] == 2
        assert len(data['messages']) == 2
        assert 'created_at' in data
        assert 'updated_at' in data


@pytest.mark.django_db
class TestChatRequestSerializer:
    """Test cases for ChatRequestSerializer"""
    
    def test_valid_chat_request(self):
        """Test valid chat request"""
        data = {
            'message': 'How do I apply for hostel?',
            'session_id': 'test-session-123'
        }
        
        serializer = ChatRequestSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['message'] == 'How do I apply for hostel?'
        assert serializer.validated_data['session_id'] == 'test-session-123'
    
    def test_chat_request_without_session(self):
        """Test chat request without session_id"""
        data = {
            'message': 'Hello'
        }
        
        serializer = ChatRequestSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['message'] == 'Hello'
    
    def test_empty_message(self):
        """Test that empty message is invalid"""
        data = {
            'message': ''
        }
        
        serializer = ChatRequestSerializer(data=data)
        assert not serializer.is_valid()
        assert 'message' in serializer.errors
    
    def test_whitespace_only_message(self):
        """Test that whitespace-only message is invalid"""
        data = {
            'message': '   '
        }
        
        serializer = ChatRequestSerializer(data=data)
        assert not serializer.is_valid()
    
    def test_message_trimming(self):
        """Test that message is trimmed"""
        data = {
            'message': '  Hello  '
        }
        
        serializer = ChatRequestSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['message'] == 'Hello'


@pytest.mark.django_db
class TestKnowledgeBaseSerializer:
    """Test cases for KnowledgeBaseSerializer"""
    
    def test_serialize_knowledge_base(self, django_user_model):
        """Test serializing knowledge base entry"""
        user = django_user_model.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        
        kb_entry = KnowledgeBase.objects.create(
            category='hostel',
            question='How to apply for hostel?',
            answer='Go to hostel section...',
            keywords=['hostel', 'apply'],
            priority=10,
            created_by=user
        )
        
        serializer = KnowledgeBaseSerializer(kb_entry)
        data = serializer.data
        
        assert data['category'] == 'hostel'
        assert data['question'] == 'How to apply for hostel?'
        assert data['answer'] == 'Go to hostel section...'
        assert data['keywords'] == ['hostel', 'apply']
        assert data['priority'] == 10
        assert data['created_by_username'] == 'admin'
    
    def test_deserialize_knowledge_base(self):
        """Test deserializing knowledge base entry"""
        data = {
            'category': 'application',
            'question': 'How to submit application?',
            'answer': 'Fill the form and submit',
            'keywords': ['application', 'submit'],
            'priority': 5
        }
        
        serializer = KnowledgeBaseSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['category'] == 'application'
    
    def test_invalid_keywords_type(self):
        """Test that non-list keywords are invalid"""
        data = {
            'category': 'general',
            'question': 'Test question',
            'answer': 'Test answer',
            'keywords': 'not a list'
        }
        
        serializer = KnowledgeBaseSerializer(data=data)
        assert not serializer.is_valid()
        assert 'keywords' in serializer.errors


@pytest.mark.django_db
class TestChatFeedbackSerializer:
    """Test cases for ChatFeedbackSerializer"""
    
    def test_serialize_feedback(self, django_user_model):
        """Test serializing feedback"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session = ChatSession.objects.create(
            user=user,
            session_id='test-session'
        )
        
        message = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Answer'
        )
        
        feedback = ChatFeedback.objects.create(
            message=message,
            user=user,
            rating=5,
            comment='Great!'
        )
        
        serializer = ChatFeedbackSerializer(feedback)
        data = serializer.data
        
        assert data['rating'] == 5
        assert data['comment'] == 'Great!'
        assert 'created_at' in data


@pytest.mark.django_db
class TestChatFeedbackCreateSerializer:
    """Test cases for ChatFeedbackCreateSerializer"""
    
    def test_valid_feedback_creation(self):
        """Test valid feedback creation data"""
        data = {
            'message_id': 1,
            'rating': 5,
            'comment': 'Very helpful!'
        }
        
        serializer = ChatFeedbackCreateSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['rating'] == 5
    
    def test_feedback_without_comment(self):
        """Test feedback without comment"""
        data = {
            'message_id': 1,
            'rating': 4
        }
        
        serializer = ChatFeedbackCreateSerializer(data=data)
        assert serializer.is_valid()
    
    def test_invalid_rating_too_low(self):
        """Test that rating below 1 is invalid"""
        data = {
            'message_id': 1,
            'rating': 0
        }
        
        serializer = ChatFeedbackCreateSerializer(data=data)
        assert not serializer.is_valid()
        assert 'rating' in serializer.errors
    
    def test_invalid_rating_too_high(self):
        """Test that rating above 5 is invalid"""
        data = {
            'message_id': 1,
            'rating': 6
        }
        
        serializer = ChatFeedbackCreateSerializer(data=data)
        assert not serializer.is_valid()
        assert 'rating' in serializer.errors
    
    def test_missing_message_id(self):
        """Test that message_id is required"""
        data = {
            'rating': 5
        }
        
        serializer = ChatFeedbackCreateSerializer(data=data)
        assert not serializer.is_valid()
        assert 'message_id' in serializer.errors

"""
Test cases for chatbot models
"""
import pytest
from django.contrib.auth import get_user_model
from chatbot.models import ChatSession, ChatMessage, KnowledgeBase, ChatFeedback

User = get_user_model()

@pytest.mark.django_db
class TestChatSession:
    """Test cases for ChatSession model"""
    
    def test_create_chat_session(self, django_user_model):
        """Test creating a chat session"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session = ChatSession.objects.create(
            user=user,
            session_id='test-session-123'
        )
        
        assert session.user == user
        assert session.session_id == 'test-session-123'
        assert session.is_active is True
        assert str(session) == f"Session test-session-123 - testuser"
    
    def test_chat_session_ordering(self, django_user_model):
        """Test that sessions are ordered by updated_at descending"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session1 = ChatSession.objects.create(
            user=user,
            session_id='session-1'
        )
        session2 = ChatSession.objects.create(
            user=user,
            session_id='session-2'
        )
        
        sessions = ChatSession.objects.all()
        assert sessions[0] == session2
        assert sessions[1] == session1


@pytest.mark.django_db
class TestChatMessage:
    """Test cases for ChatMessage model"""
    
    def test_create_chat_message(self, django_user_model):
        """Test creating a chat message"""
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
            content='Hello, how can I apply for hostel?'
        )
        
        assert message.session == session
        assert message.role == 'user'
        assert message.content == 'Hello, how can I apply for hostel?'
        assert 'Hello' in str(message)
    
    def test_chat_message_metadata(self, django_user_model):
        """Test chat message with metadata"""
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
            content='Here is how to apply for hostel...',
            metadata={'intent': 'hostel', 'confidence': 0.95}
        )
        
        assert message.metadata['intent'] == 'hostel'
        assert message.metadata['confidence'] == 0.95
    
    def test_chat_message_ordering(self, django_user_model):
        """Test that messages are ordered by timestamp"""
        user = django_user_model.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        session = ChatSession.objects.create(
            user=user,
            session_id='test-session'
        )
        
        msg1 = ChatMessage.objects.create(
            session=session,
            role='user',
            content='First message'
        )
        msg2 = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content='Second message'
        )
        
        messages = ChatMessage.objects.all()
        assert messages[0] == msg1
        assert messages[1] == msg2


@pytest.mark.django_db
class TestKnowledgeBase:
    """Test cases for KnowledgeBase model"""
    
    def test_create_knowledge_base_entry(self, django_user_model):
        """Test creating a knowledge base entry"""
        user = django_user_model.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123',
            is_staff=True
        )
        
        kb_entry = KnowledgeBase.objects.create(
            category='hostel',
            question='How do I apply for hostel?',
            answer='To apply for hostel, go to the hostel section...',
            keywords=['hostel', 'apply', 'accommodation'],
            priority=10,
            created_by=user
        )
        
        assert kb_entry.category == 'hostel'
        assert kb_entry.question == 'How do I apply for hostel?'
        assert 'hostel' in kb_entry.keywords
        assert kb_entry.priority == 10
        assert kb_entry.is_active is True
        assert 'hostel' in str(kb_entry)
    
    def test_knowledge_base_ordering(self, django_user_model):
        """Test that KB entries are ordered by priority and updated_at"""
        user = django_user_model.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        
        kb1 = KnowledgeBase.objects.create(
            category='general',
            question='Question 1',
            answer='Answer 1',
            priority=5,
            created_by=user
        )
        kb2 = KnowledgeBase.objects.create(
            category='general',
            question='Question 2',
            answer='Answer 2',
            priority=10,
            created_by=user
        )
        
        entries = KnowledgeBase.objects.all()
        assert entries[0] == kb2  # Higher priority first
        assert entries[1] == kb1


@pytest.mark.django_db
class TestChatFeedback:
    """Test cases for ChatFeedback model"""
    
    def test_create_feedback(self, django_user_model):
        """Test creating chat feedback"""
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
            content='Here is the answer...'
        )
        
        feedback = ChatFeedback.objects.create(
            message=message,
            user=user,
            rating=5,
            comment='Very helpful!'
        )
        
        assert feedback.message == message
        assert feedback.user == user
        assert feedback.rating == 5
        assert feedback.comment == 'Very helpful!'
        assert '5 stars' in str(feedback)
    
    def test_feedback_unique_constraint(self, django_user_model):
        """Test that a user can only give one feedback per message"""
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
        
        ChatFeedback.objects.create(
            message=message,
            user=user,
            rating=5
        )
        
        # Attempting to create another feedback should raise an error
        with pytest.raises(Exception):
            ChatFeedback.objects.create(
                message=message,
                user=user,
                rating=4
            )

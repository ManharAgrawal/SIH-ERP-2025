"""
Test cases for AI service
"""
import pytest
from chatbot.ai_service import ChatbotAIService


class TestChatbotAIService:
    """Test cases for ChatbotAIService"""
    
    def test_ai_service_initialization(self):
        """Test AI service initialization"""
        service = ChatbotAIService()
        assert service is not None
    
    def test_extract_intent_application(self):
        """Test intent extraction for application queries"""
        service = ChatbotAIService()
        
        messages = [
            "How do I submit an application?",
            "I want to apply for admission",
            "Application form help needed"
        ]
        
        for message in messages:
            intent = service.extract_intent(message)
            assert intent == 'application'
    
    def test_extract_intent_hostel(self):
        """Test intent extraction for hostel queries"""
        service = ChatbotAIService()
        
        messages = [
            "How do I get hostel accommodation?",
            "Tell me about hostel allocation",
            "I need a room in the dormitory"
        ]
        
        for message in messages:
            intent = service.extract_intent(message)
            assert intent == 'hostel'
    
    def test_extract_intent_student_management(self):
        """Test intent extraction for student management queries"""
        service = ChatbotAIService()
        
        messages = [
            "How do I register as a student?",
            "I want to update my student profile",
            "Student enrollment process"
        ]
        
        for message in messages:
            intent = service.extract_intent(message)
            assert intent == 'student_management'
    
    def test_extract_intent_fees(self):
        """Test intent extraction for fee queries"""
        service = ChatbotAIService()
        
        messages = [
            "How do I pay my fees?",
            "What is the fee structure?",
            "I need a payment receipt"
        ]
        
        for message in messages:
            intent = service.extract_intent(message)
            assert intent == 'fees'
    
    def test_extract_intent_general(self):
        """Test intent extraction for general queries"""
        service = ChatbotAIService()
        
        messages = [
            "What is this system?",
            "How do I use the ERP?",
            "Help me navigate"
        ]
        
        for message in messages:
            intent = service.extract_intent(message)
            assert intent == 'general'
    
    def test_generate_response_without_history(self):
        """Test generating response without conversation history"""
        service = ChatbotAIService()
        
        response = service.generate_response(
            user_message="How do I apply for hostel?",
            conversation_history=[],
            knowledge_base_context=None
        )
        
        assert response is not None
        assert len(response) > 0
        assert isinstance(response, str)
    
    def test_generate_response_with_history(self):
        """Test generating response with conversation history"""
        service = ChatbotAIService()
        
        history = [
            {'role': 'user', 'content': 'Hello'},
            {'role': 'assistant', 'content': 'Hi! How can I help you?'}
        ]
        
        response = service.generate_response(
            user_message="Tell me about hostel allocation",
            conversation_history=history,
            knowledge_base_context=None
        )
        
        assert response is not None
        assert len(response) > 0
    
    def test_generate_response_with_knowledge_base(self):
        """Test generating response with knowledge base context"""
        service = ChatbotAIService()
        
        kb_context = """
        Q: How do I apply for hostel?
        A: To apply for hostel, go to the Hostel section in the ERP system and fill out the application form.
        """
        
        response = service.generate_response(
            user_message="How do I apply for hostel?",
            conversation_history=[],
            knowledge_base_context=kb_context
        )
        
        assert response is not None
        assert len(response) > 0
        # Response should contain relevant information
        assert 'hostel' in response.lower() or 'application' in response.lower()
    
    def test_calculate_similarity(self):
        """Test similarity calculation between texts"""
        service = ChatbotAIService()
        
        # Identical texts
        similarity = service.calculate_similarity("hello world", "hello world")
        assert similarity == 1.0
        
        # Completely different texts
        similarity = service.calculate_similarity("hello", "goodbye")
        assert similarity == 0.0
        
        # Partially similar texts
        similarity = service.calculate_similarity("hello world", "hello there")
        assert 0.0 < similarity < 1.0
    
    def test_fallback_response_application(self):
        """Test fallback response for application queries"""
        service = ChatbotAIService()
        
        response = service._generate_fallback_response(
            "How do I submit an application?",
            None
        )
        
        assert 'application' in response.lower()
        assert len(response) > 0
    
    def test_fallback_response_hostel(self):
        """Test fallback response for hostel queries"""
        service = ChatbotAIService()
        
        response = service._generate_fallback_response(
            "Tell me about hostel allocation",
            None
        )
        
        assert 'hostel' in response.lower()
        assert len(response) > 0
    
    def test_fallback_response_fees(self):
        """Test fallback response for fee queries"""
        service = ChatbotAIService()
        
        response = service._generate_fallback_response(
            "How do I pay fees?",
            None
        )
        
        assert 'fee' in response.lower() or 'payment' in response.lower()
        assert len(response) > 0
    
    def test_fallback_response_with_knowledge_base(self):
        """Test fallback response with knowledge base context"""
        service = ChatbotAIService()
        
        kb_context = "Here is some helpful information about the ERP system."
        
        response = service._generate_fallback_response(
            "Tell me about the system",
            kb_context
        )
        
        assert kb_context in response
        assert len(response) > 0
    
    def test_system_prompt_creation(self):
        """Test system prompt creation"""
        service = ChatbotAIService()
        
        prompt = service._create_system_prompt()
        
        assert prompt is not None
        assert 'ERP' in prompt
        assert 'Application Forms' in prompt
        assert 'Hostel Allocation' in prompt
        assert 'Student Management' in prompt
        assert 'Fees' in prompt

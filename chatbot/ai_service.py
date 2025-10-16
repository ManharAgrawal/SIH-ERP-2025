"""
AI Service for Chatbot using LangChain and OpenAI/Ollama
This module provides the core AI functionality for the chatbot
"""
import os
import logging
from typing import List, Dict, Optional
from django.conf import settings

logger = logging.getLogger(__name__)


class ChatbotAIService:
    """
    AI Service for handling chatbot interactions
    Supports both OpenAI API and local LLM (Ollama)
    """
    
    def __init__(self):
        self.use_langchain = self._check_langchain_available()
        self.use_openai = os.getenv('OPENAI_API_KEY') is not None
        self.use_ollama = os.getenv('USE_OLLAMA', 'false').lower() == 'true'
        
        if self.use_langchain:
            self._initialize_langchain()
        else:
            logger.warning("LangChain not available, using fallback AI service")
    
    def _check_langchain_available(self) -> bool:
        """Check if LangChain is installed"""
        try:
            import langchain
            return True
        except ImportError:
            return False
    
    def _initialize_langchain(self):
        """Initialize LangChain components"""
        try:
            from langchain.chat_models import ChatOpenAI
            from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
            from langchain.chains import ConversationChain
            from langchain.memory import ConversationBufferMemory
            from langchain.schema import SystemMessage, HumanMessage, AIMessage
            
            # Initialize the LLM
            if self.use_openai:
                self.llm = ChatOpenAI(
                    temperature=0.7,
                    model_name="gpt-3.5-turbo",
                    openai_api_key=os.getenv('OPENAI_API_KEY')
                )
            elif self.use_ollama:
                from langchain.llms import Ollama
                self.llm = Ollama(
                    model="llama2",
                    base_url=os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
                )
            else:
                # Fallback to a simple model
                self.llm = None
                logger.warning("No LLM configured, using rule-based responses")
            
            # Create system prompt
            self.system_prompt = self._create_system_prompt()
            
            logger.info("LangChain initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing LangChain: {e}")
            self.llm = None
    
    def _create_system_prompt(self) -> str:
        """Create the system prompt for the chatbot"""
        return """You are an intelligent AI assistant for an Educational Resource Planning (ERP) system. 
Your role is to help students and staff members with queries related to:

1. **Application Forms**: How to fill, submit, and track application forms
2. **Hostel Allocation**: Process, criteria, and status of hostel room allocation
3. **Student Management**: Student registration, profile updates, academic records
4. **Staff Management**: Staff profiles, roles, and responsibilities
5. **Fees and Payments**: Fee structure, payment methods, and transaction status
6. **General Information**: System navigation, features, and troubleshooting

Guidelines:
- Be helpful, concise, and professional
- Provide step-by-step instructions when needed
- If you don't know something, admit it and suggest contacting support
- Always maintain user privacy and data security
- Use simple language and avoid technical jargon unless necessary
- Provide relevant examples when explaining processes

Current context: You are assisting a user with their query about the ERP system."""
    
    def generate_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        knowledge_base_context: Optional[str] = None
    ) -> str:
        """
        Generate a response to the user's message
        
        Args:
            user_message: The user's input message
            conversation_history: List of previous messages in the conversation
            knowledge_base_context: Relevant context from knowledge base
        
        Returns:
            The AI-generated response
        """
        try:
            if self.use_langchain and self.llm:
                return self._generate_langchain_response(
                    user_message,
                    conversation_history,
                    knowledge_base_context
                )
            else:
                return self._generate_fallback_response(
                    user_message,
                    knowledge_base_context
                )
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I apologize, but I'm having trouble processing your request. Please try again or contact support."
    
    def _generate_langchain_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        knowledge_base_context: Optional[str]
    ) -> str:
        """Generate response using LangChain"""
        try:
            from langchain.schema import SystemMessage, HumanMessage, AIMessage
            
            # Build messages
            messages = [SystemMessage(content=self.system_prompt)]
            
            # Add knowledge base context if available
            if knowledge_base_context:
                context_message = f"Relevant information from knowledge base:\n{knowledge_base_context}"
                messages.append(SystemMessage(content=context_message))
            
            # Add conversation history
            for msg in conversation_history[-5:]:  # Last 5 messages for context
                if msg['role'] == 'user':
                    messages.append(HumanMessage(content=msg['content']))
                elif msg['role'] == 'assistant':
                    messages.append(AIMessage(content=msg['content']))
            
            # Add current user message
            messages.append(HumanMessage(content=user_message))
            
            # Generate response
            response = self.llm(messages)
            
            if hasattr(response, 'content'):
                return response.content
            else:
                return str(response)
                
        except Exception as e:
            logger.error(f"Error in LangChain response generation: {e}")
            return self._generate_fallback_response(user_message, knowledge_base_context)
    
    def _generate_fallback_response(
        self,
        user_message: str,
        knowledge_base_context: Optional[str]
    ) -> str:
        """Generate a rule-based fallback response"""
        user_message_lower = user_message.lower()
        
        # If we have knowledge base context, use it
        if knowledge_base_context:
            return f"Based on our knowledge base:\n\n{knowledge_base_context}\n\nIs there anything specific you'd like to know more about?"
        
        # Rule-based responses for common queries
        if any(word in user_message_lower for word in ['application', 'form', 'apply']):
            return """To submit an application form in the ERP system:

1. Log in to your account
2. Navigate to the 'Applications' section
3. Select the type of application you want to submit
4. Fill in all required fields
5. Upload necessary documents
6. Review and submit

You can track your application status in the 'My Applications' section. If you need help with a specific form, please let me know!"""
        
        elif any(word in user_message_lower for word in ['hostel', 'accommodation', 'room']):
            return """Regarding hostel allocation:

**Allocation Process:**
1. Submit hostel application during the specified period
2. Allocation is based on merit and availability
3. You'll receive notification once allocation is done
4. Accept the allocation and pay the hostel fees

**Check Status:**
- Go to 'Hostel' section in the ERP
- View your allocation status and room details

For specific queries about your allocation, please provide more details!"""
        
        elif any(word in user_message_lower for word in ['fee', 'payment', 'pay']):
            return """For fees and payments:

**Payment Process:**
1. Navigate to 'Fees' section
2. View your fee structure and pending amounts
3. Select payment method (Online/Offline)
4. Complete the payment
5. Download receipt

**Payment Methods:**
- Online: Credit/Debit Card, UPI, Net Banking
- Offline: Bank Deposit, Demand Draft

You can view your payment history in the 'Payment History' section."""
        
        elif any(word in user_message_lower for word in ['student', 'profile', 'register']):
            return """For student management:

**Profile Management:**
- Update personal information in 'My Profile'
- Upload/update documents
- View academic records

**Registration:**
- New students: Complete registration form
- Existing students: Update semester registration

**Academic Records:**
- View grades and transcripts
- Download certificates

What specific information do you need help with?"""
        
        elif any(word in user_message_lower for word in ['staff', 'teacher', 'faculty']):
            return """For staff-related queries:

**Staff Portal Features:**
- Manage student records
- Update attendance
- Grade submissions
- View schedules

**Staff Management:**
- Update profile information
- View assigned courses
- Access reports

How can I assist you further with staff-related matters?"""
        
        elif any(word in user_message_lower for word in ['help', 'how', 'what']):
            return """I'm here to help you with:

📝 **Application Forms** - Submission and tracking
🏠 **Hostel Allocation** - Process and status
👨‍🎓 **Student Management** - Registration and profiles
👨‍🏫 **Staff Management** - Staff portal features
💰 **Fees & Payments** - Payment process and history
ℹ️ **General Help** - System navigation and features

Please tell me what you'd like to know more about!"""
        
        else:
            return """I'm here to help you with the ERP system! I can assist with:

- Application forms and submissions
- Hostel allocation and accommodation
- Student registration and management
- Staff portal features
- Fees and payment processing
- General system navigation

Could you please provide more details about what you need help with?"""
    
    def extract_intent(self, user_message: str) -> str:
        """
        Extract the intent/category from user message
        
        Returns:
            Category string (application, hostel, student_management, etc.)
        """
        user_message_lower = user_message.lower()
        
        intent_keywords = {
            'application': ['application', 'form', 'apply', 'submit'],
            'hostel': ['hostel', 'accommodation', 'room', 'dormitory'],
            'student_management': ['student', 'registration', 'enroll', 'profile'],
            'staff_management': ['staff', 'teacher', 'faculty', 'instructor'],
            'fees': ['fee', 'payment', 'pay', 'transaction', 'receipt'],
            'general': ['help', 'how', 'what', 'where', 'when']
        }
        
        for intent, keywords in intent_keywords.items():
            if any(keyword in user_message_lower for keyword in keywords):
                return intent
        
        return 'general'
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts
        Simple implementation using word overlap
        
        Returns:
            Similarity score between 0 and 1
        """
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0

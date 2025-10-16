import uuid
import logging
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import ChatSession, ChatMessage, KnowledgeBase, ChatFeedback
from .serializers import (
    ChatSessionSerializer,
    ChatSessionListSerializer,
    ChatRequestSerializer,
    ChatResponseSerializer,
    KnowledgeBaseSerializer,
    ChatFeedbackSerializer,
    ChatFeedbackCreateSerializer
)
from .ai_service import ChatbotAIService

logger = logging.getLogger(__name__)

class ChatbotViewSet(viewsets.ViewSet):
    """
    ViewSet for chatbot interactions
    """
    permission_classes = [IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ai_service = ChatbotAIService()
    
    @swagger_auto_schema(
        operation_description="Send a message to the chatbot and get a response",
        request_body=ChatRequestSerializer,
        responses={
            200: ChatResponseSerializer,
            400: "Bad Request",
            500: "Internal Server Error"
        }
    )
    @action(detail=False, methods=['post'])
    def chat(self, request):
        """
        Main endpoint for chatbot interaction
        """
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id')
        
        try:
            # Get or create chat session
            if session_id:
                try:
                    session = ChatSession.objects.get(
                        session_id=session_id,
                        user=request.user,
                        is_active=True
                    )
                except ChatSession.DoesNotExist:
                    session = self._create_new_session(request.user)
            else:
                session = self._create_new_session(request.user)
            
            # Save user message
            user_msg = ChatMessage.objects.create(
                session=session,
                role='user',
                content=user_message
            )
            
            # Get conversation history
            conversation_history = self._get_conversation_history(session)
            
            # Extract intent and search knowledge base
            intent = self.ai_service.extract_intent(user_message)
            knowledge_context = self._search_knowledge_base(user_message, intent)
            
            # Generate AI response
            assistant_response = self.ai_service.generate_response(
                user_message,
                conversation_history,
                knowledge_context
            )
            
            # Save assistant message
            assistant_msg = ChatMessage.objects.create(
                session=session,
                role='assistant',
                content=assistant_response,
                metadata={
                    'intent': intent,
                    'knowledge_base_used': knowledge_context is not None
                }
            )
            
            # Prepare response
            response_data = {
                'session_id': session.session_id,
                'user_message': user_message,
                'assistant_message': assistant_response,
                'timestamp': assistant_msg.timestamp,
                'metadata': assistant_msg.metadata
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error in chat endpoint: {e}", exc_info=True)
            return Response(
                {'error': 'An error occurred processing your request'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_description="Get all chat sessions for the current user",
        responses={200: ChatSessionListSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def sessions(self, request):
        """
        Get all chat sessions for the current user
        """
        sessions = ChatSession.objects.filter(
            user=request.user
        ).prefetch_related('messages')
        
        serializer = ChatSessionListSerializer(sessions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @swagger_auto_schema(
        operation_description="Get a specific chat session with all messages",
        responses={200: ChatSessionSerializer}
    )
    @action(detail=False, methods=['get'], url_path='session/(?P<session_id>[^/.]+)')
    def get_session(self, request, session_id=None):
        """
        Get a specific chat session with all messages
        """
        session = get_object_or_404(
            ChatSession,
            session_id=session_id,
            user=request.user
        )
        
        serializer = ChatSessionSerializer(session)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @swagger_auto_schema(
        operation_description="Create a new chat session",
        responses={201: ChatSessionSerializer}
    )
    @action(detail=False, methods=['post'])
    def new_session(self, request):
        """
        Create a new chat session
        """
        session = self._create_new_session(request.user)
        serializer = ChatSessionSerializer(session)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @swagger_auto_schema(
        operation_description="Delete a chat session",
        responses={204: "Session deleted successfully"}
    )
    @action(detail=False, methods=['delete'], url_path='session/(?P<session_id>[^/.]+)')
    def delete_session(self, request, session_id=None):
        """
        Delete a chat session
        """
        session = get_object_or_404(
            ChatSession,
            session_id=session_id,
            user=request.user
        )
        session.delete()
        return Response(
            {'message': 'Session deleted successfully'},
            status=status.HTTP_204_NO_CONTENT
        )
    
    @swagger_auto_schema(
        operation_description="Clear all messages in a session",
        responses={200: "Messages cleared successfully"}
    )
    @action(detail=False, methods=['post'], url_path='session/(?P<session_id>[^/.]+)/clear')
    def clear_session(self, request, session_id=None):
        """
        Clear all messages in a session
        """
        session = get_object_or_404(
            ChatSession,
            session_id=session_id,
            user=request.user
        )
        session.messages.all().delete()
        return Response(
            {'message': 'Session cleared successfully'},
            status=status.HTTP_200_OK
        )
    
    def _create_new_session(self, user):
        """Create a new chat session"""
        session_id = str(uuid.uuid4())
        return ChatSession.objects.create(
            user=user,
            session_id=session_id
        )
    
    def _get_conversation_history(self, session):
        """Get conversation history for a session"""
        messages = session.messages.order_by('timestamp')
        return [
            {
                'role': msg.role,
                'content': msg.content
            }
            for msg in messages
        ]
    
    def _search_knowledge_base(self, query: str, intent: str):
        """Search knowledge base for relevant information"""
        try:
            # Search by category and keywords
            kb_entries = KnowledgeBase.objects.filter(
                Q(category=intent) | Q(keywords__icontains=query.lower()),
                is_active=True
            ).order_by('-priority')[:3]
            
            if not kb_entries:
                # Fallback: search in questions and answers
                query_words = query.lower().split()
                kb_entries = KnowledgeBase.objects.filter(
                    is_active=True
                ).order_by('-priority')
                
                # Simple relevance scoring
                relevant_entries = []
                for entry in kb_entries:
                    score = sum(
                        1 for word in query_words
                        if word in entry.question.lower() or word in entry.answer.lower()
                    )
                    if score > 0:
                        relevant_entries.append((score, entry))
                
                relevant_entries.sort(reverse=True, key=lambda x: x[0])
                kb_entries = [entry for _, entry in relevant_entries[:3]]
            
            if kb_entries:
                context = "\n\n".join([
                    f"Q: {entry.question}\nA: {entry.answer}"
                    for entry in kb_entries
                ])
                return context
            
            return None
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return None


class KnowledgeBaseViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing knowledge base entries
    """
    queryset = KnowledgeBase.objects.all()
    serializer_class = KnowledgeBaseSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """
        Admin users can create, update, delete
        Regular users can only read
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def perform_create(self, serializer):
        """Set the created_by field to the current user"""
        serializer.save(created_by=self.request.user)
    
    @swagger_auto_schema(
        operation_description="Search knowledge base entries",
        manual_parameters=[
            openapi.Parameter(
                'q',
                openapi.IN_QUERY,
                description="Search query",
                type=openapi.TYPE_STRING
            ),
            openapi.Parameter(
                'category',
                openapi.IN_QUERY,
                description="Filter by category",
                type=openapi.TYPE_STRING
            )
        ],
        responses={200: KnowledgeBaseSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def search(self, request):
        """
        Search knowledge base entries
        """
        query = request.query_params.get('q', '')
        category = request.query_params.get('category', '')
        
        queryset = self.queryset.filter(is_active=True)
        
        if category:
            queryset = queryset.filter(category=category)
        
        if query:
            queryset = queryset.filter(
                Q(question__icontains=query) |
                Q(answer__icontains=query) |
                Q(keywords__icontains=query)
            )
        
        queryset = queryset.order_by('-priority', '-updated_at')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @swagger_auto_schema(
        operation_description="Get knowledge base categories",
        responses={200: openapi.Response(
            description="List of categories",
            schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'categories': openapi.Schema(
                        type=openapi.TYPE_ARRAY,
                        items=openapi.Schema(type=openapi.TYPE_OBJECT)
                    )
                }
            )
        )}
    )
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """
        Get all available categories with counts
        """
        categories = KnowledgeBase.objects.filter(
            is_active=True
        ).values('category').annotate(
            count=Count('id')
        ).order_by('category')
        
        return Response({'categories': list(categories)}, status=status.HTTP_200_OK)


class ChatFeedbackViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing chat feedback
    """
    queryset = ChatFeedback.objects.all()
    serializer_class = ChatFeedbackSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter feedback by user"""
        if self.request.user.is_staff:
            return self.queryset.all()
        return self.queryset.filter(user=self.request.user)
    
    @swagger_auto_schema(
        operation_description="Submit feedback for a chat message",
        request_body=ChatFeedbackCreateSerializer,
        responses={201: ChatFeedbackSerializer}
    )
    def create(self, request):
        """
        Submit feedback for a chat message
        """
        serializer = ChatFeedbackCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        
        message_id = serializer.validated_data['message_id']
        rating = serializer.validated_data['rating']
        comment = serializer.validated_data.get('comment', '')
        
        # Verify message exists and belongs to user's session
        try:
            message = ChatMessage.objects.get(
                id=message_id,
                session__user=request.user,
                role='assistant'
            )
        except ChatMessage.DoesNotExist:
            return Response(
                {'error': 'Message not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create or update feedback
        feedback, created = ChatFeedback.objects.update_or_create(
            message=message,
            user=request.user,
            defaults={
                'rating': rating,
                'comment': comment
            }
        )
        
        response_serializer = ChatFeedbackSerializer(feedback)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
    @swagger_auto_schema(
        operation_description="Get feedback statistics",
        responses={200: openapi.Response(
            description="Feedback statistics",
            schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'average_rating': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'total_feedback': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'rating_distribution': openapi.Schema(type=openapi.TYPE_OBJECT)
                }
            )
        )}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def statistics(self, request):
        """
        Get feedback statistics (admin only)
        """
        from django.db.models import Avg, Count
        
        stats = ChatFeedback.objects.aggregate(
            average_rating=Avg('rating'),
            total_feedback=Count('id')
        )
        
        rating_distribution = ChatFeedback.objects.values('rating').annotate(
            count=Count('id')
        ).order_by('rating')
        
        return Response({
            'average_rating': round(stats['average_rating'] or 0, 2),
            'total_feedback': stats['total_feedback'],
            'rating_distribution': {
                item['rating']: item['count']
                for item in rating_distribution
            }
        }, status=status.HTTP_200_OK)

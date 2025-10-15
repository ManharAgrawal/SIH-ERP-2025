from rest_framework import viewsets, status, permissions, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q, Sum, Count
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import logging

from .models import Book, LibraryCard, BookIssue, FinePayment, BookReservation
from students.models import Student
from .serializers import (
    BookSerializer, BookListSerializer, LibraryCardSerializer,
    BookIssueSerializer, BookIssueCreateSerializer, FinePaymentSerializer,
    BookReservationSerializer, StudentBooksSerializer, LibraryStatisticsSerializer
)
from .utils import (
    send_book_reminder_email, send_book_issued_email, send_book_returned_email,
    send_fine_notification_email, generate_library_card_number
)

logger = logging.getLogger('library')

class IsStaffOrAdmin(permissions.BasePermission):
    """Custom permission to only allow staff or admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role in ['staff', 'admin']


class IsStudent(permissions.BasePermission):
    """Custom permission to only allow students to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role == 'student'


class BookViewSet(viewsets.ModelViewSet):
    """ViewSet for Book CRUD operations"""
    queryset = Book.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return BookListSerializer
        return BookSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'search', 'available']:
            # Anyone authenticated can view books
            return [IsAuthenticated()]
        else:
            # Only staff/admin can create, update, delete books
            return [IsStaffOrAdmin()]
    
    def perform_create(self, serializer):
        """Set added_by to current user"""
        serializer.save(added_by=self.request.user)
        logger.info(f"Book added: {serializer.instance.title} by {self.request.user.erp_id}")
    
    def perform_update(self, serializer):
        """Log book updates"""
        serializer.save()
        logger.info(f"Book updated: {serializer.instance.title} by {self.request.user.erp_id}")
    
    def perform_destroy(self, instance):
        """Soft delete - mark as inactive"""
        instance.is_active = False
        instance.save()
        logger.info(f"Book removed: {instance.title} by {self.request.user.erp_id}")
    
    @swagger_auto_schema(
        operation_description="Search books by title, author, ISBN, or category",
        manual_parameters=[
            openapi.Parameter('query', openapi.IN_QUERY, description="Search query", type=openapi.TYPE_STRING),
            openapi.Parameter('category', openapi.IN_QUERY, description="Filter by category", type=openapi.TYPE_STRING),
            openapi.Parameter('available_only', openapi.IN_QUERY, description="Show only available books", type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: BookListSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Search books by various criteria"""
        query = request.query_params.get('query', '')
        category = request.query_params.get('category', '')
        available_only = request.query_params.get('available_only', 'false').lower() == 'true'
        
        books = Book.objects.filter(is_active=True)
        
        if query:
            books = books.filter(
                Q(title__icontains=query) |
                Q(author__icontains=query) |
                Q(isbn__icontains=query) |
                Q(subject__icontains=query)
            )
        
        if category:
            books = books.filter(category__icontains=category)
        
        if available_only:
            books = books.filter(available_copies__gt=0, status='available')
        
        serializer = BookListSerializer(books, many=True)
        return Response({
            'count': books.count(),
            'results': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get list of available books",
        responses={200: BookListSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def available(self, request):
        """Get all available books"""
        books = Book.objects.filter(
            is_active=True,
            available_copies__gt=0,
            status='available'
        )
        serializer = BookListSerializer(books, many=True)
        return Response({
            'count': books.count(),
            'results': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get book categories",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'categories': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING))
            }
        )}
    )
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """Get list of all book categories"""
        categories = Book.objects.filter(is_active=True).values_list('category', flat=True).distinct()
        return Response({
            'categories': list(categories)
        })


class LibraryCardViewSet(viewsets.ModelViewSet):
    """ViewSet for Library Card management"""
    queryset = LibraryCard.objects.all()
    serializer_class = LibraryCardSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['my_card']:
            return [IsStudent()]
        else:
            return [IsStaffOrAdmin()]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return LibraryCard.objects.none()
        
        if user.user_role in ['staff', 'admin']:
            return LibraryCard.objects.all()
        elif user.user_role == 'student':
            return LibraryCard.objects.filter(student__user=user)
        
        return LibraryCard.objects.none()
    
    def perform_create(self, serializer):
        """Generate card number and set issued_by"""
        card_number = generate_library_card_number()
        serializer.save(
            card_number=card_number,
            issued_by=self.request.user
        )
        logger.info(f"Library card created: {card_number} for student {serializer.instance.student.user.erp_id}")
    
    @swagger_auto_schema(
        operation_description="Get library card for a specific student",
        responses={200: LibraryCardSerializer()}
    )
    @action(detail=False, methods=['get'], url_path='student/(?P<student_id>[^/.]+)')
    def get_by_student(self, request, student_id=None):
        """Get library card by student ID"""
        try:
            student = Student.objects.get(id=student_id)
            try:
                card = LibraryCard.objects.get(student=student)
                serializer = self.get_serializer(card)
                return Response(serializer.data)
            except LibraryCard.DoesNotExist:
                return Response(
                    {'error': 'Library card not found for this student'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Get current student's library card",
        responses={200: LibraryCardSerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def my_card(self, request):
        """Get current student's library card"""
        try:
            student = request.user.student_profile
            try:
                card = LibraryCard.objects.get(student=student)
                serializer = self.get_serializer(card)
                return Response(serializer.data)
            except LibraryCard.DoesNotExist:
                return Response(
                    {'error': 'Library card not found. Please contact library staff.'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Suspend a library card",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'reason': openapi.Schema(type=openapi.TYPE_STRING, description='Reason for suspension')
            }
        ),
        responses={200: 'Card suspended successfully'}
    )
    @action(detail=True, methods=['post'])
    def suspend(self, request, pk=None):
        """Suspend a library card"""
        card = self.get_object()
        reason = request.data.get('reason', 'Suspended by staff')
        
        card.status = 'suspended'
        card.remarks = f"{card.remarks}\n{timezone.now()}: {reason}" if card.remarks else reason
        card.save()
        
        logger.info(f"Library card suspended: {card.card_number} by {request.user.erp_id}")
        
        return Response({
            'message': 'Library card suspended successfully',
            'card_number': card.card_number,
            'status': card.status
        })
    
    @swagger_auto_schema(
        operation_description="Activate a library card",
        responses={200: 'Card activated successfully'}
    )
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a suspended library card"""
        card = self.get_object()
                
        if card.get_pending_fine() > 0:
            return Response(
                {'error': f'Cannot activate card. Pending fine: ₹{card.get_pending_fine()}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        card.status = 'active'
        card.save()
        
        logger.info(f"Library card activated: {card.card_number} by {request.user.erp_id}")
        
        return Response({
            'message': 'Library card activated successfully',
            'card_number': card.card_number,
            'status': card.status
        })

class BookIssueViewSet(viewsets.ModelViewSet):
    """ViewSet for Book Issue/Return operations"""
    queryset = BookIssue.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return BookIssueCreateSerializer
        return BookIssueSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['my_books', 'my_history']:
            return [IsStudent()]
        else:
            return [IsStaffOrAdmin()]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return BookIssue.objects.none()
        
        if user.user_role in ['staff', 'admin']:
            return BookIssue.objects.all()
        elif user.user_role == 'student':
            return BookIssue.objects.filter(student__user=user)
        
        return BookIssue.objects.none()
    
    def perform_create(self, serializer):
        """Issue book and send confirmation email"""
        book_issue = serializer.save(issued_by=self.request.user)
        
        logger.info(f"Book issued: {book_issue.book.title} to {book_issue.student.user.erp_id}")
        
        # Send confirmation email
        send_book_issued_email(book_issue)
        
    @swagger_auto_schema(
        operation_description="Return a book",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'message': openapi.Schema(type=openapi.TYPE_STRING),
                'fine_amount': openapi.Schema(type=openapi.TYPE_NUMBER),
                'status': openapi.Schema(type=openapi.TYPE_STRING)
            }
        )}
    )
    @action(detail=True, methods=['post'])
    def return_book(self, request, pk=None):
        """Process book return"""
        book_issue = self.get_object()
        
        if book_issue.status in ['returned', 'lost']:
            return Response(
                {'error': f'Book already {book_issue.status}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Process return
        fine_amount = book_issue.return_book(returned_by=request.user)
        
        # Send email notification
        send_book_returned_email(book_issue)
        
        if fine_amount > 0:
            send_fine_notification_email(book_issue)
        
        return Response({
            'message': 'Book returned successfully',
            'fine_amount': float(fine_amount),
            'status': book_issue.status,
            'return_date': book_issue.return_date
        })
    
    @swagger_auto_schema(
        operation_description="Get all overdue books",
        responses={200: BookIssueSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """Get list of overdue books"""
        overdue_books = BookIssue.objects.filter(
            status__in=['issued', 'overdue'],
            due_date__lt=timezone.now().date()
        )
        
        serializer = self.get_serializer(overdue_books, many=True)
        
        return Response({
            'count': overdue_books.count(),
            'total_fine': sum(float(book.calculate_fine()) for book in overdue_books),
            'results': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get currently issued books",
        responses={200: BookIssueSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def currently_issued(self, request):
        """Get list of currently issued books"""
        issued_books = BookIssue.objects.filter(status='issued')
        serializer = self.get_serializer(issued_books, many=True)
        
        return Response({
            'count': issued_books.count(),
            'results': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get current student's issued books",
        responses={200: StudentBooksSerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def my_books(self, request):
        """Get current student's issued books"""
        try:
            student = request.user.student_profile
            
            currently_issued = BookIssue.objects.filter(
                student=student,
                status='issued'
            )
            
            overdue_books = BookIssue.objects.filter(
                student=student,
                status__in=['issued', 'overdue'],
                due_date__lt=timezone.now().date()
            )
            
            history = BookIssue.objects.filter(
                student=student,
                status='returned'
            ).order_by('-return_date')[:10]
            
            # Get library card info
            try:
                card = LibraryCard.objects.get(student=student)
                total_fine = float(card.total_fine)
                pending_fine = float(card.get_pending_fine())
            except LibraryCard.DoesNotExist:
                total_fine = 0
                pending_fine = 0
            
            data = {
                'currently_issued': BookIssueSerializer(currently_issued, many=True).data,
                'overdue_books': BookIssueSerializer(overdue_books, many=True).data,
                'history': BookIssueSerializer(history, many=True).data,
                'total_books_issued': currently_issued.count(),
                'total_fine': total_fine,
                'pending_fine': pending_fine
            }
            
            return Response(data)
            
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Calculate fine for a book issue",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'fine_amount': openapi.Schema(type=openapi.TYPE_NUMBER),
                'days_overdue': openapi.Schema(type=openapi.TYPE_INTEGER),
                'is_overdue': openapi.Schema(type=openapi.TYPE_BOOLEAN)
            }
        )}
    )
    @action(detail=True, methods=['post'])
    def calculate_fine(self, request, pk=None):
        """Calculate fine for a book issue"""
        book_issue = self.get_object()
        fine_amount = book_issue.calculate_fine()
        
        return Response({
            'fine_amount': float(fine_amount),
            'days_overdue': book_issue.days_overdue(),
            'is_overdue': book_issue.is_overdue(),
            'fine_per_day': float(book_issue.fine_per_day)
        })


class FinePaymentViewSet(viewsets.ModelViewSet):
    """ViewSet for Fine Payment operations"""
    queryset = FinePayment.objects.all()
    serializer_class = FinePaymentSerializer
    permission_classes = [IsStaffOrAdmin]
    
    def perform_create(self, serializer):
        """Record fine payment"""
        payment = serializer.save(received_by=self.request.user)
        
        logger.info(f"Fine payment recorded: ₹{payment.amount} for card {payment.library_card.card_number}")
    
    @swagger_auto_schema(
        operation_description="Get pending fines",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'total_pending': openapi.Schema(type=openapi.TYPE_NUMBER),
                'count': openapi.Schema(type=openapi.TYPE_INTEGER),
                'cards': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending fines"""
        cards_with_fines = LibraryCard.objects.filter(
            total_fine__gt=0
        ).exclude(
            total_fine=models.F('fine_paid')
        )
        
        pending_data = []
        total_pending = 0
        
        for card in cards_with_fines:
            pending_fine = card.get_pending_fine()
            if pending_fine > 0:
                pending_data.append({
                    'card_number': card.card_number,
                    'student_name': f"{card.student.first_name} {card.student.last_name}",
                    'student_erp_id': card.student.user.erp_id,
                    'pending_fine': float(pending_fine),
                    'total_fine': float(card.total_fine),
                    'fine_paid': float(card.fine_paid)
                })
                total_pending += pending_fine
        
        return Response({
            'total_pending': float(total_pending),
            'count': len(pending_data),
            'cards': pending_data
        })


class BookReservationViewSet(viewsets.ModelViewSet):
    """ViewSet for Book Reservation operations"""
    queryset = BookReservation.objects.all()
    serializer_class = BookReservationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return BookReservation.objects.none()
        
        if user.user_role in ['staff', 'admin']:
            return BookReservation.objects.all()
        elif user.user_role == 'student':
            return BookReservation.objects.filter(student__user=user)
        
        return BookReservation.objects.none()
    
    @swagger_auto_schema(
        operation_description="Get current student's reservations",
        responses={200: BookReservationSerializer(many=True)}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def my_reservations(self, request):
        """Get current student's reservations"""
        try:
            student = request.user.student_profile
            reservations = BookReservation.objects.filter(student=student)
            serializer = self.get_serializer(reservations, many=True)
            
            return Response({
                'count': reservations.count(),
                'results': serializer.data
            })
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class LibraryStatisticsViewSet(viewsets.ViewSet):
    """ViewSet for Library Statistics"""
    permission_classes = [IsStaffOrAdmin]
    
    @swagger_auto_schema(
        operation_description="Get overall library statistics",
        responses={200: LibraryStatisticsSerializer()}
    )
    def list(self, request):
        """Get overall library statistics"""
        # Book statistics
        total_books = Book.objects.filter(is_active=True).aggregate(
            total=Sum('total_copies')
        )['total'] or 0
        
        available_books = Book.objects.filter(is_active=True).aggregate(
            available=Sum('available_copies')
        )['available'] or 0
        
        issued_books = BookIssue.objects.filter(status='issued').count()
        overdue_books = BookIssue.objects.filter(
            status__in=['issued', 'overdue'],
            due_date__lt=timezone.now().date()
        ).count()
        
        # Student statistics
        total_students = LibraryCard.objects.count()
        active_cards = LibraryCard.objects.filter(status='active').count()
        
        # Fine statistics
        total_fines = LibraryCard.objects.aggregate(
            total=Sum('total_fine')
        )['total'] or 0
        
        fines_collected = LibraryCard.objects.aggregate(
            collected=Sum('fine_paid')
        )['collected'] or 0
        
        pending_fines = float(total_fines) - float(fines_collected)
        
        data = {
            'total_books': total_books,
            'available_books': available_books,
            'issued_books': issued_books,
            'overdue_books': overdue_books,
            'total_students': total_students,
            'active_cards': active_cards,
            'total_fines_collected': float(fines_collected),
            'pending_fines': float(pending_fines)
        }
        
        serializer = LibraryStatisticsSerializer(data)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Get popular books report",
        responses={200: openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(type=openapi.TYPE_OBJECT)
        )}
    )
    @action(detail=False, methods=['get'])
    def popular_books(self, request):
        """Get most issued books"""
        popular = BookIssue.objects.values(
            'book__id', 'book__title', 'book__author'
        ).annotate(
            issue_count=Count('id')
        ).order_by('-issue_count')[:10]
        
        return Response({
            'count': len(popular),
            'results': list(popular)
        })
    
    @swagger_auto_schema(
        operation_description="Get overdue report",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'total_overdue': openapi.Schema(type=openapi.TYPE_INTEGER),
                'total_fine': openapi.Schema(type=openapi.TYPE_NUMBER),
                'books': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'])
    def overdue_report(self, request):
        """Get detailed overdue books report"""
        overdue_books = BookIssue.objects.filter(
            status__in=['issued', 'overdue'],
            due_date__lt=timezone.now().date()
        ).select_related('book', 'student', 'library_card')
        
        total_fine = sum(float(book.calculate_fine()) for book in overdue_books)
        
        overdue_data = []
        for issue in overdue_books:
            overdue_data.append({
                'book_title': issue.book.title,
                'student_name': f"{issue.student.first_name} {issue.student.last_name}",
                'student_erp_id': issue.student.user.erp_id,
                'card_number': issue.library_card.card_number,
                'issue_date': issue.issue_date,
                'due_date': issue.due_date,
                'days_overdue': issue.days_overdue(),
                'fine_amount': float(issue.fine_amount)
            })
        
        return Response({
            'total_overdue': overdue_books.count(),
            'total_fine': float(total_fine),
            'books': overdue_data
        })

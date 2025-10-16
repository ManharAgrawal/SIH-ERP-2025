"""
Test cases for library models
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from library.models import Book, LibraryCard, BookIssue, FinePayment


@pytest.mark.django_db
class TestBookModel:
    """Test Book model"""
    
    def test_book_creation(self, book):
        """Test book is created successfully"""
        assert book.isbn == '9781234567890'
        assert book.title == 'Test Book'
        assert book.total_copies == 5
        assert book.available_copies == 5
        assert book.is_active is True
    
    def test_book_is_available(self, book):
        """Test book availability check"""
        assert book.is_available() is True
        
        # Make book unavailable
        book.available_copies = 0
        book.save()
        assert book.is_available() is False
    
    def test_book_update_availability(self, book):
        """Test book availability update"""
        book.available_copies = 0
        book.update_availability()
        assert book.status == 'issued'
        
        book.available_copies = 3
        book.update_availability()
        assert book.status == 'available'
    
    def test_book_str_representation(self, book):
        """Test book string representation"""
        assert str(book) == 'Test Book by Test Author'


@pytest.mark.django_db
class TestLibraryCardModel:
    """Test LibraryCard model"""
    
    def test_library_card_creation(self, library_card):
        """Test library card is created successfully"""
        assert library_card.card_number == 'LIB-2025-123456'
        assert library_card.status == 'active'
        assert library_card.max_books_allowed == 5
        assert library_card.current_books_issued == 0
    
    def test_library_card_is_valid(self, library_card):
        """Test library card validity check"""
        assert library_card.is_valid() is True
        
        # Add pending fine
        library_card.total_fine = 100
        library_card.save()
        assert library_card.is_valid() is False
    
    def test_library_card_can_issue_book(self, library_card):
        """Test if card can issue more books"""
        assert library_card.can_issue_book() is True
        
        # Reach maximum limit
        library_card.current_books_issued = 5
        library_card.save()
        assert library_card.can_issue_book() is False
    
    def test_library_card_get_pending_fine(self, library_card):
        """Test pending fine calculation"""
        library_card.total_fine = 100
        library_card.fine_paid = 30
        library_card.save()
        assert library_card.get_pending_fine() == 70
    
    def test_library_card_add_fine(self, library_card):
        """Test adding fine to card"""
        library_card.add_fine(50)
        assert library_card.total_fine == 50
        assert library_card.status == 'suspended'
    
    def test_library_card_pay_fine(self, library_card):
        """Test fine payment"""
        library_card.total_fine = 100
        library_card.status = 'suspended'
        library_card.save()
        
        library_card.pay_fine(100)
        assert library_card.fine_paid == 100
        assert library_card.status == 'active'


@pytest.mark.django_db
class TestBookIssueModel:
    """Test BookIssue model"""
    
    def test_book_issue_creation(self, book_issue):
        """Test book issue is created successfully"""
        assert book_issue.status == 'issued'
        assert book_issue.days_allowed == 14
        assert book_issue.fine_amount == 0
    
    def test_book_issue_due_date_auto_set(self, book, library_card, student_profile, staff_user):
        """Test due date is automatically set"""
        issue = BookIssue.objects.create(
            book=book,
            library_card=library_card,
            student=student_profile,
            days_allowed=14,
            issued_by=staff_user
        )
        expected_due_date = (timezone.now() + timedelta(days=14)).date()
        assert issue.due_date == expected_due_date
    
    def test_book_issue_is_overdue(self, book_issue):
        """Test overdue detection"""
        assert book_issue.is_overdue() is False
        
        # Set due date to past
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        assert book_issue.is_overdue() is True
    
    def test_book_issue_days_overdue(self, book_issue):
        """Test days overdue calculation"""
        assert book_issue.days_overdue() == 0
        
        # Set due date to 5 days ago
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        assert book_issue.days_overdue() == 5
    
    def test_book_issue_calculate_fine(self, book_issue):
        """Test fine calculation"""
        # Set due date to 5 days ago
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.fine_per_day = 5
        book_issue.save()
        
        fine = book_issue.calculate_fine()
        assert fine == 25  # 5 days * 5 rupees
    
    def test_book_issue_return_book(self, book_issue, staff_user):
        """Test book return process"""
        initial_available = book_issue.book.available_copies
        initial_issued = book_issue.library_card.current_books_issued
        
        fine = book_issue.return_book(returned_by=staff_user)
        
        assert book_issue.status == 'returned'
        assert book_issue.return_date is not None
        assert book_issue.book.available_copies == initial_available + 1
        assert book_issue.library_card.current_books_issued == initial_issued - 1
    
    def test_book_issue_should_send_reminder(self, book_issue):
        """Test reminder sending logic"""
        # Due in 3 days - should not send
        book_issue.due_date = timezone.now().date() + timedelta(days=3)
        book_issue.save()
        assert book_issue.should_send_reminder() is False
        
        # Due in 2 days - should send
        book_issue.due_date = timezone.now().date() + timedelta(days=2)
        book_issue.save()
        assert book_issue.should_send_reminder() is True
        
        # Already sent - should not send again
        book_issue.reminder_sent = True
        book_issue.save()
        assert book_issue.should_send_reminder() is False


@pytest.mark.django_db
class TestFinePaymentModel:
    """Test FinePayment model"""
    
    def test_fine_payment_creation(self, library_card, staff_user):
        """Test fine payment is created successfully"""
        library_card.total_fine = 100
        library_card.save()
        
        payment = FinePayment.objects.create(
            library_card=library_card,
            amount=50,
            payment_method='cash',
            received_by=staff_user
        )
        
        assert payment.amount == 50
        assert payment.payment_method == 'cash'
        assert library_card.fine_paid == 50
    
    def test_fine_payment_updates_card(self, library_card, staff_user):
        """Test fine payment updates library card"""
        library_card.total_fine = 100
        library_card.status = 'suspended'
        library_card.save()
        
        # Pay full fine
        FinePayment.objects.create(
            library_card=library_card,
            amount=100,
            payment_method='cash',
            received_by=staff_user
        )
        
        library_card.refresh_from_db()
        assert library_card.fine_paid == 100
        assert library_card.status == 'active'

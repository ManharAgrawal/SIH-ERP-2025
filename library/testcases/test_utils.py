"""
Test cases for library utility functions
"""

import pytest
from django.utils import timezone
from datetime import timedelta
from library.utils import (
    generate_library_card_number,
    send_book_issued_email,
    send_book_reminder_email,
    send_book_returned_email,
    send_fine_notification_email,
    calculate_all_overdue_fines,
    send_all_book_reminders,
    expire_library_cards
)
from library.models import LibraryCard, BookIssue


@pytest.mark.django_db
class TestUtilityFunctions:
    """Test utility functions"""
    
    def test_generate_library_card_number(self):
        """Test library card number generation"""
        card_number = generate_library_card_number()
        
        assert card_number.startswith('LIB-')
        assert len(card_number) == 16  # LIB-YYYY-XXXXXX
        
        # Test uniqueness
        card_number2 = generate_library_card_number()
        assert card_number != card_number2
    
    def test_send_book_issued_email(self, book_issue):
        """Test sending book issued email"""
        result = send_book_issued_email(book_issue)
        assert result is True
    
    def test_send_book_reminder_email(self, book_issue):
        """Test sending book reminder email"""
        result = send_book_reminder_email(book_issue)
        assert result is True
        
        # Check reminder marked as sent
        book_issue.refresh_from_db()
        assert book_issue.reminder_sent is True
        assert book_issue.reminder_sent_date is not None
    
    def test_send_book_returned_email(self, book_issue, staff_user):
        """Test sending book returned email"""
        book_issue.return_book(returned_by=staff_user)
        result = send_book_returned_email(book_issue)
        assert result is True
    
    def test_send_fine_notification_email(self, book_issue):
        """Test sending fine notification email"""
        # Make book overdue
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.calculate_fine()
        
        result = send_fine_notification_email(book_issue)
        assert result is True
    
    def test_calculate_all_overdue_fines(self, book_issue):
        """Test calculating all overdue fines"""
        # Make book overdue
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        
        result = calculate_all_overdue_fines()
        
        assert result['books_updated'] >= 1
        assert result['total_fine'] > 0
    
    def test_send_all_book_reminders(self, book_issue):
        """Test sending all book reminders"""
        # Set due date to 2 days from now
        book_issue.due_date = timezone.now().date() + timedelta(days=2)
        book_issue.reminder_sent = False
        book_issue.save()
        
        result = send_all_book_reminders()
        
        assert result['reminders_sent'] >= 1
    
    def test_expire_library_cards(self, library_card):
        """Test expiring library cards"""
        # Set expiry date to past
        library_card.expiry_date = timezone.now().date() - timedelta(days=1)
        library_card.status = 'active'
        library_card.save()
        
        result = expire_library_cards()
        
        assert result['cards_expired'] >= 1
        
        # Check card is expired
        library_card.refresh_from_db()
        assert library_card.status == 'expired'


@pytest.mark.django_db
class TestEmailFunctions:
    """Test email sending functions"""
    
    def test_email_functions_handle_errors_gracefully(self, book_issue):
        """Test email functions don't crash on errors"""
        # Even if email fails, functions should return False, not crash
        result = send_book_issued_email(book_issue)
        assert isinstance(result, bool)
        
        result = send_book_reminder_email(book_issue)
        assert isinstance(result, bool)
        
        result = send_book_returned_email(book_issue)
        assert isinstance(result, bool)
        
        result = send_fine_notification_email(book_issue)
        assert isinstance(result, bool)

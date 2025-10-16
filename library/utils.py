"""
Utility functions for library app
Contains helper functions for email notifications, card generation, and other reusable logic
"""

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
import random
import string
import logging

logger = logging.getLogger('library')


def generate_library_card_number():
    """
    Generate unique library card number
    Format: LIB-YYYY-XXXXXX (e.g., LIB-2025-123456)
    """
    year = timezone.now().year
    random_digits = ''.join(random.choices(string.digits, k=6))
    card_number = f"LIB-{year}-{random_digits}"
    
    # Check if card number already exists
    from .models import LibraryCard
    while LibraryCard.objects.filter(card_number=card_number).exists():
        random_digits = ''.join(random.choices(string.digits, k=6))
        card_number = f"LIB-{year}-{random_digits}"
    
    return card_number


def send_book_issued_email(book_issue):
    """
    Send email notification when book is issued to student
    
    Args:
        book_issue: BookIssue instance
    """
    try:
        student = book_issue.student
        book = book_issue.book
        
        subject = f'Book Issued: {book.title}'
        message = f"""
Dear {student.first_name} {student.last_name},

The following book has been issued to you:

Book Details:
- Title: {book.title}
- Author: {book.author}
- ISBN: {book.isbn}

Issue Details:
- Issue Date: {book_issue.issue_date.strftime('%d %B %Y, %I:%M %p')}
- Due Date: {book_issue.due_date.strftime('%d %B %Y')}
- Days Allowed: {book_issue.days_allowed} days

Important:
- Please return the book on or before the due date
- Late returns will incur a fine of ₹{book_issue.fine_per_day} per day
- You will receive a reminder email 2 days before the due date

Library Card: {book_issue.library_card.card_number}

For any queries, please contact the library staff.

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        logger.info(f"Book issued email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send book issued email: {str(e)}")
        return False


def send_book_reminder_email(book_issue):
    """
    Send reminder email when book due date is approaching
    
    Args:
        book_issue: BookIssue instance
    """
    try:
        student = book_issue.student
        book = book_issue.book
        
        days_until_due = (book_issue.due_date - timezone.now().date()).days
        
        subject = f'Reminder: Book Due Soon - {book.title}'
        message = f"""
Dear {student.first_name} {student.last_name},

This is a friendly reminder that the following book is due soon:

Book Details:
- Title: {book.title}
- Author: {book.author}

Due Date: {book_issue.due_date.strftime('%d %B %Y')}
Days Remaining: {days_until_due} day(s)

Please return the book on or before the due date to avoid late fees.

Late Fee: ₹{book_issue.fine_per_day} per day after due date

Library Card: {book_issue.library_card.card_number}

You can return the book at the library during working hours.

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        # Mark reminder as sent
        book_issue.reminder_sent = True
        book_issue.reminder_sent_date = timezone.now()
        book_issue.save()
        
        logger.info(f"Book reminder email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send book reminder email: {str(e)}")
        return False


def send_book_returned_email(book_issue):
    """
    Send email notification when book is returned
    
    Args:
        book_issue: BookIssue instance
    """
    try:
        student = book_issue.student
        book = book_issue.book
        
        subject = f'Book Returned: {book.title}'
        
        if book_issue.fine_amount > 0:
            fine_message = f"""
Fine Details:
- Days Overdue: {book_issue.days_overdue()}
- Fine Amount: ₹{book_issue.fine_amount}
- Fine Status: {'Paid' if book_issue.fine_paid else 'Pending'}

Please pay the fine at the library counter at your earliest convenience.
            """
        else:
            fine_message = "No fine applicable. Thank you for returning on time!"
        
        message = f"""
Dear {student.first_name} {student.last_name},

The following book has been successfully returned:

Book Details:
- Title: {book.title}
- Author: {book.author}

Return Details:
- Issue Date: {book_issue.issue_date.strftime('%d %B %Y')}
- Due Date: {book_issue.due_date.strftime('%d %B %Y')}
- Return Date: {book_issue.return_date.strftime('%d %B %Y, %I:%M %p')}

{fine_message}

Library Card: {book_issue.library_card.card_number}

Thank you for using our library!

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        logger.info(f"Book returned email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send book returned email: {str(e)}")
        return False


def send_fine_notification_email(book_issue):
    """
    Send email notification about fine
    
    Args:
        book_issue: BookIssue instance
    """
    try:
        student = book_issue.student
        book = book_issue.book
        
        subject = f'Library Fine Notice - {book.title}'
        message = f"""
Dear {student.first_name} {student.last_name},

You have incurred a fine for late return of the following book:

Book Details:
- Title: {book.title}
- Author: {book.author}

Fine Details:
- Due Date: {book_issue.due_date.strftime('%d %B %Y')}
- Return Date: {book_issue.return_date.strftime('%d %B %Y')}
- Days Overdue: {book_issue.days_overdue()}
- Fine Per Day: ₹{book_issue.fine_per_day}
- Total Fine: ₹{book_issue.fine_amount}

Library Card: {book_issue.library_card.card_number}

Please pay the fine at the library counter. Your library card will be suspended until the fine is paid.

Payment Methods:
- Cash
- Card
- UPI
- Online

For any queries, please contact the library staff.

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        logger.info(f"Fine notification email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send fine notification email: {str(e)}")
        return False


def send_library_card_created_email(library_card):
    """
    Send email notification when library card is created
    
    Args:
        library_card: LibraryCard instance
    """
    try:
        student = library_card.student
        
        subject = 'Library Card Created Successfully'
        message = f"""
Dear {student.first_name} {student.last_name},

Your library card has been created successfully!

Card Details:
- Card Number: {library_card.card_number}
- Issue Date: {library_card.issue_date.strftime('%d %B %Y')}
- Expiry Date: {library_card.expiry_date.strftime('%d %B %Y')}
- Status: {library_card.get_status_display()}

Card Limits:
- Maximum Books Allowed: {library_card.max_books_allowed}
- Current Books Issued: {library_card.current_books_issued}

You can now borrow books from the library. Please carry your student ID card when visiting the library.

Library Rules:
1. Books must be returned on or before the due date
2. Late returns will incur a fine of ₹5 per day
3. Lost or damaged books must be paid for
4. Library card must be presented when borrowing books

For any queries, please contact the library staff.

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        logger.info(f"Library card created email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send library card created email: {str(e)}")
        return False


def send_card_suspended_email(library_card, reason):
    """
    Send email notification when library card is suspended
    
    Args:
        library_card: LibraryCard instance
        reason: Reason for suspension
    """
    try:
        student = library_card.student
        
        subject = 'Library Card Suspended'
        message = f"""
Dear {student.first_name} {student.last_name},

Your library card has been suspended.

Card Number: {library_card.card_number}
Reason: {reason}

Pending Fine: ₹{library_card.get_pending_fine()}

Your card will be reactivated once:
1. All pending fines are paid
2. All overdue books are returned

Please visit the library to resolve this issue.

For any queries, please contact the library staff.

Best Regards,
Library Management System
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=True,
        )
        
        logger.info(f"Card suspended email sent to {student.user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send card suspended email: {str(e)}")
        return False


def calculate_all_overdue_fines():
    """
    Calculate fines for all overdue books
    This function can be called by a management command
    
    Returns:
        dict: Summary of fines calculated
    """
    from .models import BookIssue
    
    overdue_books = BookIssue.objects.filter(
        status__in=['issued', 'overdue'],
        due_date__lt=timezone.now().date()
    )
    
    total_fine = 0
    books_updated = 0
    
    for book_issue in overdue_books:
        fine = book_issue.calculate_fine()
        total_fine += fine
        books_updated += 1
        
        # Update status to overdue
        if book_issue.status == 'issued':
            book_issue.status = 'overdue'
            book_issue.save()
    
    logger.info(f"Calculated fines for {books_updated} overdue books. Total fine: ₹{total_fine}")
    
    return {
        'books_updated': books_updated,
        'total_fine': float(total_fine)
    }


def send_all_book_reminders():
    """
    Send reminder emails for all books due soon
    This function can be called by a management command
    
    Returns:
        dict: Summary of reminders sent
    """
    from .models import BookIssue
    
    # Get books that need reminders (due in 2 days or less, reminder not sent)
    books_due_soon = BookIssue.objects.filter(
        status='issued',
        reminder_sent=False,
        due_date__lte=timezone.now().date() + timezone.timedelta(days=2),
        due_date__gte=timezone.now().date()
    )
    
    reminders_sent = 0
    
    for book_issue in books_due_soon:
        if send_book_reminder_email(book_issue):
            reminders_sent += 1
    
    logger.info(f"Sent {reminders_sent} book reminder emails")
    
    return {
        'reminders_sent': reminders_sent,
        'total_books': books_due_soon.count()
    }


def expire_library_cards():
    """
    Mark expired library cards
    This function can be called by a management command
    
    Returns:
        dict: Summary of cards expired
    """
    from .models import LibraryCard
    
    expired_cards = LibraryCard.objects.filter(
        status='active',
        expiry_date__lt=timezone.now().date()
    )
    
    cards_expired = 0
    
    for card in expired_cards:
        card.status = 'expired'
        card.save()
        cards_expired += 1
        
        logger.info(f"Library card expired: {card.card_number}")
    
    return {
        'cards_expired': cards_expired
    }

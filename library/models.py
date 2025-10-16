from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger('library')

class Book(models.Model):
    """Model for library books"""
    
    BOOK_STATUS_CHOICES = [
        ('available', 'Available'),
        ('issued', 'Issued'),
        ('reserved', 'Reserved'),
        ('maintenance', 'Under Maintenance'),
        ('lost', 'Lost'),
    ]
    
    # Book Information
    isbn = models.CharField(max_length=13, unique=True, help_text="ISBN-13 number")
    title = models.CharField(max_length=300)
    author = models.CharField(max_length=200)
    publisher = models.CharField(max_length=200, blank=True, null=True)
    publication_year = models.IntegerField(validators=[MinValueValidator(1800), MaxValueValidator(2100)])
    edition = models.CharField(max_length=50, blank=True, null=True)
    
    # Classification
    category = models.CharField(max_length=100, help_text="e.g., Computer Science, Mathematics, Fiction")
    subject = models.CharField(max_length=100, blank=True, null=True)
    language = models.CharField(max_length=50, default='English')
    
    # Physical Details
    pages = models.IntegerField(validators=[MinValueValidator(1)], null=True, blank=True)
    shelf_location = models.CharField(max_length=50, help_text="e.g., A-12, B-45")
    
    # Availability
    total_copies = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    available_copies = models.IntegerField(default=1, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=BOOK_STATUS_CHOICES, default='available')
    
    # Additional Info
    description = models.TextField(blank=True, null=True)
    cover_image = models.ImageField(upload_to='library/book_covers/', blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Metadata
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='books_added'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['title']
        verbose_name = 'Book'
        verbose_name_plural = 'Books'
        indexes = [
            models.Index(fields=['isbn']),
            models.Index(fields=['title']),
            models.Index(fields=['author']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return f"{self.title} by {self.author}"
    
    def is_available(self):
        """Check if book is available for issue"""
        return self.available_copies > 0 and self.status == 'available'
    
    def update_availability(self):
        """Update book status based on available copies"""
        if self.available_copies == 0:
            self.status = 'issued'
        elif self.available_copies > 0:
            self.status = 'available'
        self.save()


class LibraryCard(models.Model):
    """Model for student library cards"""
    
    CARD_STATUS_CHOICES = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('expired', 'Expired'),
        ('blocked', 'Blocked'),
    ]
    
    # Card Information
    card_number = models.CharField(max_length=20, unique=True)
    student = models.OneToOneField(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='library_card'
    )
    
    # Status
    status = models.CharField(max_length=20, choices=CARD_STATUS_CHOICES, default='active')
    issue_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField()
    
    # Limits
    max_books_allowed = models.IntegerField(default=5, validators=[MinValueValidator(1)])
    current_books_issued = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    
    # Fine Information
    total_fine = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    fine_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Metadata
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='library_cards_issued'
    )
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Library Card'
        verbose_name_plural = 'Library Cards'
    
    def __str__(self):
        return f"Card {self.card_number} - {self.student.first_name} {self.student.last_name}"
    
    def is_valid(self):
        """Check if card is valid and active"""
        return (
            self.status == 'active' and
            self.expiry_date >= timezone.now().date() and
            self.get_pending_fine() == 0
        )
    
    def can_issue_book(self):
        """Check if student can issue more books"""
        return (
            self.is_valid() and
            self.current_books_issued < self.max_books_allowed
        )
    
    def get_pending_fine(self):
        """Calculate pending fine amount"""
        return self.total_fine - self.fine_paid
    
    def add_fine(self, amount):
        """Add fine to the card"""
        self.total_fine += amount
        if self.total_fine > 0:
            self.status = 'suspended'
        self.save()
    
    def pay_fine(self, amount):
        """Record fine payment"""
        self.fine_paid += amount
        if self.fine_paid >= self.total_fine:
            self.status = 'active'
        self.save()


class BookIssue(models.Model):
    """Model for book issue/return transactions"""
    
    ISSUE_STATUS_CHOICES = [
        ('issued', 'Issued'),
        ('returned', 'Returned'),
        ('overdue', 'Overdue'),
        ('lost', 'Lost'),
    ]
    
    # Issue Information
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='issues')
    library_card = models.ForeignKey(LibraryCard, on_delete=models.CASCADE, related_name='book_issues')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='book_issues')
    
    # Dates
    issue_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    return_date = models.DateTimeField(null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=ISSUE_STATUS_CHOICES, default='issued')
    days_allowed = models.IntegerField(default=14, validators=[MinValueValidator(1)])
    
    # Fine Information
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    fine_per_day = models.DecimalField(max_digits=5, decimal_places=2, default=5.00)
    fine_paid = models.BooleanField(default=False)
    
    # Staff Information
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='books_issued',
        limit_choices_to={'user_role__in': ['staff', 'admin']}
    )
    returned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='books_received',
        limit_choices_to={'user_role__in': ['staff', 'admin']}
    )
    
    # Additional Info
    remarks = models.TextField(blank=True, null=True)
    reminder_sent = models.BooleanField(default=False)
    reminder_sent_date = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-issue_date']
        verbose_name = 'Book Issue'
        verbose_name_plural = 'Book Issues'
        indexes = [
            models.Index(fields=['status', 'due_date']),
            models.Index(fields=['student', 'status']),
        ]
    
    def __str__(self):
        return f"{self.book.title} - {self.student.first_name} {self.student.last_name}"
    
    def save(self, *args, **kwargs):
        # Set due date if not provided
        if not self.due_date:
            self.due_date = (timezone.now() + timedelta(days=self.days_allowed)).date()
        
        # Check if overdue
        if self.status == 'issued' and timezone.now().date() > self.due_date:
            self.status = 'overdue'
            self.calculate_fine()
        
        super().save(*args, **kwargs)
    
    def is_overdue(self):
        """Check if book return is overdue"""
        return (
            self.status in ['issued', 'overdue'] and
            timezone.now().date() > self.due_date
        )
    
    def days_overdue(self):
        """Calculate number of days overdue"""
        if not self.is_overdue():
            return 0
        return (timezone.now().date() - self.due_date).days
    
    def calculate_fine(self):
        """Calculate fine for overdue book"""
        if self.is_overdue():
            days = self.days_overdue()
            self.fine_amount = days * self.fine_per_day
            self.save()
        return self.fine_amount
    
    def return_book(self, returned_by):
        """Process book return"""
        self.return_date = timezone.now()
        self.returned_to = returned_by
        
        # Calculate final fine
        if self.is_overdue():
            self.calculate_fine()
            self.status = 'overdue'
        else:
            self.status = 'returned'
        
        # Update book availability
        self.book.available_copies += 1
        self.book.update_availability()
        
        # Update library card
        self.library_card.current_books_issued -= 1
        if self.fine_amount > 0:
            self.library_card.add_fine(self.fine_amount)
        else:
            self.library_card.save()
        
        self.save()
        
        logger.info(f"Book returned: {self.book.title} by {self.student.user.erp_id}")
        
        return self.fine_amount
    
    def should_send_reminder(self):
        """Check if reminder should be sent"""
        days_until_due = (self.due_date - timezone.now().date()).days
        return (
            self.status == 'issued' and
            not self.reminder_sent and
            days_until_due <= 2 and
            days_until_due >= 0
        )


class FinePayment(models.Model):
    """Model for fine payment transactions"""
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('upi', 'UPI'),
        ('online', 'Online'),
    ]
    
    # Payment Information
    library_card = models.ForeignKey(LibraryCard, on_delete=models.CASCADE, related_name='fine_payments')
    book_issue = models.ForeignKey(BookIssue, on_delete=models.CASCADE, related_name='fine_payments', null=True, blank=True)
    
    # Amount
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    
    # Transaction Details
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    
    # Staff Information
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='fines_collected'
    )
    
    # Additional Info
    remarks = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-payment_date']
        verbose_name = 'Fine Payment'
        verbose_name_plural = 'Fine Payments'
    
    def __str__(self):
        return f"Payment of ₹{self.amount} - Card {self.library_card.card_number}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        # Update library card fine payment
        self.library_card.pay_fine(self.amount)
        
        # Mark book issue fine as paid if applicable
        if self.book_issue and self.amount >= self.book_issue.fine_amount:
            self.book_issue.fine_paid = True
            self.book_issue.save()


class BookReservation(models.Model):
    """Model for book reservations"""
    
    RESERVATION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('ready', 'Ready for Pickup'),
        ('fulfilled', 'Fulfilled'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]
    
    # Reservation Information
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='book_reservations')
    library_card = models.ForeignKey(LibraryCard, on_delete=models.CASCADE, related_name='reservations')
    
    # Status
    status = models.CharField(max_length=20, choices=RESERVATION_STATUS_CHOICES, default='pending')
    reservation_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateField()
    fulfilled_date = models.DateTimeField(null=True, blank=True)
    
    # Additional Info
    remarks = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-reservation_date']
        verbose_name = 'Book Reservation'
        verbose_name_plural = 'Book Reservations'
    
    def __str__(self):
        return f"{self.book.title} - Reserved by {self.student.first_name}"
    
    def save(self, *args, **kwargs):
        # Set expiry date if not provided (7 days from reservation)
        if not self.expiry_date:
            self.expiry_date = (timezone.now() + timedelta(days=7)).date()
        
        super().save(*args, **kwargs)

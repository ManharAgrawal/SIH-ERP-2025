from django.contrib import admin
from .models import Book, LibraryCard, BookIssue, FinePayment, BookReservation


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['isbn', 'title', 'author', 'category', 'total_copies', 'available_copies', 'status', 'is_active']
    list_filter = ['category', 'status', 'is_active', 'language']
    search_fields = ['isbn', 'title', 'author', 'subject']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Book Information', {
            'fields': ('isbn', 'title', 'author', 'publisher', 'publication_year', 'edition')
        }),
        ('Classification', {
            'fields': ('category', 'subject', 'language')
        }),
        ('Physical Details', {
            'fields': ('pages', 'shelf_location', 'cover_image')
        }),
        ('Availability', {
            'fields': ('total_copies', 'available_copies', 'status', 'price')
        }),
        ('Additional Info', {
            'fields': ('description', 'is_active', 'added_by', 'created_at', 'updated_at')
        }),
    )


@admin.register(LibraryCard)
class LibraryCardAdmin(admin.ModelAdmin):
    list_display = ['card_number', 'student', 'status', 'current_books_issued', 'max_books_allowed', 'get_pending_fine', 'expiry_date']
    list_filter = ['status', 'issue_date', 'expiry_date']
    search_fields = ['card_number', 'student__first_name', 'student__last_name', 'student__user__erp_id']
    readonly_fields = ['created_at', 'updated_at', 'get_pending_fine']
    fieldsets = (
        ('Card Information', {
            'fields': ('card_number', 'student', 'status')
        }),
        ('Dates', {
            'fields': ('issue_date', 'expiry_date')
        }),
        ('Limits', {
            'fields': ('max_books_allowed', 'current_books_issued')
        }),
        ('Fine Information', {
            'fields': ('total_fine', 'fine_paid', 'get_pending_fine')
        }),
        ('Metadata', {
            'fields': ('issued_by', 'remarks', 'created_at', 'updated_at')
        }),
    )
    
    def get_pending_fine(self, obj):
        return f"₹{obj.get_pending_fine()}"
    get_pending_fine.short_description = 'Pending Fine'


@admin.register(BookIssue)
class BookIssueAdmin(admin.ModelAdmin):
    list_display = ['book', 'student', 'issue_date', 'due_date', 'return_date', 'status', 'fine_amount', 'days_overdue']
    list_filter = ['status', 'issue_date', 'due_date', 'reminder_sent']
    search_fields = ['book__title', 'student__first_name', 'student__last_name', 'student__user__erp_id']
    readonly_fields = ['created_at', 'updated_at', 'days_overdue', 'reminder_sent_date']
    date_hierarchy = 'issue_date'
    fieldsets = (
        ('Issue Information', {
            'fields': ('book', 'library_card', 'student')
        }),
        ('Dates', {
            'fields': ('issue_date', 'due_date', 'return_date', 'days_allowed')
        }),
        ('Status', {
            'fields': ('status', 'days_overdue')
        }),
        ('Fine Information', {
            'fields': ('fine_amount', 'fine_per_day', 'fine_paid')
        }),
        ('Staff Information', {
            'fields': ('issued_by', 'returned_to')
        }),
        ('Additional Info', {
            'fields': ('remarks', 'reminder_sent', 'reminder_sent_date', 'created_at', 'updated_at')
        }),
    )
    
    def days_overdue(self, obj):
        return obj.days_overdue()
    days_overdue.short_description = 'Days Overdue'


@admin.register(FinePayment)
class FinePaymentAdmin(admin.ModelAdmin):
    list_display = ['library_card', 'amount', 'payment_method', 'payment_date', 'received_by']
    list_filter = ['payment_method', 'payment_date']
    search_fields = ['library_card__card_number', 'library_card__student__first_name', 'transaction_id']
    readonly_fields = ['payment_date']
    date_hierarchy = 'payment_date'
    fieldsets = (
        ('Payment Information', {
            'fields': ('library_card', 'book_issue', 'amount', 'payment_method')
        }),
        ('Transaction Details', {
            'fields': ('transaction_id', 'payment_date', 'received_by')
        }),
        ('Additional Info', {
            'fields': ('remarks',)
        }),
    )


@admin.register(BookReservation)
class BookReservationAdmin(admin.ModelAdmin):
    list_display = ['book', 'student', 'status', 'reservation_date', 'expiry_date', 'fulfilled_date']
    list_filter = ['status', 'reservation_date', 'expiry_date']
    search_fields = ['book__title', 'student__first_name', 'student__last_name']
    readonly_fields = ['reservation_date', 'fulfilled_date']
    date_hierarchy = 'reservation_date'
    fieldsets = (
        ('Reservation Information', {
            'fields': ('book', 'student', 'library_card', 'status')
        }),
        ('Dates', {
            'fields': ('reservation_date', 'expiry_date', 'fulfilled_date')
        }),
        ('Additional Info', {
            'fields': ('remarks',)
        }),
    )

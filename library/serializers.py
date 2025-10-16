from rest_framework import serializers
from .models import Book, LibraryCard, BookIssue, FinePayment, BookReservation
from students.models import Student
from django.utils import timezone
from datetime import timedelta


class BookSerializer(serializers.ModelSerializer):
    """Serializer for Book model"""
    added_by_name = serializers.SerializerMethodField()
    is_available_now = serializers.SerializerMethodField()
    
    class Meta:
        model = Book
        fields = '__all__'
        read_only_fields = ['added_by', 'created_at', 'updated_at', 'available_copies']
    
    def get_added_by_name(self, obj):
        if obj.added_by:
            return f"{obj.added_by.first_name} {obj.added_by.last_name}"
        return None
    
    def get_is_available_now(self, obj):
        return obj.is_available()
    
    def validate_isbn(self, value):
        # Basic ISBN-13 validation
        if len(value) != 13 or not value.isdigit():
            raise serializers.ValidationError("ISBN must be a 13-digit number")
        return value
    
    def validate(self, data):
        # Ensure available_copies doesn't exceed total_copies
        total = data.get('total_copies', getattr(self.instance, 'total_copies', 1))
        available = data.get('available_copies', getattr(self.instance, 'available_copies', 1))
        
        if available > total:
            raise serializers.ValidationError("Available copies cannot exceed total copies")
        
        return data


class BookListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for book lists"""
    is_available_now = serializers.SerializerMethodField()
    
    class Meta:
        model = Book
        fields = ['id', 'isbn', 'title', 'author', 'category', 'available_copies', 
                 'total_copies', 'status', 'is_available_now', 'shelf_location']
    
    def get_is_available_now(self, obj):
        return obj.is_available()


class LibraryCardSerializer(serializers.ModelSerializer):
    """Serializer for LibraryCard model"""
    student_name = serializers.SerializerMethodField()
    student_erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    pending_fine = serializers.SerializerMethodField()
    is_card_valid = serializers.SerializerMethodField()
    can_issue = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = LibraryCard
        fields = '__all__'
        read_only_fields = ['issued_by', 'created_at', 'updated_at', 'current_books_issued',
                           'total_fine', 'fine_paid']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"
    
    def get_pending_fine(self, obj):
        return float(obj.get_pending_fine())
    
    def get_is_card_valid(self, obj):
        return obj.is_valid()
    
    def get_can_issue(self, obj):
        return obj.can_issue_book()
    
    def get_issued_by_name(self, obj):
        if obj.issued_by:
            return f"{obj.issued_by.first_name} {obj.issued_by.last_name}"
        return None
    
    def validate_card_number(self, value):
        # Check uniqueness
        if self.instance is None:  # Creating new card
            if LibraryCard.objects.filter(card_number=value).exists():
                raise serializers.ValidationError("Card number already exists")
        return value
    
    def validate(self, data):
        # Validate expiry date
        expiry_date = data.get('expiry_date')
        if expiry_date and expiry_date < timezone.now().date():
            raise serializers.ValidationError("Expiry date cannot be in the past")
        
        return data


class BookIssueSerializer(serializers.ModelSerializer):
    """Serializer for BookIssue model"""
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author', read_only=True)
    student_name = serializers.SerializerMethodField()
    student_erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    card_number = serializers.CharField(source='library_card.card_number', read_only=True)
    issued_by_name = serializers.SerializerMethodField()
    returned_to_name = serializers.SerializerMethodField()
    is_book_overdue = serializers.SerializerMethodField()
    overdue_days = serializers.SerializerMethodField()
    
    class Meta:
        model = BookIssue
        fields = '__all__'
        read_only_fields = ['issued_by', 'returned_to', 'return_date', 'fine_amount',
                           'reminder_sent', 'reminder_sent_date', 'created_at', 'updated_at']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"
    
    def get_issued_by_name(self, obj):
        if obj.issued_by:
            return f"{obj.issued_by.first_name} {obj.issued_by.last_name}"
        return None
    
    def get_returned_to_name(self, obj):
        if obj.returned_to:
            return f"{obj.returned_to.first_name} {obj.returned_to.last_name}"
        return None
    
    def get_is_book_overdue(self, obj):
        return obj.is_overdue()
    
    def get_overdue_days(self, obj):
        return obj.days_overdue()
    
    def validate(self, data):
        book = data.get('book')
        library_card = data.get('library_card')
        student = data.get('student')
        
        # Check if book is available
        if book and not book.is_available():
            raise serializers.ValidationError("Book is not available for issue")
        
        # Check if library card is valid
        if library_card and not library_card.can_issue_book():
            if library_card.get_pending_fine() > 0:
                raise serializers.ValidationError(
                    f"Cannot issue book. Pending fine: ₹{library_card.get_pending_fine()}"
                )
            elif library_card.current_books_issued >= library_card.max_books_allowed:
                raise serializers.ValidationError(
                    f"Cannot issue book. Maximum limit ({library_card.max_books_allowed}) reached"
                )
            else:
                raise serializers.ValidationError("Library card is not valid")
        
        # Ensure student matches library card
        if library_card and student and library_card.student != student:
            raise serializers.ValidationError("Student does not match library card")
        
        return data


class BookIssueCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating book issue"""
    
    class Meta:
        model = BookIssue
        fields = ['book', 'library_card', 'student', 'days_allowed', 'remarks']
    
    def validate(self, data):
        book = data.get('book')
        library_card = data.get('library_card')
        student = data.get('student')
        
        # Check if book is available
        if not book.is_available():
            raise serializers.ValidationError({
                'book': "Book is not available for issue"
            })
        
        # Check if library card is valid
        if not library_card.can_issue_book():
            if library_card.get_pending_fine() > 0:
                raise serializers.ValidationError({
                    'library_card': f"Cannot issue book. Pending fine: ₹{library_card.get_pending_fine()}"
                })
            elif library_card.current_books_issued >= library_card.max_books_allowed:
                raise serializers.ValidationError({
                    'library_card': f"Cannot issue book. Maximum limit ({library_card.max_books_allowed}) reached"
                })
            else:
                raise serializers.ValidationError({
                    'library_card': "Library card is not valid"
                })
        
        # Ensure student matches library card
        if library_card.student != student:
            raise serializers.ValidationError({
                'student': "Student does not match library card"
            })
        
        return data
    
    def create(self, validated_data):
        book = validated_data['book']
        library_card = validated_data['library_card']
        
        # Create book issue
        book_issue = BookIssue.objects.create(**validated_data)
        
        # Update book availability
        book.available_copies -= 1
        book.update_availability()
        
        # Update library card
        library_card.current_books_issued += 1
        library_card.save()
        
        return book_issue


class FinePaymentSerializer(serializers.ModelSerializer):
    """Serializer for FinePayment model"""
    card_number = serializers.CharField(source='library_card.card_number', read_only=True)
    student_name = serializers.SerializerMethodField()
    book_title = serializers.SerializerMethodField()
    received_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = FinePayment
        fields = '__all__'
        read_only_fields = ['received_by', 'payment_date']
    
    def get_student_name(self, obj):
        return f"{obj.library_card.student.first_name} {obj.library_card.student.last_name}"
    
    def get_book_title(self, obj):
        if obj.book_issue:
            return obj.book_issue.book.title
        return None
    
    def get_received_by_name(self, obj):
        if obj.received_by:
            return f"{obj.received_by.first_name} {obj.received_by.last_name}"
        return None
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero")
        return value


class BookReservationSerializer(serializers.ModelSerializer):
    """Serializer for BookReservation model"""
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author', read_only=True)
    student_name = serializers.SerializerMethodField()
    card_number = serializers.CharField(source='library_card.card_number', read_only=True)
    
    class Meta:
        model = BookReservation
        fields = '__all__'
        read_only_fields = ['reservation_date', 'fulfilled_date']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"
    
    def validate(self, data):
        library_card = data.get('library_card')
        student = data.get('student')
        
        # Ensure student matches library card
        if library_card and student and library_card.student != student:
            raise serializers.ValidationError("Student does not match library card")
        
        # Check if library card is valid
        if library_card and not library_card.is_valid():
            raise serializers.ValidationError("Library card is not valid")
        
        return data


class StudentBooksSerializer(serializers.Serializer):
    """Serializer for student's issued books summary"""
    currently_issued = BookIssueSerializer(many=True, read_only=True)
    overdue_books = BookIssueSerializer(many=True, read_only=True)
    history = BookIssueSerializer(many=True, read_only=True)
    total_books_issued = serializers.IntegerField(read_only=True)
    total_fine = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    pending_fine = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)


class LibraryStatisticsSerializer(serializers.Serializer):
    """Serializer for library statistics"""
    total_books = serializers.IntegerField()
    available_books = serializers.IntegerField()
    issued_books = serializers.IntegerField()
    overdue_books = serializers.IntegerField()
    total_students = serializers.IntegerField()
    active_cards = serializers.IntegerField()
    total_fines_collected = serializers.DecimalField(max_digits=10, decimal_places=2)
    pending_fines = serializers.DecimalField(max_digits=10, decimal_places=2)

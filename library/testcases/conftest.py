"""
Pytest configuration and fixtures for library tests
"""

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from library.models import Book, LibraryCard, BookIssue, FinePayment
from students.models import Student

User = get_user_model()


@pytest.fixture
def staff_user(db):
    """Create a staff user"""
    user = User.objects.create_user(
        erp_id='STAFF001',
        email='staff@test.com',
        password='testpass123',
        user_role='staff',
        first_name='Staff',
        last_name='User'
    )
    return user


@pytest.fixture
def student_user(db):
    """Create a student user"""
    user = User.objects.create_user(
        erp_id='STU001',
        email='student@test.com',
        password='testpass123',
        user_role='student',
        first_name='Test',
        last_name='Student'
    )
    return user


@pytest.fixture
def student_profile(student_user):
    """Create a student profile"""
    student = Student.objects.create(
        user=student_user,
        first_name='Test',
        last_name='Student',
        date_of_birth='2000-01-01',
        gender='male',
        address='123 Test Street',
        city='Test City',
        state='Test State',
        pincode='123456',
        entrance_exam_passed=True,
        video_interview_passed=True,
        counseling_passed=True
    )
    return student


@pytest.fixture
def book(staff_user):
    """Create a test book"""
    book = Book.objects.create(
        isbn='9781234567890',
        title='Test Book',
        author='Test Author',
        publisher='Test Publisher',
        publication_year=2024,
        category='Computer Science',
        subject='Programming',
        shelf_location='A-01',
        total_copies=5,
        available_copies=5,
        added_by=staff_user
    )
    return book


@pytest.fixture
def library_card(student_profile, staff_user):
    """Create a library card"""
    card = LibraryCard.objects.create(
        card_number='LIB-2025-123456',
        student=student_profile,
        status='active',
        expiry_date=timezone.now().date() + timedelta(days=365),
        max_books_allowed=5,
        issued_by=staff_user
    )
    return card


@pytest.fixture
def book_issue(book, library_card, student_profile, staff_user):
    """Create a book issue"""
    issue = BookIssue.objects.create(
        book=book,
        library_card=library_card,
        student=student_profile,
        due_date=timezone.now().date() + timedelta(days=14),
        days_allowed=14,
        issued_by=staff_user
    )
    # Update book and card
    book.available_copies -= 1
    book.save()
    library_card.current_books_issued += 1
    library_card.save()
    return issue


@pytest.fixture
def api_client():
    """Create API client"""
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def authenticated_staff_client(api_client, staff_user):
    """Create authenticated staff client"""
    api_client.force_authenticate(user=staff_user)
    return api_client


@pytest.fixture
def authenticated_student_client(api_client, student_user):
    """Create authenticated student client"""
    api_client.force_authenticate(user=student_user)
    return api_client

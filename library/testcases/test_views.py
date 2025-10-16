"""
Test cases for library views/API endpoints
"""

import pytest
from django.urls import reverse
from rest_framework import status
from django.utils import timezone
from datetime import timedelta


@pytest.mark.django_db
class TestBookViewSet:
    """Test Book API endpoints"""
    
    def test_list_books_authenticated(self, authenticated_student_client, book):
        """Test listing books as authenticated user"""
        url = '/api/library/books/'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
    
    def test_create_book_as_staff(self, authenticated_staff_client):
        """Test creating book as staff"""
        url = '/api/library/books/'
        data = {
            'isbn': '9780987654321',
            'title': 'New Test Book',
            'author': 'New Author',
            'publisher': 'Test Publisher',
            'publication_year': 2024,
            'category': 'Science',
            'shelf_location': 'B-01',
            'total_copies': 3,
            'available_copies': 3
        }
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Test Book'
    
    def test_create_book_as_student_forbidden(self, authenticated_student_client):
        """Test creating book as student should be forbidden"""
        url = '/api/library/books/'
        data = {
            'isbn': '9780987654321',
            'title': 'New Test Book',
            'author': 'New Author',
            'category': 'Science'
        }
        response = authenticated_student_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_search_books(self, authenticated_student_client, book):
        """Test searching books"""
        url = '/api/library/books/search/?query=Test'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] >= 1
    
    def test_get_available_books(self, authenticated_student_client, book):
        """Test getting available books"""
        url = '/api/library/books/available/'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] >= 1
    
    def test_get_book_categories(self, authenticated_student_client, book):
        """Test getting book categories"""
        url = '/api/library/books/categories/'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'Computer Science' in response.data['categories']


@pytest.mark.django_db
class TestLibraryCardViewSet:
    """Test Library Card API endpoints"""
    
    def test_create_library_card(self, authenticated_staff_client, student_profile):
        """Test creating library card"""
        url = '/api/library/cards/'
        data = {
            'student': student_profile.id,
            'expiry_date': (timezone.now().date() + timedelta(days=365)).isoformat(),
            'max_books_allowed': 5
        }
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'card_number' in response.data
    
    def test_get_my_card_as_student(self, authenticated_student_client, library_card):
        """Test student getting their own card"""
        url = '/api/library/cards/my_card/'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['card_number'] == library_card.card_number
    
    def test_suspend_library_card(self, authenticated_staff_client, library_card):
        """Test suspending library card"""
        url = f'/api/library/cards/{library_card.id}/suspend/'
        data = {'reason': 'Test suspension'}
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'suspended'
    
    def test_activate_library_card(self, authenticated_staff_client, library_card):
        """Test activating library card"""
        library_card.status = 'suspended'
        library_card.save()
        
        url = f'/api/library/cards/{library_card.id}/activate/'
        response = authenticated_staff_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'active'


@pytest.mark.django_db
class TestBookIssueViewSet:
    """Test Book Issue API endpoints"""
    
    def test_issue_book(self, authenticated_staff_client, book, library_card, student_profile):
        """Test issuing book to student"""
        url = '/api/library/issues/'
        data = {
            'book': book.id,
            'library_card': library_card.id,
            'student': student_profile.id,
            'days_allowed': 14
        }
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'issued'
    
    def test_issue_book_unavailable(self, authenticated_staff_client, book, library_card, student_profile):
        """Test issuing unavailable book should fail"""
        book.available_copies = 0
        book.status = 'issued'
        book.save()
        
        url = '/api/library/issues/'
        data = {
            'book': book.id,
            'library_card': library_card.id,
            'student': student_profile.id,
            'days_allowed': 14
        }
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_return_book(self, authenticated_staff_client, book_issue):
        """Test returning book"""
        url = f'/api/library/issues/{book_issue.id}/return_book/'
        response = authenticated_staff_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] in ['returned', 'overdue']
    
    def test_get_overdue_books(self, authenticated_staff_client, book_issue):
        """Test getting overdue books"""
        # Make book overdue
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        
        url = '/api/library/issues/overdue/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] >= 1
    
    def test_get_my_books_as_student(self, authenticated_student_client, book_issue):
        """Test student getting their issued books"""
        url = '/api/library/issues/my_books/'
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'currently_issued' in response.data
        assert 'overdue_books' in response.data
        assert 'history' in response.data
    
    def test_calculate_fine(self, authenticated_staff_client, book_issue):
        """Test calculating fine for book issue"""
        # Make book overdue
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        
        url = f'/api/library/issues/{book_issue.id}/calculate_fine/'
        response = authenticated_staff_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['fine_amount'] > 0
        assert response.data['days_overdue'] == 5


@pytest.mark.django_db
class TestFinePaymentViewSet:
    """Test Fine Payment API endpoints"""
    
    def test_record_fine_payment(self, authenticated_staff_client, library_card):
        """Test recording fine payment"""
        library_card.total_fine = 100
        library_card.save()
        
        url = '/api/library/fines/'
        data = {
            'library_card': library_card.id,
            'amount': 50,
            'payment_method': 'cash'
        }
        response = authenticated_staff_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['amount'] == '50.00'
    
    def test_get_pending_fines(self, authenticated_staff_client, library_card):
        """Test getting pending fines"""
        library_card.total_fine = 100
        library_card.fine_paid = 30
        library_card.save()
        
        url = '/api/library/fines/pending/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] >= 1


@pytest.mark.django_db
class TestLibraryStatisticsViewSet:
    """Test Library Statistics API endpoints"""
    
    def test_get_library_statistics(self, authenticated_staff_client, book, library_card, book_issue):
        """Test getting library statistics"""
        url = '/api/library/statistics/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_books' in response.data
        assert 'available_books' in response.data
        assert 'issued_books' in response.data
        assert 'total_students' in response.data
    
    def test_get_popular_books(self, authenticated_staff_client, book_issue):
        """Test getting popular books"""
        url = '/api/library/statistics/popular_books/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
    
    def test_get_overdue_report(self, authenticated_staff_client, book_issue):
        """Test getting overdue report"""
        # Make book overdue
        book_issue.due_date = timezone.now().date() - timedelta(days=5)
        book_issue.save()
        
        url = '/api/library/statistics/overdue_report/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['total_overdue'] >= 1
        assert response.data['total_fine'] > 0


@pytest.mark.django_db
class TestPermissions:
    """Test API permissions"""
    
    def test_unauthenticated_access_denied(self, api_client):
        """Test unauthenticated access is denied"""
        url = '/api/library/books/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_student_cannot_create_book(self, authenticated_student_client):
        """Test student cannot create book"""
        url = '/api/library/books/'
        data = {'isbn': '9780987654321', 'title': 'Test'}
        response = authenticated_student_client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_student_cannot_issue_book(self, authenticated_student_client, book, library_card, student_profile):
        """Test student cannot issue book"""
        url = '/api/library/issues/'
        data = {
            'book': book.id,
            'library_card': library_card.id,
            'student': student_profile.id
        }
        response = authenticated_student_client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

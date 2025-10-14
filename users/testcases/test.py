"""
Comprehensive test cases for users app using pytest.
Tests all endpoints and functionality in users/views.py
"""

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from datetime import timedelta
from users.utils import generate_otp

User = get_user_model()


@pytest.fixture
def api_client():
    """Fixture to provide API client for testing"""
    return APIClient()


@pytest.fixture
def create_user(db):
    """Fixture to create a test user"""
    counter = {'value': 0}
    
    def make_user(**kwargs):
        counter['value'] += 1
        defaults = {
            'email': f'test{counter["value"]}@example.com',
            'password': 'testpass123',
            'username': f'testuser{counter["value"]}',
            'user_role': 'student',
        }
        defaults.update(kwargs)
        password = defaults.pop('password')
        user = User.objects.create(**defaults)
        user.set_password(password)
        user.save()
        return user
    return make_user


@pytest.fixture
def admin_user(create_user):
    """Fixture to create an admin user"""
    return create_user(
        email='admin@example.com',
        username='admin',
        user_role='admin',
        is_staff=True
    )


@pytest.fixture
def authenticated_client(api_client, create_user):
    """Fixture to provide authenticated API client"""
    user = create_user(email='auth_user@example.com', username='auth_user')
    response = api_client.post('/users/login/', {
        'email': 'auth_user@example.com',
        'password': 'testpass123'
    })
    token = response.data['tokens']['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    return api_client, user


@pytest.fixture
def admin_client(api_client, admin_user):
    """Fixture to provide admin authenticated API client"""
    response = api_client.post('/users/login/', {
        'email': 'admin@example.com',
        'password': 'testpass123'
    })
    token = response.data['tokens']['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    return api_client, admin_user


# ============================================================================
# Registration Tests
# ============================================================================

@pytest.mark.django_db
class TestRegisterView:
    """Test cases for user registration endpoint"""

    def test_register_success(self, api_client):
        """Test successful user registration"""
        data = {
            'email': 'newuser@example.com',
            'password': 'newpass123',
            'username': 'newuser',
            'user_role': 'student'
        }
        response = api_client.post('/users/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'tokens' in response.data
        assert 'access' in response.data['tokens']
        assert 'refresh' in response.data['tokens']
        assert response.data['user']['email'] == 'newuser@example.com'
        assert 'otp_sent' in response.data

    def test_register_duplicate_email(self, api_client, create_user):
        """Test registration with duplicate email"""
        create_user(email='existing@example.com')
        
        data = {
            'email': 'existing@example.com',
            'password': 'pass123',
            'username': 'newuser'
        }
        response = api_client.post('/users/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_missing_required_fields(self, api_client):
        """Test registration without required fields"""
        # Missing email
        data = {'password': 'pass123', 'username': 'newuser'}
        response = api_client.post('/users/register/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # Missing password
        data = {'email': 'test@example.com', 'username': 'newuser'}
        response = api_client.post('/users/register/', data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST



# ============================================================================
# Login Tests
# ============================================================================

@pytest.mark.django_db
class TestLoginView:
    """Test cases for user login endpoint"""

    def test_login_success(self, api_client, create_user):
        """Test successful login"""
        create_user(email='login@example.com', password='loginpass123')
        
        data = {
            'email': 'login@example.com',
            'password': 'loginpass123'
        }
        response = api_client.post('/users/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'tokens' in response.data
        assert 'access' in response.data['tokens']
        assert 'refresh' in response.data['tokens']
        assert response.data['user']['email'] == 'login@example.com'

    def test_login_failures(self, api_client, create_user):
        """Test various login failure scenarios"""
        create_user(email='user@example.com', password='correctpass')
        
        # Wrong password
        data = {'email': 'user@example.com', 'password': 'wrongpass'}
        response = api_client.post('/users/login/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Non-existent user
        data = {'email': 'nonexistent@example.com', 'password': 'pass123'}
        response = api_client.post('/users/login/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Missing credentials
        response = api_client.post('/users/login/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_login_inactive_user(self, api_client, create_user):
        """Test login with inactive account"""
        user = create_user(email='inactive@example.com')
        user.is_active = False
        user.save()
        
        data = {
            'email': 'inactive@example.com',
            'password': 'testpass123'
        }
        response = api_client.post('/users/login/', data)
        
        # Django authenticate returns None for inactive users, resulting in 401
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]


# ============================================================================
# OTP Verification Tests
# ============================================================================

@pytest.mark.django_db
class TestVerifyOTPView:
    """Test cases for OTP verification endpoint"""

    def test_verify_otp_success(self, api_client, create_user):
        """Test successful OTP verification"""
        user = create_user(email='otp@example.com')
        otp = generate_otp()
        user.otp = otp
        user.otp_created_at = timezone.now()
        user.save()
        
        data = {
            'email': 'otp@example.com',
            'otp': otp
        }
        response = api_client.post('/users/verify-otp/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email_verified'] is True
        
        # Verify user is marked as verified
        user.refresh_from_db()
        assert user.is_email_verified is True
        assert user.otp is None

    def test_verify_otp_failures(self, api_client, create_user):
        """Test various OTP verification failure scenarios"""
        # Invalid OTP
        user = create_user(email='otp@example.com')
        user.otp = '123456'
        user.otp_created_at = timezone.now()
        user.save()
        
        data = {'email': 'otp@example.com', 'otp': '654321'}
        response = api_client.post('/users/verify-otp/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Expired OTP
        user.otp_created_at = timezone.now() - timedelta(minutes=15)
        user.save()
        data = {'email': 'otp@example.com', 'otp': '123456'}
        response = api_client.post('/users/verify-otp/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Missing fields
        response = api_client.post('/users/verify-otp/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # User not found
        data = {'email': 'nonexistent@example.com', 'otp': '123456'}
        response = api_client.post('/users/verify-otp/', data)
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Password Reset Tests
# ============================================================================

@pytest.mark.django_db
class TestForgetPasswordView:
    """Test cases for forget password endpoint"""

    def test_forget_password_success(self, api_client, create_user):
        """Test successful password reset request"""
        create_user(email='reset@example.com')
        
        data = {'email': 'reset@example.com'}
        response = api_client.post('/users/forget-password/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'OTP sent' in response.data['message']

    def test_forget_password_failures(self, api_client):
        """Test password reset failure scenarios"""
        # User not found
        data = {'email': 'nonexistent@example.com'}
        response = api_client.post('/users/forget-password/', data)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Missing email
        response = api_client.post('/users/forget-password/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestResetPasswordView:
    """Test cases for reset password endpoint"""

    def test_reset_password_success(self, api_client, create_user):
        """Test successful password reset"""
        user = create_user(email='reset@example.com', password='oldpass123')
        otp = generate_otp()
        user.otp = otp
        user.otp_created_at = timezone.now()
        user.save()
        
        data = {
            'email': 'reset@example.com',
            'otp': otp,
            'new_password': 'newpass123'
        }
        response = api_client.post('/users/reset-password/', data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify password was changed
        user.refresh_from_db()
        assert user.check_password('newpass123')
        assert user.otp is None

    def test_reset_password_failures(self, api_client, create_user):
        """Test password reset failure scenarios"""
        user = create_user(email='reset@example.com')
        user.otp = '123456'
        user.otp_created_at = timezone.now()
        user.save()
        
        # Invalid OTP
        data = {'email': 'reset@example.com', 'otp': '654321', 'new_password': 'newpass123'}
        response = api_client.post('/users/reset-password/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Expired OTP
        user.otp_created_at = timezone.now() - timedelta(minutes=15)
        user.save()
        data = {'email': 'reset@example.com', 'otp': '123456', 'new_password': 'newpass123'}
        response = api_client.post('/users/reset-password/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Missing fields
        response = api_client.post('/users/reset-password/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================================
# Token Refresh Tests
# ============================================================================

@pytest.mark.django_db
class TestRefreshTokenView:
    """Test cases for token refresh endpoint"""

    def test_refresh_token_success(self, api_client, create_user):
        """Test successful token refresh"""
        user = create_user(email='refresh_test@example.com', username='refresh_user')
        login_response = api_client.post('/users/login/', {
            'email': 'refresh_test@example.com',
            'password': 'testpass123'
        })
        refresh_token = login_response.data['tokens']['refresh']
        
        data = {'refresh': refresh_token}
        response = api_client.post('/users/token/refresh/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data

    def test_refresh_token_failures(self, api_client):
        """Test token refresh failure scenarios"""
        # Invalid token
        data = {'refresh': 'invalid.token.here'}
        response = api_client.post('/users/token/refresh/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Missing token
        response = api_client.post('/users/token/refresh/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================================
# Logout Tests
# ============================================================================

@pytest.mark.django_db
class TestLogoutView:
    """Test cases for logout endpoint"""

    def test_logout_success(self, authenticated_client):
        """Test successful logout"""
        client, user = authenticated_client
        
        # Get refresh token
        login_response = client.post('/users/login/', {
            'email': user.email,
            'password': 'testpass123'
        })
        refresh_token = login_response.data['tokens']['refresh']
        
        data = {'refresh': refresh_token}
        response = client.post('/users/logout/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'Logout successful' in response.data['message']

    def test_logout_missing_token(self, authenticated_client):
        """Test logout without refresh token"""
        client, user = authenticated_client
        response = client.post('/users/logout/', {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================================
# Update User Tests
# ============================================================================

@pytest.mark.django_db
class TestUpdateUserView:
    """Test cases for update user endpoint"""

    def test_update_user_success(self, authenticated_client):
        """Test successful user profile update"""
        client, user = authenticated_client
        
        data = {
            'username': 'updated_username',
            'phone_number': '9876543210'
        }
        response = client.put('/users/update/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['user']['username'] == 'updated_username'
        assert response.data['user']['phone_number'] == '9876543210'

    def test_update_user_role_restrictions(self, authenticated_client):
        """Test role change restrictions"""
        # Student trying to change role (should fail)
        client, user = authenticated_client
        data = {'user_role': 'admin'}
        response = client.put('/users/update/', data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_user_without_auth(self, api_client):
        """Test update without authentication"""
        data = {'username': 'newname'}
        response = api_client.put('/users/update/', data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Delete User Tests
# ============================================================================

@pytest.mark.django_db
class TestDeleteUserView:
    """Test cases for delete user endpoint"""

    def test_delete_user_success(self, authenticated_client):
        """Test successful user deletion (soft delete)"""
        client, user = authenticated_client
        
        response = client.delete('/users/delete/')
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify user is deactivated
        user.refresh_from_db()
        assert user.is_active is False

    def test_delete_user_without_auth(self, api_client):
        """Test delete without authentication"""
        response = api_client.delete('/users/delete/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get All Users Tests
# ============================================================================

@pytest.mark.django_db
class TestGetAllUsersView:
    """Test cases for get all users endpoint"""

    def test_get_all_users_as_admin(self, admin_client, create_user):
        """Test admin getting all users"""
        client, admin = admin_client
        
        # Create some users
        create_user(email='student1@example.com', user_role='student')
        create_user(email='student2@example.com', user_role='student')
        create_user(email='staff1@example.com', user_role='staff')
        
        response = client.get('/users/all/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'users' in response.data
        assert response.data['count'] >= 4  # 3 created + admin

    def test_get_users_filtered_by_role(self, admin_client, create_user):
        """Test getting users filtered by role"""
        client, admin = admin_client
        
        create_user(email='student1@example.com', user_role='student')
        create_user(email='student2@example.com', user_role='student')
        create_user(email='staff1@example.com', user_role='staff')
        
        response = client.get('/users/all/?role=student')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 2
        for user in response.data['users']:
            assert user['user_role'] == 'student'

    # def test_get_users_access_control(self, api_client, create_user, admin_client):
    #     """Test access control for get all users endpoint"""
    #     # Create a non-admin user and authenticate
    #     student_user = create_user(email='student_access@example.com', username='student_access', user_role='student')
    #     login_response = api_client.post('/users/login/', {
    #         'email': 'student_access@example.com',
    #         'password': 'testpass123'
    #     })
    #     token = login_response.data['tokens']['access']
    #     api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
    #     # Non-admin user should get 403
    #     response = api_client.get('/users/all/')
    #     assert response.status_code == status.HTTP_403_FORBIDDEN
        
    #     # Invalid role filter
    #     admin_cli, admin = admin_client
    #     response = admin_cli.get('/users/all/?role=invalid_role')
    #     assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================================
# Integration Tests
# ============================================================================

@pytest.mark.django_db
class TestIntegrationFlows:
    """Integration tests for complete user flows"""

    def test_complete_registration_flow(self, api_client):
        """Test complete registration and verification flow"""
        # 1. Register
        register_data = {
            'email': 'integration@example.com',
            'password': 'pass123',
            'username': 'integration_user'
        }
        register_response = api_client.post('/users/register/', register_data)
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # 2. Get OTP from user
        user = User.objects.get(email='integration@example.com')
        otp = user.otp
        
        # 3. Verify OTP
        verify_data = {
            'email': 'integration@example.com',
            'otp': otp
        }
        verify_response = api_client.post('/users/verify-otp/', verify_data)
        assert verify_response.status_code == status.HTTP_200_OK
        
        # 4. Login
        login_data = {
            'email': 'integration@example.com',
            'password': 'pass123'
        }
        login_response = api_client.post('/users/login/', login_data)
        assert login_response.status_code == status.HTTP_200_OK


    def test_user_crud_operations(self, api_client, create_user):
        """Test complete CRUD operations"""
        # 1. Create (Register)
        register_data = {
            'email': 'crud@example.com',
            'password': 'pass123',
            'username': 'crud_user'
        }
        register_response = api_client.post('/users/register/', register_data)
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # 2. Read (Login to get tokens)
        login_data = {
            'email': 'crud@example.com',
            'password': 'pass123'
        }
        login_response = api_client.post('/users/login/', login_data)
        token = login_response.data['tokens']['access']
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # 3. Update
        update_data = {'username': 'updated_crud_user'}
        update_response = api_client.put('/users/update/', update_data)
        assert update_response.status_code == status.HTTP_200_OK
        assert update_response.data['user']['username'] == 'updated_crud_user'
        
        # 4. Delete
        delete_response = api_client.delete('/users/delete/')
        assert delete_response.status_code == status.HTTP_200_OK
        
        # Verify user is deactivated
        user = User.objects.get(email='crud@example.com')
        assert user.is_active is False

"""
Custom decorators for user authentication and authorization checks.
"""

from functools import wraps
from rest_framework.response import Response
from rest_framework import status
from users.models import CustomUser


def user_must_be_authenticated(view_func):
    """
    Decorator to ensure user is authenticated before accessing the view.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required. Please login first."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return view_func(self, request, *args, **kwargs)
    return wrapper


def user_must_not_be_authenticated(view_func):
    """
    Decorator to ensure user is NOT authenticated (for registration/login).
    Prevents already logged-in users from registering again.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if request.user and request.user.is_authenticated:
            return Response(
                {"error": "You are already logged in. Please logout first."},
                status=status.HTTP_400_BAD_REQUEST
            )
        return view_func(self, request, *args, **kwargs)
    return wrapper


def user_must_be_admin(view_func):
    """
    Decorator to ensure user has admin role.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if request.user.user_role != 'admin':
            return Response(
                {"error": "Admin access required"},
                status=status.HTTP_403_FORBIDDEN
            )
        return view_func(self, request, *args, **kwargs)
    return wrapper


def user_must_be_staff_or_admin(view_func):
    """
    Decorator to ensure user has staff or admin role.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if request.user.user_role not in ['staff', 'admin']:
            return Response(
                {"error": "Staff or Admin access required"},
                status=status.HTTP_403_FORBIDDEN
            )
        return view_func(self, request, *args, **kwargs)
    return wrapper


def email_must_be_verified(view_func):
    """
    Decorator to ensure user's email is verified.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not request.user.is_email_verified:
            return Response(
                {"error": "Email verification required. Please verify your email first."},
                status=status.HTTP_403_FORBIDDEN
            )
        return view_func(self, request, *args, **kwargs)
    return wrapper


def check_user_exists(view_func):
    """
    Decorator to check if user exists based on email in request data.
    Adds user object to request if found.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        email = request.data.get('email')
        if not email:
            return Response(
                {"error": "Email is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = CustomUser.objects.get(email=email)
            request.user_obj = user  # Attach user to request
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "User with this email does not exist"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return view_func(self, request, *args, **kwargs)
    return wrapper


def check_user_not_exists(view_func):
    """
    Decorator to ensure user with given email doesn't already exist.
    Used for registration to prevent duplicate accounts.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        email = request.data.get('email')
        if not email:
            return Response(
                {"error": "Email is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if CustomUser.objects.filter(email=email).exists():
            return Response(
                {"error": "User with this email already exists"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return view_func(self, request, *args, **kwargs)
    return wrapper


def user_can_modify_profile(view_func):
    """
    Decorator to check if user can modify a profile.
    Users can modify their own profile, admins can modify any profile.
    """
    @wraps(view_func)
    def wrapper(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Get target user ID from URL or request data
        target_user_id = kwargs.get('user_id') or request.data.get('user_id')
        
        # If no specific user ID, assume user is modifying their own profile
        if not target_user_id:
            return view_func(self, request, *args, **kwargs)
        
        # Admin can modify any profile
        if request.user.user_role == 'admin':
            return view_func(self, request, *args, **kwargs)
        
        # User can only modify their own profile
        if str(request.user.id) != str(target_user_id):
            return Response(
                {"error": "You can only modify your own profile"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return view_func(self, request, *args, **kwargs)
    return wrapper

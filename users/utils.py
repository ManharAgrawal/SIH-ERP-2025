"""
Utility functions and Swagger schema definitions for the users app.
This module contains reusable components for API documentation and token management.
"""

import random
import string
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from drf_yasg import openapi
from rest_framework_simplejwt.tokens import RefreshToken


# ============================================================================
# OTP Generation and Email Sending
# ============================================================================

def generate_otp(length=6):
    """
    Generate a random OTP of specified length.
    
    Args:
        length (int): Length of OTP (default: 6)
        
    Returns:
        str: Random OTP string
    """
    return ''.join(random.choices(string.digits, k=length))


def send_otp_email(user_email, otp, admin_email=None):
    """
    Send OTP to user's email address.
    
    Args:
        user_email (str): Recipient email address
        otp (str): OTP to send
        admin_email (str): Optional admin/faculty email to use as sender
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    subject = 'Your OTP for Email Verification - ERP System'
    message = f"""
    Hello,
    
    Your OTP for email verification is: {otp}
    
    This OTP is valid for 10 minutes.
    Please do not share this OTP with anyone.
    
    If you did not request this OTP, please ignore this email.
    
    Best regards,
    ERP System Team
    """
    
    # Use admin email if provided, otherwise use default
    from_email = admin_email or settings.DEFAULT_FROM_EMAIL
    
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=[user_email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def send_password_reset_email(user_email, reset_token, admin_email=None):
    """
    Send password reset link to user's email.
    
    Args:
        user_email (str): Recipient email address
        reset_token (str): Password reset token
        admin_email (str): Optional admin/faculty email to use as sender
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    subject = 'Password Reset Request - ERP System'
    message = f"""
    Hello,
    
    You have requested to reset your password.
    Your password reset OTP is: {reset_token}
    
    This OTP is valid for 10 minutes.
    
    If you did not request this, please ignore this email.
    
    Best regards,
    ERP System Team
    """
    
    from_email = admin_email or settings.DEFAULT_FROM_EMAIL
    
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=[user_email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


# ============================================================================
# JWT Token Generation
# ============================================================================

def get_tokens_for_user(user):
    """
    Generate JWT access and refresh tokens for a user.
    
    Args:
        user: CustomUser instance
        
    Returns:
        dict: Contains 'access' and 'refresh' tokens
    """
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


# ============================================================================
# Swagger Schema Definitions - Request Bodies
# ============================================================================

# User Registration Request Schema
REGISTER_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['email', 'password'],
    properties={
        'email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='User email address (used for login)'
        ),
        'password': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_PASSWORD,
            description='User password (min 8 characters recommended)'
        ),
        'username': openapi.Schema(
            type=openapi.TYPE_STRING,
            description='Username (optional)'
        ),
        'phone_number': openapi.Schema(
            type=openapi.TYPE_STRING,
            description='Phone number (optional)'
        ),
        'user_role': openapi.Schema(
            type=openapi.TYPE_STRING,
            enum=['student', 'staff', 'admin'],
            description='User role (default: student)'
        ),
    },
    example={
        "email": "student@example.com",
        "password": "securepass123",
        "username": "john_doe",
        "phone_number": "1234567890",
        "user_role": "student"
    }
)

# User Login Request Schema
LOGIN_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['email', 'password'],
    properties={
        'email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='User email address'
        ),
        'password': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_PASSWORD,
            description='User password'
        ),
    },
    example={
        "email": "student@example.com",
        "password": "securepass123"
    }
)


# ============================================================================
# Swagger Schema Definitions - Responses
# ============================================================================

# Success Response Schemas
REGISTER_SUCCESS_RESPONSE = openapi.Response(
    description="User registered successfully",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'message': openapi.Schema(type=openapi.TYPE_STRING),
            'user': openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'id': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'email': openapi.Schema(type=openapi.TYPE_STRING),
                    'username': openapi.Schema(type=openapi.TYPE_STRING),
                    'phone_number': openapi.Schema(type=openapi.TYPE_STRING),
                    'user_role': openapi.Schema(type=openapi.TYPE_STRING),
                }
            ),
            'tokens': openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'access': openapi.Schema(type=openapi.TYPE_STRING, description='JWT Access Token'),
                    'refresh': openapi.Schema(type=openapi.TYPE_STRING, description='JWT Refresh Token'),
                }
            ),
        }
    ),
    examples={
        "application/json": {
            "message": "Registration successful",
            "user": {
                "id": 1,
                "email": "student@example.com",
                "username": "john_doe",
                "phone_number": "1234567890",
                "user_role": "student"
            },
            "tokens": {
                "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
            }
        }
    }
)

LOGIN_SUCCESS_RESPONSE = openapi.Response(
    description="Login successful",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'message': openapi.Schema(type=openapi.TYPE_STRING),
            'tokens': openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'access': openapi.Schema(type=openapi.TYPE_STRING, description='JWT Access Token'),
                    'refresh': openapi.Schema(type=openapi.TYPE_STRING, description='JWT Refresh Token'),
                }
            ),
            'user': openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'id': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'email': openapi.Schema(type=openapi.TYPE_STRING),
                    'username': openapi.Schema(type=openapi.TYPE_STRING),
                    'user_role': openapi.Schema(type=openapi.TYPE_STRING),
                }
            ),
        }
    ),
    examples={
        "application/json": {
            "message": "Login successful",
            "tokens": {
                "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
            },
            "user": {
                "id": 1,
                "email": "student@example.com",
                "username": "john_doe",
                "user_role": "student"
            }
        }
    }
)

# Error Response Schemas
ERROR_400_RESPONSE = openapi.Response(
    description="Invalid input data",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'error': openapi.Schema(type=openapi.TYPE_STRING),
            'details': openapi.Schema(type=openapi.TYPE_OBJECT),
        }
    ),
    examples={
        "application/json": {
            "error": "Registration failed",
            "details": {
                "email": ["This field is required."],
                "password": ["This field is required."]
            }
        }
    }
)

ERROR_401_RESPONSE = openapi.Response(
    description="Invalid credentials",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'error': openapi.Schema(type=openapi.TYPE_STRING),
        }
    ),
    examples={
        "application/json": {
            "error": "Invalid email or password"
        }
    }
)

ERROR_403_RESPONSE = openapi.Response(
    description="Account disabled",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'error': openapi.Schema(type=openapi.TYPE_STRING),
        }
    ),
    examples={
        "application/json": {
            "error": "Account is disabled"
        }
    }
)


# Token Refresh Request Schema
REFRESH_TOKEN_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['refresh'],
    properties={
        'refresh': openapi.Schema(
            type=openapi.TYPE_STRING,
            description='Refresh token to generate new access token'
        ),
    },
    example={
        "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    }
)

# Token Refresh Success Response
REFRESH_TOKEN_SUCCESS_RESPONSE = openapi.Response(
    description="New access token generated successfully",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'access': openapi.Schema(type=openapi.TYPE_STRING, description='New JWT Access Token'),
        }
    ),
    examples={
        "application/json": {
            "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        }
    }
)


# ============================================================================
# Swagger Decorator Configurations
# ============================================================================

REGISTER_SWAGGER_CONFIG = {
    'operation_description': "Register a new user account and receive JWT access/refresh tokens",
    'operation_summary': "User Registration",
    'request_body': REGISTER_REQUEST_SCHEMA,
    'responses': {
        201: REGISTER_SUCCESS_RESPONSE,
        400: ERROR_400_RESPONSE,
    },
    'tags': ['Authentication']
}

LOGIN_SWAGGER_CONFIG = {
    'operation_description': "Login with email and password to receive JWT access/refresh tokens",
    'operation_summary': "User Login",
    'request_body': LOGIN_REQUEST_SCHEMA,
    'responses': {
        200: LOGIN_SUCCESS_RESPONSE,
        400: ERROR_400_RESPONSE,
        401: ERROR_401_RESPONSE,
        403: ERROR_403_RESPONSE,
    },
    'tags': ['Authentication']
}

REFRESH_TOKEN_SWAGGER_CONFIG = {
    'operation_description': "Use refresh token to get a new access token",
    'operation_summary': "Refresh Access Token",
    'request_body': REFRESH_TOKEN_REQUEST_SCHEMA,
    'responses': {
        200: REFRESH_TOKEN_SUCCESS_RESPONSE,
        401: ERROR_401_RESPONSE,
    },
    'tags': ['Authentication']
}

# ============================================================================
# OTP Verification Schemas
# ============================================================================

VERIFY_OTP_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['email', 'otp'],
    properties={
        'email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='User email address'
        ),
        'otp': openapi.Schema(
            type=openapi.TYPE_STRING,
            description='6-digit OTP received via email'
        ),
    },
    example={
        "email": "student@example.com",
        "otp": "123456"
    }
)

VERIFY_OTP_SUCCESS_RESPONSE = openapi.Response(
    description="OTP verified successfully",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'message': openapi.Schema(type=openapi.TYPE_STRING),
            'email_verified': openapi.Schema(type=openapi.TYPE_BOOLEAN),
        }
    ),
    examples={
        "application/json": {
            "message": "OTP verified successfully",
            "email_verified": True
        }
    }
)

VERIFY_OTP_SWAGGER_CONFIG = {
    'operation_description': "Verify OTP sent to user's email",
    'operation_summary': "Verify OTP",
    'request_body': VERIFY_OTP_REQUEST_SCHEMA,
    'responses': {
        200: VERIFY_OTP_SUCCESS_RESPONSE,
        400: ERROR_400_RESPONSE,
        401: ERROR_401_RESPONSE,
    },
    'tags': ['Authentication']
}

# ============================================================================
# Forget Password Schemas
# ============================================================================

FORGET_PASSWORD_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['email'],
    properties={
        'email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='User email address'
        ),
        'admin_email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='Optional admin/faculty email to send from'
        ),
    },
    example={
        "email": "student@example.com",
        "admin_email": "admin@college.com"
    }
)

RESET_PASSWORD_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=['email', 'otp', 'new_password'],
    properties={
        'email': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_EMAIL,
            description='User email address'
        ),
        'otp': openapi.Schema(
            type=openapi.TYPE_STRING,
            description='OTP received via email'
        ),
        'new_password': openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_PASSWORD,
            description='New password'
        ),
    },
    example={
        "email": "student@example.com",
        "otp": "123456",
        "new_password": "newSecurePass123"
    }
)

FORGET_PASSWORD_SWAGGER_CONFIG = {
    'operation_description': "Request password reset OTP via email",
    'operation_summary': "Forget Password - Request OTP",
    'request_body': FORGET_PASSWORD_REQUEST_SCHEMA,
    'responses': {
        200: openapi.Response(
            description="OTP sent successfully",
            examples={"application/json": {"message": "OTP sent to your email"}}
        ),
        400: ERROR_400_RESPONSE,
    },
    'tags': ['Authentication']
}

RESET_PASSWORD_SWAGGER_CONFIG = {
    'operation_description': "Reset password using OTP",
    'operation_summary': "Reset Password",
    'request_body': RESET_PASSWORD_REQUEST_SCHEMA,
    'responses': {
        200: openapi.Response(
            description="Password reset successfully",
            examples={"application/json": {"message": "Password reset successfully"}}
        ),
        400: ERROR_400_RESPONSE,
        401: ERROR_401_RESPONSE,
    },
    'tags': ['Authentication']
}

# ============================================================================
# User Management Schemas
# ============================================================================

UPDATE_USER_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        'username': openapi.Schema(type=openapi.TYPE_STRING),
        'phone_number': openapi.Schema(type=openapi.TYPE_STRING),
        'user_role': openapi.Schema(
            type=openapi.TYPE_STRING,
            enum=['student', 'staff', 'admin']
        ),
    },
    example={
        "username": "updated_username",
        "phone_number": "9876543210"
    }
)

UPDATE_USER_SWAGGER_CONFIG = {
    'operation_description': "Update user profile information",
    'operation_summary': "Update User Profile",
    'request_body': UPDATE_USER_REQUEST_SCHEMA,
    'responses': {
        200: openapi.Response(
            description="User updated successfully",
            examples={"application/json": {"message": "User updated successfully", "user": {}}}
        ),
        401: ERROR_401_RESPONSE,
        404: openapi.Response(
            description="User not found",
            examples={"application/json": {"error": "User not found"}}
        ),
    },
    'tags': ['User Management'],
    'security': [{'Bearer': []}]
}

DELETE_USER_SWAGGER_CONFIG = {
    'operation_description': "Delete user account (soft delete - deactivate)",
    'operation_summary': "Delete User",
    'responses': {
        200: openapi.Response(
            description="User deleted successfully",
            examples={"application/json": {"message": "User deleted successfully"}}
        ),
        401: ERROR_401_RESPONSE,
    },
    'tags': ['User Management'],
    'security': [{'Bearer': []}]
}

GET_USERS_SWAGGER_CONFIG = {
    'operation_description': "Get list of users filtered by role (admin only)",
    'operation_summary': "Get All Users",
    'manual_parameters': [
        openapi.Parameter(
            'role',
            openapi.IN_QUERY,
            description="Filter by user role (student/staff/admin)",
            type=openapi.TYPE_STRING,
            enum=['student', 'staff', 'admin'],
            required=False
        ),
    ],
    'responses': {
        200: openapi.Response(
            description="List of users",
            examples={
                "application/json": {
                    "users": [
                        {
                            "id": 1,
                            "email": "student@example.com",
                            "username": "john_doe",
                            "user_role": "student",
                            "is_active": True
                        }
                    ],
                    "count": 1
                }
            }
        ),
        401: ERROR_401_RESPONSE,
        403: ERROR_403_RESPONSE,
    },
    'tags': ['User Management'],
    'security': [{'Bearer': []}]
}

LOGOUT_SWAGGER_CONFIG = {
    'operation_description': "Logout user and blacklist refresh token",
    'operation_summary': "User Logout",
    'request_body': openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['refresh'],
        properties={
            'refresh': openapi.Schema(
                type=openapi.TYPE_STRING,
                description='Refresh token to blacklist'
            ),
        },
        example={"refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."}
    ),
    'responses': {
        200: openapi.Response(
            description="Logout successful",
            examples={"application/json": {"message": "Logout successful"}}
        ),
        400: ERROR_400_RESPONSE,
    },
    'tags': ['Authentication'],
    'security': [{'Bearer': []}]
}

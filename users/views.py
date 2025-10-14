from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
import logging

from users.models import CustomUser
from users.serializers import UserSerializer
from users.decorators import (
    user_must_be_authenticated,
    user_must_be_admin,
    check_user_exists
)
from users.utils import (
    get_tokens_for_user,
    generate_otp,
    send_otp_email,
    send_password_reset_email,
    REGISTER_SWAGGER_CONFIG,
    LOGIN_SWAGGER_CONFIG,
    REFRESH_TOKEN_SWAGGER_CONFIG,
    VERIFY_OTP_SWAGGER_CONFIG,
    FORGET_PASSWORD_SWAGGER_CONFIG,
    RESET_PASSWORD_SWAGGER_CONFIG,
    LOGOUT_SWAGGER_CONFIG,
    UPDATE_USER_SWAGGER_CONFIG,
    DELETE_USER_SWAGGER_CONFIG,
    GET_USERS_SWAGGER_CONFIG
)

logger = logging.getLogger('users')

class RegisterView(APIView):
    """
    API endpoint for user registration.
    Creates a new user account and returns JWT access/refresh tokens.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**REGISTER_SWAGGER_CONFIG)
    def post(self, request):
        """Handle user registration, send OTP, and return JWT tokens"""
        logger.info(f"Registration attempt for email: {request.data.get('email')}")
        serializer = UserSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            logger.info(f"User registered successfully: {user.erp_id} - {user.email}")
            
            # Generate and send OTP
            otp = generate_otp()
            user.otp = otp
            user.otp_created_at = timezone.now()
            user.save()
            
            # Get admin email if provided
            admin_email = request.data.get('admin_email')
            
            # Send OTP email
            email_sent = send_otp_email(user.email, otp, admin_email)
            logger.info(f"OTP sent to {user.email}: {email_sent}")
            
            # Generate JWT tokens
            tokens = get_tokens_for_user(user)
            
            return Response(
                {
                    "message": "Registration successful. OTP sent to your email.",
                    "user": serializer.data,
                    "tokens": tokens,
                    "otp_sent": email_sent,
                    "note": "Please verify your email using the OTP sent."
                },
                status=status.HTTP_201_CREATED,
            )
        
        logger.warning(f"Registration failed for email: {request.data.get('email')} - Errors: {serializer.errors}")
        return Response(
            {"error": "Registration failed", "details": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

class LoginView(APIView):
    """
    API endpoint for user login.
    Authenticates user credentials and returns JWT access/refresh tokens.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**LOGIN_SWAGGER_CONFIG)
    def post(self, request):
        """Handle user login and return JWT tokens"""
        email = request.data.get('email')
        password = request.data.get('password')
        
        logger.info(f"Login attempt for email: {email}")
        
        if not email or not password:
            logger.warning(f"Login failed: Missing credentials for {email}")
            return Response(
                {"error": "Email and password are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Authenticate user
        user = authenticate(request, email=email, password=password)
        
        if user is None:
            logger.warning(f"Login failed: Invalid credentials for {email}")
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_active:
            logger.warning(f"Login failed: Deactivated account for {email}")
            return Response(
                {"error": "Account is deactivated"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Generate JWT tokens
        tokens = get_tokens_for_user(user)
        serializer = UserSerializer(user)
        
        logger.info(f"Login successful: {user.erp_id} - {email}")
        return Response(
            {
                "message": "Login successful",
                "user": serializer.data,
                "tokens": tokens
            },
            status=status.HTTP_200_OK
        )

class RefreshTokenView(APIView):
    """
    API endpoint to refresh JWT access token.
    Use the refresh token to get a new access token.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**REFRESH_TOKEN_SWAGGER_CONFIG)
    def post(self, request):
        """Generate new access token using refresh token"""
        refresh_token = request.data.get("refresh")
        
        if not refresh_token:
            return Response(
                {"error": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Validate and refresh the token
            refresh = RefreshToken(refresh_token)
            
            return Response(
                {
                    "access": str(refresh.access_token),
                },
                status=status.HTTP_200_OK
            )
        except TokenError as e:
            return Response(
                {"error": "Invalid or expired refresh token"},
                status=status.HTTP_401_UNAUTHORIZED
            )


class VerifyOTPView(APIView):
    """
    API endpoint to verify OTP for email verification.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**VERIFY_OTP_SWAGGER_CONFIG)
    def post(self, request):
        """Verify OTP sent to user's email"""
        email = request.data.get('email')
        otp = request.data.get('otp')
        
        if not email or not otp:
            return Response(
                {"error": "Email and OTP are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if OTP matches and is valid
        if user.otp != otp:
            return Response(
                {"error": "Invalid OTP"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_otp_valid():
            return Response(
                {"error": "OTP has expired. Please request a new one."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Mark email as verified
        user.is_email_verified = True
        user.otp = None  # Clear OTP after verification
        user.otp_created_at = None
        user.save()
        
        return Response(
            {
                "message": "OTP verified successfully",
                "email_verified": True
            },
            status=status.HTTP_200_OK
        )


class ForgetPasswordView(APIView):
    """
    API endpoint to request password reset OTP.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**FORGET_PASSWORD_SWAGGER_CONFIG)
    def post(self, request):
        """Send password reset OTP to user's email"""
        email = request.data.get('email')
        admin_email = request.data.get('admin_email')
        
        if not email:
            return Response(
                {"error": "Email is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "User with this email does not exist"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Generate and save OTP
        otp = generate_otp()
        user.otp = otp
        user.otp_created_at = timezone.now()
        user.save()
        
        # Send OTP email
        email_sent = send_password_reset_email(user.email, otp, admin_email)
        
        if email_sent:
            return Response(
                {"message": "OTP sent to your email"},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"error": "Failed to send email. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ResetPasswordView(APIView):
    """
    API endpoint to reset password using OTP.
    """
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(**RESET_PASSWORD_SWAGGER_CONFIG)
    def post(self, request):
        """Reset password using OTP"""
        email = request.data.get('email')
        otp = request.data.get('otp')
        new_password = request.data.get('new_password')
        
        if not all([email, otp, new_password]):
            return Response(
                {"error": "Email, OTP, and new password are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Verify OTP
        if user.otp != otp:
            return Response(
                {"error": "Invalid OTP"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_otp_valid():
            return Response(
                {"error": "OTP has expired. Please request a new one."},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Reset password
        user.set_password(new_password)
        user.otp = None
        user.otp_created_at = None
        user.save()
        
        return Response(
            {"message": "Password reset successfully"},
            status=status.HTTP_200_OK
        )


class LogoutView(APIView):
    """
    API endpoint to logout user and blacklist refresh token.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(**LOGOUT_SWAGGER_CONFIG)
    def post(self, request):
        """Logout user by blacklisting refresh token"""
        refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            return Response(
                {"error": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            
            return Response(
                {"message": "Logout successful"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": "Invalid token or already blacklisted"},
                status=status.HTTP_400_BAD_REQUEST
            )


class UpdateUserView(APIView):
    """
    API endpoint to update user profile.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(**UPDATE_USER_SWAGGER_CONFIG)
    def put(self, request):
        """Update authenticated user's profile"""
        user = request.user
        
        # Get update data
        username = request.data.get('username')
        phone_number = request.data.get('phone_number')
        user_role = request.data.get('user_role')
        
        # Update fields if provided
        if username:
            user.username = username
        if phone_number:
            user.phone_number = phone_number
        if user_role and request.user.user_role == 'admin':
            # Only admin can change roles
            user.user_role = user_role
        elif user_role and request.user.user_role != 'admin':
            return Response(
                {"error": "Only admin can change user roles"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user.save()
        
        serializer = UserSerializer(user)
        return Response(
            {
                "message": "User updated successfully",
                "user": serializer.data
            },
            status=status.HTTP_200_OK
        )


class DeleteUserView(APIView):
    """
    API endpoint to delete (deactivate) user account.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(**DELETE_USER_SWAGGER_CONFIG)
    def delete(self, request):
        """Soft delete user by deactivating account"""
        user = request.user
        user.is_active = False
        user.save()
        
        return Response(
            {"message": "User account deleted successfully"},
            status=status.HTTP_200_OK
        )


class GetAllUsersView(APIView):
    """
    API endpoint to get all users with optional role filtering.
    Admin only.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(**GET_USERS_SWAGGER_CONFIG)
    @user_must_be_admin
    def get(self, request):
        """Get all users with optional role filter"""
        role_filter = request.query_params.get('role')
        
        # Base queryset
        users = CustomUser.objects.filter(is_active=True)
        
        # Apply role filter if provided
        if role_filter:
            if role_filter not in ['student', 'staff', 'admin']:
                return Response(
                    {"error": "Invalid role. Must be student, staff, or admin"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            users = users.filter(user_role=role_filter)
        
        # Serialize users
        serializer = UserSerializer(users, many=True)
        
        return Response(
            {
                "users": serializer.data,
                "count": users.count()
            },
            status=status.HTTP_200_OK
        )

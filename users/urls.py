from django.urls import path
from users.views import (
    RegisterView,
    LoginView,
    RefreshTokenView,
    VerifyOTPView,
    ForgetPasswordView,
    ResetPasswordView,
    LogoutView,
    UpdateUserView,
    DeleteUserView,
    GetAllUsersView
)

urlpatterns = [
    # Authentication endpoints
    path('users/register/', RegisterView.as_view(), name='register'),
    path('users/login/', LoginView.as_view(), name='login'),
    path('users/logout/', LogoutView.as_view(), name='logout'),
    path('users/token/refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    
    # OTP and Password endpoints
    path('users/verify-otp/', VerifyOTPView.as_view(), name='verify_otp'),
    path('users/forget-password/', ForgetPasswordView.as_view(), name='forget_password'),
    path('users/reset-password/', ResetPasswordView.as_view(), name='reset_password'),
    
    # User management endpoints
    path('users/update/', UpdateUserView.as_view(), name='update_user'),
    path('users/delete/', DeleteUserView.as_view(), name='delete_user'),
    path('users/all/', GetAllUsersView.as_view(), name='get_all_users'),
]

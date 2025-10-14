from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser, BaseUserManager, PermissionsMixin
)
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger('users')

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        logger.info(f"New user created: {user.erp_id} - {email} - Role: {user.user_role}")
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractBaseUser, PermissionsMixin):
    USER_ROLES = (
        ("student", "Student"),
        ("staff", "Staff Member"),
        ("admin", "Admin"),
    )

    # ERP ID field - auto-generated
    erp_id = models.CharField(max_length=20, unique=True, editable=False, null=True, blank=True)
    
    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    user_role = models.CharField(max_length=20, choices=USER_ROLES, default='student')
    profile_pic = models.ImageField(upload_to='profiles/', blank=True, null=True)
    
    # OTP fields for email verification
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(blank=True, null=True)
    is_email_verified = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    
    # Required fields for Django admin and authentication
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    # Django login config
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        """Override save to generate ERP ID"""
        if not self.erp_id:
            # Get the last user's ID
            last_user = CustomUser.objects.all().order_by('id').last()
            if last_user and last_user.erp_id:
                # Extract number from last ERP ID
                try:
                    last_number = int(last_user.erp_id.split('-')[1])
                    new_number = last_number + 1
                except (IndexError, ValueError):
                    new_number = 0
            else:
                new_number = 0
            
            # Generate new ERP ID
            self.erp_id = f"ERP-{new_number:02d}"
            logger.info(f"Generated ERP ID: {self.erp_id} for user: {self.email}")
        
        # Log update
        if self.pk:
            logger.info(f"User updated: {self.erp_id} - {self.email}")
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.erp_id} - {self.email} ({self.user_role})"
    
    def is_otp_valid(self):
        """Check if OTP is still valid (within 10 minutes)"""
        if not self.otp or not self.otp_created_at:
            return False
        expiry_time = self.otp_created_at + timedelta(minutes=10)
        return timezone.now() < expiry_time

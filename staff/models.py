from django.db import models
from django.conf import settings
import logging

logger = logging.getLogger('staff')


class Staff(models.Model):
    """Staff model extending CustomUser with staff-specific fields"""
    
    DEPARTMENT_CHOICES = [
        ('academic', 'Academic'),
        ('administration', 'Administration'),
        ('hostel', 'Hostel Management'),
        ('finance', 'Finance'),
        ('hr', 'Human Resources'),
        ('it', 'IT Department'),
        ('library', 'Library'),
        ('sports', 'Sports'),
        ('other', 'Other'),
    ]
    
    DESIGNATION_CHOICES = [
        ('professor', 'Professor'),
        ('assistant_professor', 'Assistant Professor'),
        ('lecturer', 'Lecturer'),
        ('admin_officer', 'Administrative Officer'),
        ('clerk', 'Clerk'),
        ('warden', 'Warden'),
        ('accountant', 'Accountant'),
        ('librarian', 'Librarian'),
        ('other', 'Other'),
    ]
    
    # Link to CustomUser
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='staff_profile',
        limit_choices_to={'user_role': 'staff'}
    )
    
    # Personal Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')], null=True, blank=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    
    # Professional Information
    employee_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    department = models.CharField(max_length=50, choices=DEPARTMENT_CHOICES)
    designation = models.CharField(max_length=50, choices=DESIGNATION_CHOICES)
    date_of_joining = models.DateField(null=True, blank=True)
    qualification = models.CharField(max_length=200, blank=True, null=True)
    experience_years = models.IntegerField(default=0)
    
    # Salary Information
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Staff'
        verbose_name_plural = 'Staff Members'
    
    def __str__(self):
        return f"{self.employee_id} - {self.first_name} {self.last_name} ({self.designation})"
    
    def save(self, *args, **kwargs):
        """Override save to generate employee ID"""
        if not self.employee_id:
            # Get the last staff's ID
            last_staff = Staff.objects.all().order_by('id').last()
            if last_staff and last_staff.employee_id:
                try:
                    last_number = int(last_staff.employee_id.split('-')[1])
                    new_number = last_number + 1
                except (IndexError, ValueError):
                    new_number = 1
            else:
                new_number = 1
            
            # Generate new Employee ID
            self.employee_id = f"STAFF-{new_number:04d}"
            logger.info(f"Generated Employee ID: {self.employee_id} for staff: {self.user.email}")
        
        super().save(*args, **kwargs)

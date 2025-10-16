from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
import logging

logger = logging.getLogger('students')


class Student(models.Model):
    """Student model extending CustomUser with student-specific fields"""
    
    ADMISSION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('entrance_exam_passed', 'Entrance Exam Passed'),
        ('entrance_exam_failed', 'Entrance Exam Failed'),
        ('video_interview_passed', 'Video Interview Passed'),
        ('video_interview_failed', 'Video Interview Failed'),
        ('counseling_passed', 'Counseling Passed'),
        ('counseling_failed', 'Counseling Failed'),
        ('admitted', 'Admitted'),
        ('rejected', 'Rejected'),
    ]
    
    HOSTEL_STATUS_CHOICES = [
        ('not_eligible', 'Not Eligible'),
        ('eligible', 'Eligible'),
        ('applied', 'Applied'),
        ('allotted', 'Allotted'),
        ('rejected', 'Rejected'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('partial', 'Partial'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    # Link to CustomUser
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
        limit_choices_to={'user_role': 'student'}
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
    parent_email = models.EmailField(blank=True, null=True, help_text="Parent/Guardian email for notifications")
    
    # Academic Information
    previous_school = models.CharField(max_length=200, blank=True, null=True)
    percentage_10th = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    percentage_12th = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    course_applied = models.CharField(max_length=200, blank=True, null=True)
    
    # Admission Workflow
    admission_status = models.CharField(max_length=50, choices=ADMISSION_STATUS_CHOICES, default='pending')
    entrance_exam_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    entrance_exam_date = models.DateTimeField(null=True, blank=True)
    entrance_exam_passed = models.BooleanField(default=False)
    
    video_interview_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    video_interview_date = models.DateTimeField(null=True, blank=True)
    video_interview_passed = models.BooleanField(default=False)
    video_interview_link = models.URLField(blank=True, null=True)
    
    counseling_date = models.DateTimeField(null=True, blank=True)
    counseling_passed = models.BooleanField(default=False)
    counseling_remarks = models.TextField(blank=True, null=True)
    
    # Hostel Information
    hostel_status = models.CharField(max_length=20, choices=HOSTEL_STATUS_CHOICES, default='not_eligible')
    hostel_preference = models.CharField(max_length=100, blank=True, null=True)
    hostel_allotted = models.CharField(max_length=100, blank=True, null=True)
    hostel_room_number = models.CharField(max_length=20, blank=True, null=True)
    
    # Payment Information
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    total_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Status
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
    
    def __str__(self):
        return f"{self.user.erp_id} - {self.first_name} {self.last_name}"
    
    def is_eligible_for_hostel(self):
        """Check if student is eligible for hostel allotment"""
        return (
            self.entrance_exam_passed and 
            self.video_interview_passed and 
            self.counseling_passed
        )
    
    def update_hostel_eligibility(self):
        """Update hostel eligibility based on admission workflow"""
        if self.is_eligible_for_hostel():
            self.hostel_status = 'eligible'
            logger.info(f"Student {self.user.erp_id} is now eligible for hostel")
        else:
            self.hostel_status = 'not_eligible'
        self.save()
    
    def get_remaining_fee(self):
        """Calculate remaining fee amount"""
        return self.total_fee - self.amount_paid


class Transaction(models.Model):
    """Model to track payment transactions"""
    
    TRANSACTION_STATUS_CHOICES = [
        ('initiated', 'Initiated'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='transactions')
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=200, blank=True, null=True)
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS_CHOICES, default='initiated')
    
    description = models.TextField(blank=True, null=True)
    receipt = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
    
    def __str__(self):
        return f"{self.student.user.erp_id} - {self.amount} - {self.status}"


class HostelApplication(models.Model):
    """Model for hostel applications"""
    
    APPLICATION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='hostel_applications')
    hostel_preference_1 = models.CharField(max_length=100)
    hostel_preference_2 = models.CharField(max_length=100, blank=True, null=True)
    hostel_preference_3 = models.CharField(max_length=100, blank=True, null=True)
    
    reason_for_hostel = models.TextField()
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_phone = models.CharField(max_length=15)
    emergency_contact_relation = models.CharField(max_length=50)
    
    status = models.CharField(max_length=20, choices=APPLICATION_STATUS_CHOICES, default='pending')
    admin_remarks = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Hostel Application'
        verbose_name_plural = 'Hostel Applications'
    
    def __str__(self):
        return f"{self.student.user.erp_id} - {self.status}"

from django.db import models
from django.core.validators import MinValueValidator
import logging

logger = logging.getLogger('allocations')


class Hostel(models.Model):
    """Model for hostel seat management"""
    
    HOSTEL_TYPE_CHOICES = [
        ('boys', 'Boys Hostel'),
        ('girls', 'Girls Hostel'),
        ('mixed', 'Mixed Hostel'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    hostel_type = models.CharField(max_length=20, choices=HOSTEL_TYPE_CHOICES)
    total_seats = models.IntegerField(validators=[MinValueValidator(1)])
    location = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Hostel'
        verbose_name_plural = 'Hostels'
    
    def __str__(self):
        return f"{self.name} ({self.hostel_type}) - {self.total_seats} seats"
    
    def get_booked_seats(self):
        """Get number of booked seats"""
        from students.models import Student
        return Student.objects.filter(
            hostel_allotted=self.name,
            hostel_status='allotted'
        ).count()
    
    def get_available_seats(self):
        """Get number of available seats"""
        return self.total_seats - self.get_booked_seats()
    
    def is_seat_available(self):
        """Check if seats are available"""
        return self.get_available_seats() > 0


class Course(models.Model):
    """Model for course seat management"""
    
    COURSE_LEVEL_CHOICES = [
        ('undergraduate', 'Undergraduate'),
        ('postgraduate', 'Postgraduate'),
        ('diploma', 'Diploma'),
        ('certificate', 'Certificate'),
        ('phd', 'PhD'),
    ]
    
    DEPARTMENT_CHOICES = [
        ('computer_science', 'Computer Science'),
        ('information_technology', 'Information Technology'),
        ('electronics', 'Electronics'),
        ('mechanical', 'Mechanical'),
        ('civil', 'Civil'),
        ('electrical', 'Electrical'),
        ('mathematics', 'Mathematics'),
        ('physics', 'Physics'),
        ('chemistry', 'Chemistry'),
        ('biology', 'Biology'),
        ('commerce', 'Commerce'),
        ('management', 'Management'),
        ('other', 'Other'),
    ]
    
    course_name = models.CharField(max_length=200)
    course_code = models.CharField(max_length=50, unique=True)
    course_level = models.CharField(max_length=20, choices=COURSE_LEVEL_CHOICES)
    department = models.CharField(max_length=50, choices=DEPARTMENT_CHOICES)
    total_seats = models.IntegerField(validators=[MinValueValidator(1)])
    duration_years = models.DecimalField(max_digits=3, decimal_places=1, default=4.0)
    fee_per_semester = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['course_name']
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
    
    def __str__(self):
        return f"{self.course_name} ({self.course_code}) - {self.total_seats} seats"
    
    def get_admitted_students(self):
        """Get number of students admitted to this course"""
        from students.models import Student
        return Student.objects.filter(
            course_applied=self.course_name,
            admission_status__in=['admitted', 'entrance_exam_passed', 'video_interview_passed', 'counseling_passed']
        ).count()
    
    def get_available_seats(self):
        """Get number of available seats"""
        return self.total_seats - self.get_admitted_students()
    
    def is_seat_available(self):
        """Check if seats are available"""
        return self.get_available_seats() > 0


class HostelAllocation(models.Model):
    """Model to track hostel allocations"""
    
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='hostel_allocations')
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='allocations')
    room_number = models.CharField(max_length=20, blank=True, null=True)
    allocated_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-allocated_date']
        verbose_name = 'Hostel Allocation'
        verbose_name_plural = 'Hostel Allocations'
    
    def __str__(self):
        return f"{self.student.user.erp_id} - {self.hostel.name}"


class CourseAllocation(models.Model):
    """Model to track course allocations"""
    
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='course_allocations')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='allocations')
    allocated_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-allocated_date']
        verbose_name = 'Course Allocation'
        verbose_name_plural = 'Course Allocations'
    
    def __str__(self):
        return f"{self.student.user.erp_id} - {self.course.course_name}"


class Subject(models.Model):
    """Model for subjects/courses"""
    
    subject_name = models.CharField(max_length=200)
    subject_code = models.CharField(max_length=50, unique=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='subjects')
    semester = models.IntegerField(validators=[MinValueValidator(1)])
    credits = models.IntegerField(default=3, validators=[MinValueValidator(1)])
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['course', 'semester', 'subject_name']
        verbose_name = 'Subject'
        verbose_name_plural = 'Subjects'
        unique_together = ['course', 'subject_code']
    
    def __str__(self):
        return f"{self.subject_name} ({self.subject_code}) - {self.course.course_name}"


class CourseStaff(models.Model):
    """Model to assign staff to courses and subjects"""
    
    staff = models.ForeignKey('staff.Staff', on_delete=models.CASCADE, related_name='course_assignments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='staff_assignments')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='staff_assignments', null=True, blank=True)
    role = models.CharField(max_length=50, choices=[
        ('professor', 'Professor'),
        ('assistant_professor', 'Assistant Professor'),
        ('lecturer', 'Lecturer'),
        ('teaching_assistant', 'Teaching Assistant'),
        ('coordinator', 'Course Coordinator'),
    ], default='lecturer')
    assigned_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['course', 'subject']
        verbose_name = 'Course Staff Assignment'
        verbose_name_plural = 'Course Staff Assignments'
        unique_together = ['staff', 'course', 'subject']
    
    def __str__(self):
        if self.subject:
            return f"{self.staff.first_name} {self.staff.last_name} - {self.subject.subject_name}"
        return f"{self.staff.first_name} {self.staff.last_name} - {self.course.course_name}"

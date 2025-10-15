from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from allocations.models import Subject
from students.models import Student
import logging

logger = logging.getLogger('results')


class StudentResult(models.Model):
    """Model to store student marks for different subjects"""
    
    EXAM_TYPE_CHOICES = [
        ('ct1', 'Class Test 1'),
        ('ct2', 'Class Test 2'),
        ('dha', 'DHA (Daily Home Assignment)'),
        ('additional', 'Additional Assessment'),
        ('external', 'External Exam'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='results')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='student_results')
    
    # Marks for different assessment types
    ct1_marks = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Class Test 1 marks (out of 100)"
    )
    ct2_marks = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Class Test 2 marks (out of 100)"
    )
    dha_marks = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="DHA marks (out of 100)"
    )
    additional_marks = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Additional assessment marks (out of 100)"
    )
    external_marks = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="External exam marks (out of 100)"
    )
    
    # Total and grade
    total_marks = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Total marks calculated"
    )
    grade = models.CharField(max_length=5, blank=True, null=True)
    
    # Status
    is_published = models.BooleanField(default=False, help_text="Whether results are visible to students")
    remarks = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Student Result'
        verbose_name_plural = 'Student Results'
        unique_together = ['student', 'subject']
    
    def __str__(self):
        return f"{self.student.user.erp_id} - {self.subject.subject_name}"
    
    def calculate_total(self):
        """Calculate total marks based on available marks"""
        marks = []
        if self.ct1_marks is not None:
            marks.append(float(self.ct1_marks))
        if self.ct2_marks is not None:
            marks.append(float(self.ct2_marks))
        if self.dha_marks is not None:
            marks.append(float(self.dha_marks))
        if self.additional_marks is not None:
            marks.append(float(self.additional_marks))
        if self.external_marks is not None:
            marks.append(float(self.external_marks))
        
        if marks:
            self.total_marks = sum(marks)
        else:
            self.total_marks = 0
        
        return self.total_marks
    
    def calculate_grade(self):
        """Calculate grade based on total marks"""
        if self.total_marks is None:
            self.calculate_total()
        
        total = float(self.total_marks) if self.total_marks else 0
        
        # Assuming grading on total of 500 (5 assessments * 100)
        percentage = (total / 500) * 100
        
        if percentage >= 90:
            self.grade = 'A+'
        elif percentage >= 80:
            self.grade = 'A'
        elif percentage >= 70:
            self.grade = 'B+'
        elif percentage >= 60:
            self.grade = 'B'
        elif percentage >= 50:
            self.grade = 'C'
        elif percentage >= 40:
            self.grade = 'D'
        else:
            self.grade = 'F'
        
        return self.grade
    
    def save(self, *args, **kwargs):
        """Override save to auto-calculate total and grade"""
        self.calculate_total()
        self.calculate_grade()
        super().save(*args, **kwargs)


class ResultAnnouncement(models.Model):
    """Model to track result announcements"""
    
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='announcements')
    exam_type = models.CharField(max_length=20, choices=StudentResult.EXAM_TYPE_CHOICES)
    announcement_date = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)
    
    created_by = models.ForeignKey(
        'users.CustomUser', 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='result_announcements'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-announcement_date']
        verbose_name = 'Result Announcement'
        verbose_name_plural = 'Result Announcements'
        unique_together = ['subject', 'exam_type']
    
    def __str__(self):
        return f"{self.subject.subject_name} - {self.get_exam_type_display()}"

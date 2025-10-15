from django.contrib import admin
from .models import Student, Transaction, HostelApplication


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['user', 'first_name', 'last_name', 'admission_status', 'hostel_status', 'payment_status', 'is_active']
    list_filter = ['admission_status', 'hostel_status', 'payment_status', 'is_active', 'gender']
    search_fields = ['user__email', 'user__erp_id', 'first_name', 'last_name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'date_of_birth', 'gender', 'address', 'city', 'state', 'pincode')
        }),
        ('Academic Information', {
            'fields': ('previous_school', 'percentage_10th', 'percentage_12th', 'course_applied')
        }),
        ('Admission Workflow', {
            'fields': ('admission_status', 'entrance_exam_score', 'entrance_exam_date', 'entrance_exam_passed',
                      'video_interview_score', 'video_interview_date', 'video_interview_passed', 'video_interview_link',
                      'counseling_date', 'counseling_passed', 'counseling_remarks')
        }),
        ('Hostel Information', {
            'fields': ('hostel_status', 'hostel_preference', 'hostel_allotted', 'hostel_room_number')
        }),
        ('Payment Information', {
            'fields': ('payment_status', 'total_fee', 'amount_paid')
        }),
        ('Status', {
            'fields': ('is_active', 'is_verified')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['student', 'razorpay_order_id', 'amount', 'status', 'created_at']
    list_filter = ['status', 'currency', 'created_at']
    search_fields = ['student__user__email', 'razorpay_order_id', 'razorpay_payment_id']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(HostelApplication)
class HostelApplicationAdmin(admin.ModelAdmin):
    list_display = ['student', 'hostel_preference_1', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['student__user__email', 'student__first_name', 'student__last_name']
    readonly_fields = ['created_at', 'updated_at']

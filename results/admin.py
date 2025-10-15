from django.contrib import admin
from .models import StudentResult, ResultAnnouncement


@admin.register(StudentResult)
class StudentResultAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'total_marks', 'grade', 'is_published', 'created_at']
    list_filter = ['is_published', 'grade', 'subject__course', 'created_at']
    search_fields = ['student__user__erp_id', 'student__first_name', 'student__last_name', 'subject__subject_name']
    readonly_fields = ['total_marks', 'grade', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Student & Subject', {
            'fields': ('student', 'subject')
        }),
        ('Marks', {
            'fields': ('ct1_marks', 'ct2_marks', 'dha_marks', 'additional_marks', 'external_marks')
        }),
        ('Calculated Fields', {
            'fields': ('total_marks', 'grade')
        }),
        ('Publication', {
            'fields': ('is_published', 'remarks')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(ResultAnnouncement)
class ResultAnnouncementAdmin(admin.ModelAdmin):
    list_display = ['subject', 'exam_type', 'is_published', 'announcement_date', 'created_by']
    list_filter = ['is_published', 'exam_type', 'announcement_date']
    search_fields = ['subject__subject_name', 'subject__subject_code']
    readonly_fields = ['announcement_date', 'created_at', 'updated_at']

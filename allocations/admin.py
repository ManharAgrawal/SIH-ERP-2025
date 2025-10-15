from django.contrib import admin
from .models import Hostel, Course, HostelAllocation, CourseAllocation, Subject, CourseStaff


@admin.register(Hostel)
class HostelAdmin(admin.ModelAdmin):
    list_display = ['name', 'hostel_type', 'total_seats', 'get_booked_seats', 'get_available_seats', 'is_active']
    list_filter = ['hostel_type', 'is_active']
    search_fields = ['name', 'location']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'hostel_type', 'total_seats', 'location')
        }),
        ('Description', {
            'fields': ('description',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_booked_seats(self, obj):
        return obj.get_booked_seats()
    get_booked_seats.short_description = 'Booked Seats'
    
    def get_available_seats(self, obj):
        return obj.get_available_seats()
    get_available_seats.short_description = 'Available Seats'


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['course_name', 'course_code', 'course_level', 'department', 'total_seats', 'get_admitted_students', 'get_available_seats', 'is_active']
    list_filter = ['course_level', 'department', 'is_active']
    search_fields = ['course_name', 'course_code']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('course_name', 'course_code', 'course_level', 'department')
        }),
        ('Seat Information', {
            'fields': ('total_seats',)
        }),
        ('Course Details', {
            'fields': ('duration_years', 'fee_per_semester', 'description')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_admitted_students(self, obj):
        return obj.get_admitted_students()
    get_admitted_students.short_description = 'Admitted Students'
    
    def get_available_seats(self, obj):
        return obj.get_available_seats()
    get_available_seats.short_description = 'Available Seats'


@admin.register(HostelAllocation)
class HostelAllocationAdmin(admin.ModelAdmin):
    list_display = ['student', 'hostel', 'room_number', 'allocated_date', 'is_active']
    list_filter = ['hostel', 'is_active', 'allocated_date']
    search_fields = ['student__user__email', 'student__first_name', 'student__last_name', 'hostel__name']
    readonly_fields = ['allocated_date']


@admin.register(CourseAllocation)
class CourseAllocationAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'allocated_date', 'is_active']
    list_filter = ['course', 'is_active', 'allocated_date']
    search_fields = ['student__user__email', 'student__first_name', 'student__last_name', 'course__course_name']
    readonly_fields = ['allocated_date']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['subject_name', 'subject_code', 'course', 'semester', 'credits', 'is_active']
    list_filter = ['course', 'semester', 'is_active']
    search_fields = ['subject_name', 'subject_code', 'course__course_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CourseStaff)
class CourseStaffAdmin(admin.ModelAdmin):
    list_display = ['staff', 'course', 'subject', 'role', 'assigned_date', 'is_active']
    list_filter = ['course', 'role', 'is_active']
    search_fields = ['staff__first_name', 'staff__last_name', 'course__course_name', 'subject__subject_name']
    readonly_fields = ['assigned_date']

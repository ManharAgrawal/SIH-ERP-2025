from django.contrib import admin
from .models import Staff


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'first_name', 'last_name', 'department', 'designation', 'is_active']
    list_filter = ['department', 'designation', 'is_active', 'gender']
    search_fields = ['user__email', 'employee_id', 'first_name', 'last_name']
    readonly_fields = ['employee_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'employee_id')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'date_of_birth', 'gender', 'address', 'city', 'state', 'pincode')
        }),
        ('Professional Information', {
            'fields': ('department', 'designation', 'date_of_joining', 'qualification', 'experience_years')
        }),
        ('Salary Information', {
            'fields': ('basic_salary',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )

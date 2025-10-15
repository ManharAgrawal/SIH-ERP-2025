from rest_framework import serializers
from .models import Hostel, Course, HostelAllocation, CourseAllocation


class HostelSerializer(serializers.ModelSerializer):
    """Serializer for Hostel model"""
    booked_seats = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()
    occupancy_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Hostel
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
    
    def get_booked_seats(self, obj):
        return obj.get_booked_seats()
    
    def get_available_seats(self, obj):
        return obj.get_available_seats()
    
    def get_occupancy_percentage(self, obj):
        if obj.total_seats == 0:
            return 0
        return round((obj.get_booked_seats() / obj.total_seats) * 100, 2)


class HostelSummarySerializer(serializers.Serializer):
    """Serializer for hostel summary statistics"""
    total_hostels = serializers.IntegerField()
    total_seats = serializers.IntegerField()
    total_booked = serializers.IntegerField()
    total_available = serializers.IntegerField()
    occupancy_percentage = serializers.FloatField()
    hostels = HostelSerializer(many=True)


class CourseSerializer(serializers.ModelSerializer):
    """Serializer for Course model"""
    admitted_students = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()
    occupancy_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
    
    def get_admitted_students(self, obj):
        return obj.get_admitted_students()
    
    def get_available_seats(self, obj):
        return obj.get_available_seats()
    
    def get_occupancy_percentage(self, obj):
        if obj.total_seats == 0:
            return 0
        return round((obj.get_admitted_students() / obj.total_seats) * 100, 2)


class CourseSummarySerializer(serializers.Serializer):
    """Serializer for course summary statistics"""
    total_courses = serializers.IntegerField()
    total_seats = serializers.IntegerField()
    total_admitted = serializers.IntegerField()
    total_available = serializers.IntegerField()
    occupancy_percentage = serializers.FloatField()
    courses = CourseSerializer(many=True)


class HostelAllocationSerializer(serializers.ModelSerializer):
    """Serializer for Hostel Allocation"""
    student_name = serializers.SerializerMethodField()
    erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    
    class Meta:
        model = HostelAllocation
        fields = '__all__'
        read_only_fields = ['allocated_date']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"


class CourseAllocationSerializer(serializers.ModelSerializer):
    """Serializer for Course Allocation"""
    student_name = serializers.SerializerMethodField()
    erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    course_name = serializers.CharField(source='course.course_name', read_only=True)
    course_code = serializers.CharField(source='course.course_code', read_only=True)
    
    class Meta:
        model = CourseAllocation
        fields = '__all__'
        read_only_fields = ['allocated_date']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"

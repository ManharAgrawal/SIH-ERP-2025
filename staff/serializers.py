from rest_framework import serializers
from .models import Staff
from users.models import CustomUser


class StaffSerializer(serializers.ModelSerializer):
    """Serializer for Staff model"""
    email = serializers.EmailField(source='user.email', read_only=True)
    erp_id = serializers.CharField(source='user.erp_id', read_only=True)
    phone_number = serializers.CharField(source='user.phone_number', read_only=True)
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Staff
        fields = '__all__'
        read_only_fields = ['employee_id', 'created_at', 'updated_at']
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"


class StaffCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating staff profile"""
    
    class Meta:
        model = Staff
        exclude = ['user', 'employee_id', 'created_at', 'updated_at']
    
    def validate_basic_salary(self, value):
        """Validate salary is positive"""
        if value < 0:
            raise serializers.ValidationError("Salary cannot be negative")
        return value
    
    def validate_experience_years(self, value):
        """Validate experience years"""
        if value < 0:
            raise serializers.ValidationError("Experience years cannot be negative")
        if value > 50:
            raise serializers.ValidationError("Experience years seems too high")
        return value


class StaffSummarySerializer(serializers.Serializer):
    """Serializer for staff summary statistics"""
    total_staff = serializers.IntegerField()
    active_staff = serializers.IntegerField()
    inactive_staff = serializers.IntegerField()
    by_department = serializers.DictField()
    by_designation = serializers.DictField()
    average_experience = serializers.FloatField()


class StaffProfileSerializer(serializers.ModelSerializer):
    """Detailed staff profile serializer"""
    email = serializers.EmailField(source='user.email', read_only=True)
    erp_id = serializers.CharField(source='user.erp_id', read_only=True)
    phone_number = serializers.CharField(source='user.phone_number', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()
    years_of_service = serializers.SerializerMethodField()
    
    class Meta:
        model = Staff
        fields = '__all__'
        read_only_fields = ['employee_id', 'created_at', 'updated_at']
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"
    
    def get_years_of_service(self, obj):
        """Calculate years of service"""
        if obj.date_of_joining:
            from datetime import date
            today = date.today()
            years = today.year - obj.date_of_joining.year
            if today.month < obj.date_of_joining.month or \
               (today.month == obj.date_of_joining.month and today.day < obj.date_of_joining.day):
                years -= 1
            return max(0, years)
        return 0

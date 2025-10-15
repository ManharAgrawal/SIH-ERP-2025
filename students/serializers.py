from rest_framework import serializers
from .models import Student, Transaction, HostelApplication
from users.models import CustomUser


class StudentSerializer(serializers.ModelSerializer):
    """Serializer for Student model"""
    user_email = serializers.EmailField(source='user.email', read_only=True)
    erp_id = serializers.CharField(source='user.erp_id', read_only=True)
    remaining_fee = serializers.SerializerMethodField()
    is_hostel_eligible = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at', 'hostel_status', 'is_verified']
    
    def get_remaining_fee(self, obj):
        return obj.get_remaining_fee()
    
    def get_is_hostel_eligible(self, obj):
        return obj.is_eligible_for_hostel()


class AdmissionFormSerializer(serializers.ModelSerializer):
    """Serializer for admission form submission"""
    user_email = serializers.EmailField(read_only=True, source='user.email')
    
    class Meta:
        model = Student
        fields = [
            'user_email', 'first_name', 'last_name', 'date_of_birth', 'gender',
            'address', 'city', 'state', 'pincode', 'previous_school',
            'percentage_10th', 'percentage_12th', 'course_applied'
        ]
    
    def validate_percentage_10th(self, value):
        if value and (value < 0 or value > 100):
            raise serializers.ValidationError("Percentage must be between 0 and 100")
        return value
    
    def validate_percentage_12th(self, value):
        if value and (value < 0 or value > 100):
            raise serializers.ValidationError("Percentage must be between 0 and 100")
        return value


class StudentStatusSerializer(serializers.ModelSerializer):
    """Serializer for checking student status"""
    erp_id = serializers.CharField(source='user.erp_id', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    is_hostel_eligible = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = [
            'erp_id', 'email', 'first_name', 'last_name', 'is_active', 'is_verified',
            'admission_status', 'entrance_exam_passed', 'video_interview_passed',
            'counseling_passed', 'hostel_status', 'is_hostel_eligible', 'payment_status'
        ]
    
    def get_is_hostel_eligible(self, obj):
        return obj.is_eligible_for_hostel()


class HostelApplicationSerializer(serializers.ModelSerializer):
    """Serializer for hostel application"""
    student_name = serializers.SerializerMethodField()
    erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    
    class Meta:
        model = HostelApplication
        fields = '__all__'
        read_only_fields = ['student', 'status', 'admin_remarks', 'created_at', 'updated_at']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"
    
    def validate(self, data):
        # Check if student is eligible for hostel
        student = self.context['request'].user.student_profile
        if not student.is_eligible_for_hostel():
            raise serializers.ValidationError(
                "You are not qualified for hostel. You must pass entrance exam, video interview, and counseling."
            )
        return data


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for payment transactions"""
    student_name = serializers.SerializerMethodField()
    erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ['student', 'created_at', 'updated_at']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"


class PaymentInitiateSerializer(serializers.Serializer):
    """Serializer for initiating payment"""
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=1)
    description = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    def validate_amount(self, value):
        student = self.context['request'].user.student_profile
        remaining_fee = student.get_remaining_fee()
        if value > remaining_fee:
            raise serializers.ValidationError(
                f"Amount cannot exceed remaining fee of ₹{remaining_fee}"
            )
        return value


class PaymentVerifySerializer(serializers.Serializer):
    """Serializer for verifying payment"""
    razorpay_order_id = serializers.CharField(max_length=100)
    razorpay_payment_id = serializers.CharField(max_length=100)
    razorpay_signature = serializers.CharField(max_length=200)

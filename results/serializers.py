from rest_framework import serializers
from .models import StudentResult, ResultAnnouncement
from allocations.models import Subject


class SubjectBasicSerializer(serializers.ModelSerializer):
    """Basic subject information for results"""
    course_name = serializers.CharField(source='course.course_name', read_only=True)
    course_code = serializers.CharField(source='course.course_code', read_only=True)
    
    class Meta:
        model = Subject
        fields = ['id', 'subject_name', 'subject_code', 'course_name', 'course_code', 'semester', 'credits']


class StudentResultSerializer(serializers.ModelSerializer):
    """Serializer for student results"""
    subject_details = SubjectBasicSerializer(source='subject', read_only=True)
    student_erp_id = serializers.CharField(source='student.user.erp_id', read_only=True)
    student_name = serializers.SerializerMethodField()
    percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = StudentResult
        fields = [
            'id', 'student_erp_id', 'student_name', 'subject_details',
            'ct1_marks', 'ct2_marks', 'dha_marks', 'additional_marks', 'external_marks',
            'total_marks', 'grade', 'percentage', 'is_published', 'remarks',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['total_marks', 'grade', 'created_at', 'updated_at']
    
    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}"
    
    def get_percentage(self, obj):
        """Calculate percentage based on total marks"""
        if obj.total_marks:
            # Assuming total of 500 (5 assessments * 100)
            return round((float(obj.total_marks) / 500) * 100, 2)
        return 0.0


class StudentResultCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating student results (Staff only)"""
    
    class Meta:
        model = StudentResult
        fields = [
            'student', 'subject', 'ct1_marks', 'ct2_marks', 'dha_marks', 
            'additional_marks', 'external_marks', 'is_published', 'remarks'
        ]
    
    def validate(self, data):
        """Validate that student belongs to the course of the subject"""
        student = data.get('student')
        subject = data.get('subject')
        
        if student and subject:
            # Check if student's course matches subject's course
            if student.course_applied != subject.course.course_name:
                raise serializers.ValidationError(
                    f"Student is not enrolled in the course '{subject.course.course_name}' for this subject."
                )
        
        return data


class ResultAnnouncementSerializer(serializers.ModelSerializer):
    """Serializer for result announcements"""
    subject_details = SubjectBasicSerializer(source='subject', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    exam_type_display = serializers.CharField(source='get_exam_type_display', read_only=True)
    
    class Meta:
        model = ResultAnnouncement
        fields = [
            'id', 'subject_details', 'exam_type', 'exam_type_display',
            'announcement_date', 'is_published', 'remarks',
            'created_by', 'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['announcement_date', 'created_at', 'updated_at']
    
    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.erp_id
        return None


class StudentResultSummarySerializer(serializers.Serializer):
    """Serializer for student result summary"""
    total_subjects = serializers.IntegerField()
    results_published = serializers.IntegerField()
    average_percentage = serializers.FloatField()
    overall_grade = serializers.CharField()
    results = StudentResultSerializer(many=True)

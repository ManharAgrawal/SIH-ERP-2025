from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.db.models import Q, Avg
import logging

from .models import StudentResult, ResultAnnouncement
from .serializers import (
    StudentResultSerializer, StudentResultCreateUpdateSerializer,
    ResultAnnouncementSerializer, StudentResultSummarySerializer
)
from allocations.models import Subject
from students.models import Student

logger = logging.getLogger('results')


class IsStaffOrAdmin(permissions.BasePermission):
    """Custom permission to only allow staff or admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role in ['staff', 'admin']


class StudentResultViewSet(viewsets.ModelViewSet):
    """ViewSet for student results - Students can view, Staff can manage"""
    queryset = StudentResult.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action in ['create', 'update', 'partial_update']:
            return StudentResultCreateUpdateSerializer
        return StudentResultSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'my_results', 'subject_marks', 'result_summary']:
            # Students can view their own results
            return [IsAuthenticated()]
        else:
            # Only staff/admin can create, update, delete
            return [IsStaffOrAdmin()]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        if user.user_role == 'student':
            # Students can only see their own published results
            try:
                student = Student.objects.get(user=user)
                return StudentResult.objects.filter(student=student, is_published=True)
            except Student.DoesNotExist:
                return StudentResult.objects.none()
        else:
            # Staff and admin can see all results
            return StudentResult.objects.all()
    
    @swagger_auto_schema(
        operation_description="Get marks for a specific subject by subject code or name",
        manual_parameters=[
            openapi.Parameter('subject_code', openapi.IN_QUERY, description="Subject code", type=openapi.TYPE_STRING),
            openapi.Parameter('subject_name', openapi.IN_QUERY, description="Subject name", type=openapi.TYPE_STRING),
        ],
        responses={200: StudentResultSerializer()}
    )
    @action(detail=False, methods=['get'])
    def subject_marks(self, request):
        """
        Get student's marks for a specific subject by subject code or name.
        Student must be enrolled in the course where the subject exists.
        """
        user = request.user
        subject_code = request.query_params.get('subject_code')
        subject_name = request.query_params.get('subject_name')
        
        if not subject_code and not subject_name:
            return Response(
                {'error': 'Please provide either subject_code or subject_name'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get student profile
        try:
            student = Student.objects.get(user=user)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Find subject
        try:
            subject_query = Q()
            if subject_code:
                subject_query |= Q(subject_code__iexact=subject_code)
            if subject_name:
                subject_query |= Q(subject_name__icontains=subject_name)
            
            # Filter by student's course
            subject = Subject.objects.filter(
                subject_query,
                course__course_name=student.course_applied,
                is_active=True
            ).first()
            
            if not subject:
                return Response(
                    {'error': 'Subject not found or you are not enrolled in the course for this subject'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Subject.DoesNotExist:
            return Response(
                {'error': 'Subject not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get student's result for this subject
        try:
            result = StudentResult.objects.get(
                student=student,
                subject=subject,
                is_published=True
            )
            serializer = StudentResultSerializer(result)
            return Response(serializer.data)
        except StudentResult.DoesNotExist:
            return Response(
                {
                    'message': 'No results published yet for this subject',
                    'subject': {
                        'subject_name': subject.subject_name,
                        'subject_code': subject.subject_code,
                        'semester': subject.semester
                    }
                },
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Get detailed marks breakdown (CT1, CT2, DHA, Additional, Externals) for a subject",
        manual_parameters=[
            openapi.Parameter('subject_name', openapi.IN_QUERY, description="Subject name (required)", type=openapi.TYPE_STRING, required=True),
        ],
        responses={200: openapi.Response(
            'Detailed marks breakdown',
            openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'subject_name': openapi.Schema(type=openapi.TYPE_STRING),
                    'subject_code': openapi.Schema(type=openapi.TYPE_STRING),
                    'ct1_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'ct2_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'dha_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'additional_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'external_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'total_marks': openapi.Schema(type=openapi.TYPE_NUMBER),
                    'grade': openapi.Schema(type=openapi.TYPE_STRING),
                }
            )
        )}
    )
    @action(detail=False, methods=['get'])
    def detailed_marks(self, request):
        """
        Get detailed marks breakdown (CT1, CT2, DHA, Additional, Externals) for a specific subject.
        Student enters subject name and gets all marks if available.
        """
        user = request.user
        subject_name = request.query_params.get('subject_name')
        
        if not subject_name:
            return Response(
                {'error': 'subject_name is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get student profile
        try:
            student = Student.objects.get(user=user)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Find subject
        try:
            subject = Subject.objects.filter(
                subject_name__icontains=subject_name,
                course__course_name=student.course_applied,
                is_active=True
            ).first()
            
            if not subject:
                return Response(
                    {'error': 'Subject not found or you are not enrolled in the course for this subject'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Subject.DoesNotExist:
            return Response(
                {'error': 'Subject not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get student's result
        try:
            result = StudentResult.objects.get(
                student=student,
                subject=subject,
                is_published=True
            )
            
            return Response({
                'subject_name': subject.subject_name,
                'subject_code': subject.subject_code,
                'semester': subject.semester,
                'credits': subject.credits,
                'marks_breakdown': {
                    'ct1_marks': result.ct1_marks,
                    'ct2_marks': result.ct2_marks,
                    'dha_marks': result.dha_marks,
                    'additional_marks': result.additional_marks,
                    'external_marks': result.external_marks,
                },
                'total_marks': result.total_marks,
                'grade': result.grade,
                'percentage': round((float(result.total_marks) / 500) * 100, 2) if result.total_marks else 0,
                'remarks': result.remarks
            })
        except StudentResult.DoesNotExist:
            return Response(
                {
                    'message': 'No results published yet for this subject',
                    'subject': {
                        'subject_name': subject.subject_name,
                        'subject_code': subject.subject_code,
                        'semester': subject.semester
                    }
                },
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Get all results for the logged-in student",
        responses={200: StudentResultSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def my_results(self, request):
        """Get all published results for the logged-in student"""
        user = request.user
        
        try:
            student = Student.objects.get(user=user)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        results = StudentResult.objects.filter(
            student=student,
            is_published=True
        ).select_related('subject', 'subject__course')
        
        serializer = StudentResultSerializer(results, many=True)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Get result summary with overall statistics",
        responses={200: StudentResultSummarySerializer()}
    )
    @action(detail=False, methods=['get'])
    def result_summary(self, request):
        """Get overall result summary for the logged-in student"""
        user = request.user
        
        try:
            student = Student.objects.get(user=user)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get all published results
        results = StudentResult.objects.filter(
            student=student,
            is_published=True
        ).select_related('subject', 'subject__course')
        
        # Get all subjects for student's course
        total_subjects = Subject.objects.filter(
            course__course_name=student.course_applied,
            is_active=True
        ).count()
        
        # Calculate statistics
        results_published = results.count()
        
        if results_published > 0:
            # Calculate average percentage
            total_percentage = sum(
                (float(r.total_marks) / 500) * 100 if r.total_marks else 0
                for r in results
            )
            average_percentage = round(total_percentage / results_published, 2)
            
            # Determine overall grade
            if average_percentage >= 90:
                overall_grade = 'A+'
            elif average_percentage >= 80:
                overall_grade = 'A'
            elif average_percentage >= 70:
                overall_grade = 'B+'
            elif average_percentage >= 60:
                overall_grade = 'B'
            elif average_percentage >= 50:
                overall_grade = 'C'
            elif average_percentage >= 40:
                overall_grade = 'D'
            else:
                overall_grade = 'F'
        else:
            average_percentage = 0.0
            overall_grade = 'N/A'
        
        data = {
            'total_subjects': total_subjects,
            'results_published': results_published,
            'average_percentage': average_percentage,
            'overall_grade': overall_grade,
            'results': results
        }
        
        serializer = StudentResultSummarySerializer(data)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Publish or unpublish results for a subject (Staff/Admin only)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'subject_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='Subject ID'),
                'is_published': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Publish status'),
            },
            required=['subject_id', 'is_published']
        ),
        responses={200: 'Results publication status updated'}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def publish_results(self, request):
        """Publish or unpublish results for a specific subject (Staff/Admin only)"""
        subject_id = request.data.get('subject_id')
        is_published = request.data.get('is_published')
        
        if subject_id is None or is_published is None:
            return Response(
                {'error': 'subject_id and is_published are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            subject = Subject.objects.get(id=subject_id)
        except Subject.DoesNotExist:
            return Response(
                {'error': 'Subject not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Update all results for this subject
        updated_count = StudentResult.objects.filter(subject=subject).update(
            is_published=is_published
        )
        
        logger.info(
            f"Results {'published' if is_published else 'unpublished'} for {subject.subject_name} "
            f"by {request.user.erp_id}. {updated_count} results updated."
        )
        
        return Response({
            'message': f"Results {'published' if is_published else 'unpublished'} successfully",
            'subject': subject.subject_name,
            'results_updated': updated_count
        })


class ResultAnnouncementViewSet(viewsets.ModelViewSet):
    """ViewSet for result announcements"""
    queryset = ResultAnnouncement.objects.all()
    serializer_class = ResultAnnouncementSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        else:
            return [IsStaffOrAdmin()]
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)
        logger.info(f"Result announcement created by {self.request.user.erp_id}")

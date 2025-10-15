from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Avg, Count, Q
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import logging

from .models import Staff
from students.models import Student
from allocations.models import Course, Subject
from .serializers import (
    StaffSerializer, StaffCreateSerializer, StaffSummarySerializer,
    StaffProfileSerializer
)
from .google_services import GoogleCalendarService, GoogleSheetsService
from datetime import datetime, timedelta

logger = logging.getLogger('staff')

class IsStaffOrAdmin(permissions.BasePermission):
    """Custom permission to only allow staff or admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role in ['staff', 'admin']

class IsAdminOnly(permissions.BasePermission):
    """Custom permission to only allow admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role == 'admin'

class StaffViewSet(viewsets.ModelViewSet):
    """ViewSet for Staff CRUD operations"""
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter queryset based on user role and query params"""
        user = self.request.user
        
        # Handle Swagger schema generation
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return Staff.objects.none()
        
        queryset = Staff.objects.all()
        
        # Filter by department
        department = self.request.query_params.get('department', None)
        if department:
            queryset = queryset.filter(department=department)
        
        # Filter by designation
        designation = self.request.query_params.get('designation', None)
        if designation:
            queryset = queryset.filter(designation=designation)
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # If staff user, show only their profile
        if user.user_role == 'staff':
            queryset = queryset.filter(user=user)
        
        return queryset
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'me', 'summary']:
            return [IsStaffOrAdmin()]
        elif self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminOnly()]
        return super().get_permissions()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'create':
            return StaffCreateSerializer
        elif self.action in ['me', 'retrieve']:
            return StaffProfileSerializer
        return StaffSerializer
    
    def perform_create(self, serializer):
        """Override to add user and logging"""
        staff = serializer.save(user=self.request.user)
        logger.info(f"Staff profile created: {staff.employee_id} by {self.request.user.erp_id}")
        
        # Send welcome email
        try:
            send_mail(
                subject='Welcome to the Team!',
                message=f'Dear {staff.first_name},\n\nWelcome to our institution! Your employee ID is {staff.employee_id}.\n\nBest Regards,\nHR Team',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[staff.user.email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Failed to send welcome email: {str(e)}")
    
    def perform_update(self, serializer):
        """Override to add logging"""
        staff = serializer.save()
        logger.info(f"Staff profile updated: {staff.employee_id} by {self.request.user.erp_id}")
    
    def perform_destroy(self, instance):
        """Override to soft delete instead of hard delete"""
        instance.is_active = False
        instance.save()
        logger.info(f"Staff deactivated: {instance.employee_id} by {self.request.user.erp_id}")
    
    @swagger_auto_schema(
        operation_description="Get current staff member's profile",
        responses={200: StaffProfileSerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def me(self, request):
        """Get current staff member's profile"""
        try:
            staff = request.user.staff_profile
            serializer = StaffProfileSerializer(staff)
            return Response(serializer.data)
        except Staff.DoesNotExist:
            return Response(
                {'error': 'Staff profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Get staff summary statistics",
        responses={200: StaffSummarySerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAdminOnly])
    def summary(self, request):
        """Get staff summary statistics"""
        total_staff = Staff.objects.count()
        active_staff = Staff.objects.filter(is_active=True).count()
        inactive_staff = Staff.objects.filter(is_active=False).count()
        
        # Count by department
        by_department = {}
        for dept_code, dept_name in Staff.DEPARTMENT_CHOICES:
            count = Staff.objects.filter(department=dept_code, is_active=True).count()
            if count > 0:
                by_department[dept_name] = count
        
        # Count by designation
        by_designation = {}
        for desig_code, desig_name in Staff.DESIGNATION_CHOICES:
            count = Staff.objects.filter(designation=desig_code, is_active=True).count()
            if count > 0:
                by_designation[desig_name] = count
        
        # Average experience
        avg_experience = Staff.objects.filter(is_active=True).aggregate(
            avg_exp=Avg('experience_years')
        )['avg_exp'] or 0
        
        data = {
            'total_staff': total_staff,
            'active_staff': active_staff,
            'inactive_staff': inactive_staff,
            'by_department': by_department,
            'by_designation': by_designation,
            'average_experience': round(avg_experience, 2)
        }
        
        serializer = StaffSummarySerializer(data)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Search staff by name, employee ID, or email",
        manual_parameters=[
            openapi.Parameter('q', openapi.IN_QUERY, description="Search query", type=openapi.TYPE_STRING)
        ],
        responses={200: StaffSerializer(many=True)}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAdminOnly])
    def search(self, request):
        """Search staff by name, employee ID, or email"""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response(
                {'error': 'Search query parameter "q" is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        staff = Staff.objects.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(employee_id__icontains=query) |
            Q(user__email__icontains=query)
        )
        
        serializer = StaffSerializer(staff, many=True)
        return Response({
            'count': staff.count(),
            'results': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get staff by department",
        responses={200: StaffSerializer(many=True)}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def by_department(self, request):
        """Get staff grouped by department"""
        department = request.query_params.get('department')
        
        if not department:
            # Return all departments with counts
            result = {}
            for dept_code, dept_name in Staff.DEPARTMENT_CHOICES:
                staff = Staff.objects.filter(department=dept_code, is_active=True)
                if staff.exists():
                    result[dept_name] = {
                        'count': staff.count(),
                        'staff': StaffSerializer(staff, many=True).data
                    }
            return Response(result)
        
        # Return specific department
        staff = Staff.objects.filter(department=department, is_active=True)
        serializer = StaffSerializer(staff, many=True)
        return Response({
            'department': department,
            'count': staff.count(),
            'staff': serializer.data
        })
    
    @swagger_auto_schema(
        operation_description="Get students by course with capacity information",
        manual_parameters=[
            openapi.Parameter('course', openapi.IN_QUERY, description="Course name or code", type=openapi.TYPE_STRING)
        ],
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'course': openapi.Schema(type=openapi.TYPE_STRING),
                'total_capacity': openapi.Schema(type=openapi.TYPE_INTEGER),
                'enrolled_students': openapi.Schema(type=openapi.TYPE_INTEGER),
                'available_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                'students': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def students_by_course(self, request):
        """Get students enrolled in a specific course with capacity info"""
        course_query = request.query_params.get('course')
        
        if not course_query:
            # Return all courses with student counts
            courses = Course.objects.filter(is_active=True)
            result = []
            
            for course in courses:
                enrolled = Student.objects.filter(
                    course_applied=course.course_name,
                    is_active=True
                ).count()
                
                result.append({
                    'course_name': course.course_name,
                    'course_code': course.course_code,
                    'total_capacity': course.total_seats,
                    'enrolled_students': enrolled,
                    'available_seats': course.total_seats - enrolled,
                    'department': course.get_department_display()
                })
            
            return Response({
                'total_courses': len(result),
                'courses': result
            })
        
        # Get specific course
        try:
            course = Course.objects.get(
                Q(course_name__icontains=course_query) | Q(course_code__icontains=course_query),
                is_active=True
            )
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Course.MultipleObjectsReturned:
            return Response(
                {'error': 'Multiple courses found. Please be more specific.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get students in this course
        students = Student.objects.filter(
            course_applied=course.course_name,
            is_active=True
        ).select_related('user')
        
        students_data = []
        for student in students:
            students_data.append({
                'erp_id': student.user.erp_id,
                'name': f"{student.first_name} {student.last_name}",
                'email': student.user.email,
                'phone': student.user.phone_number,
                'admission_status': student.get_admission_status_display(),
                'entrance_exam_score': float(student.entrance_exam_score) if student.entrance_exam_score else None,
                'video_interview_score': float(student.video_interview_score) if student.video_interview_score else None,
                'hostel_status': student.get_hostel_status_display(),
                'payment_status': student.get_payment_status_display()
            })
        
        return Response({
            'course': course.course_name,
            'course_code': course.course_code,
            'department': course.get_department_display(),
            'total_capacity': course.total_seats,
            'enrolled_students': students.count(),
            'available_seats': course.total_seats - students.count(),
            'students': students_data
        })
    
    @swagger_auto_schema(
        operation_description="Filter students by marks range",
        manual_parameters=[
            openapi.Parameter('exam_type', openapi.IN_QUERY, description="Exam type: entrance or interview", type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('min_marks', openapi.IN_QUERY, description="Minimum marks", type=openapi.TYPE_NUMBER),
            openapi.Parameter('max_marks', openapi.IN_QUERY, description="Maximum marks", type=openapi.TYPE_NUMBER),
            openapi.Parameter('course', openapi.IN_QUERY, description="Filter by course", type=openapi.TYPE_STRING)
        ],
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'count': openapi.Schema(type=openapi.TYPE_INTEGER),
                'filters': openapi.Schema(type=openapi.TYPE_OBJECT),
                'students': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def students_by_marks(self, request):
        """Filter students by marks range (80+, 50-80, etc.)"""
        exam_type = request.query_params.get('exam_type', 'entrance')  # entrance or interview
        min_marks = request.query_params.get('min_marks')
        max_marks = request.query_params.get('max_marks')
        course_filter = request.query_params.get('course')
        
        # Validate exam type
        if exam_type not in ['entrance', 'interview']:
            return Response(
                {'error': 'exam_type must be either "entrance" or "interview"'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Base queryset
        students = Student.objects.filter(is_active=True).select_related('user')
        
        # Filter by exam type and marks
        if exam_type == 'entrance':
            score_field = 'entrance_exam_score'
            if min_marks:
                students = students.filter(entrance_exam_score__gte=float(min_marks))
            if max_marks:
                students = students.filter(entrance_exam_score__lte=float(max_marks))
            students = students.exclude(entrance_exam_score__isnull=True)
        else:  # interview
            score_field = 'video_interview_score'
            if min_marks:
                students = students.filter(video_interview_score__gte=float(min_marks))
            if max_marks:
                students = students.filter(video_interview_score__lte=float(max_marks))
            students = students.exclude(video_interview_score__isnull=True)
        
        # Filter by course if provided
        if course_filter:
            students = students.filter(course_applied__icontains=course_filter)
        
        # Prepare response
        students_data = []
        for student in students:
            score = getattr(student, score_field)
            students_data.append({
                'erp_id': student.user.erp_id,
                'name': f"{student.first_name} {student.last_name}",
                'email': student.user.email,
                'course': student.course_applied,
                f'{exam_type}_score': float(score) if score else None,
                'entrance_exam_score': float(student.entrance_exam_score) if student.entrance_exam_score else None,
                'video_interview_score': float(student.video_interview_score) if student.video_interview_score else None,
                'admission_status': student.get_admission_status_display(),
                'hostel_status': student.get_hostel_status_display()
            })
        
        # Sort by score descending
        students_data.sort(key=lambda x: x[f'{exam_type}_score'] or 0, reverse=True)
        
        return Response({
            'count': len(students_data),
            'filters': {
                'exam_type': exam_type,
                'min_marks': min_marks,
                'max_marks': max_marks,
                'course': course_filter
            },
            'students': students_data
        })
    
    @swagger_auto_schema(
        operation_description="Get students with high marks (80+), medium (50-80), low (<50)",
        manual_parameters=[
            openapi.Parameter('category', openapi.IN_QUERY, description="Category: high (80+), medium (50-80), low (<50)", type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('exam_type', openapi.IN_QUERY, description="Exam type: entrance or interview", type=openapi.TYPE_STRING)
        ],
        responses={200: openapi.Schema(type=openapi.TYPE_OBJECT)}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def students_by_performance(self, request):
        """Get students categorized by performance (high/medium/low)"""
        category = request.query_params.get('category')
        exam_type = request.query_params.get('exam_type', 'entrance')
        
        if not category:
            return Response(
                {'error': 'category parameter is required (high, medium, or low)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if category not in ['high', 'medium', 'low']:
            return Response(
                {'error': 'category must be one of: high, medium, low'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if exam_type not in ['entrance', 'interview']:
            return Response(
                {'error': 'exam_type must be either "entrance" or "interview"'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Define mark ranges
        if category == 'high':
            min_marks = 80
            max_marks = 100
        elif category == 'medium':
            min_marks = 50
            max_marks = 80
        else:  # low
            min_marks = 0
            max_marks = 50
        
        # Use the students_by_marks logic
        request.query_params._mutable = True
        request.query_params['min_marks'] = min_marks
        request.query_params['max_marks'] = max_marks
        request.query_params['exam_type'] = exam_type
        request.query_params._mutable = False
        
        return self.students_by_marks(request)
    
    @swagger_auto_schema(
        operation_description="Create a meeting event in Google Calendar",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['title', 'start_time', 'end_time'],
            properties={
                'title': openapi.Schema(type=openapi.TYPE_STRING, description='Meeting title'),
                'description': openapi.Schema(type=openapi.TYPE_STRING, description='Meeting description'),
                'start_time': openapi.Schema(type=openapi.TYPE_STRING, format='date-time', description='Start time (ISO format)'),
                'end_time': openapi.Schema(type=openapi.TYPE_STRING, format='date-time', description='End time (ISO format)'),
                'attendees': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING), description='List of attendee emails'),
                'location': openapi.Schema(type=openapi.TYPE_STRING, description='Meeting location'),
            }
        ),
        responses={200: openapi.Schema(type=openapi.TYPE_OBJECT)}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def schedule_meeting(self, request):
        """Schedule a meeting using Google Calendar"""
        try:
            title = request.data.get('title')
            description = request.data.get('description', '')
            start_time_str = request.data.get('start_time')
            end_time_str = request.data.get('end_time')
            attendees = request.data.get('attendees', [])
            location = request.data.get('location', '')
            
            if not all([title, start_time_str, end_time_str]):
                return Response(
                    {'error': 'title, start_time, and end_time are required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Parse datetime
            try:
                start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
                end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
            except ValueError as e:
                return Response(
                    {'error': f'Invalid datetime format: {str(e)}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create calendar event
            calendar_service = GoogleCalendarService()
            event = calendar_service.create_event(
                summary=title,
                description=description,
                start_time=start_time,
                end_time=end_time,
                attendees=attendees,
                location=location
            )
            
            if event:
                return Response({
                    'message': 'Meeting scheduled successfully',
                    'event_id': event.get('id'),
                    'event_link': event.get('htmlLink'),
                    'start_time': start_time.isoformat(),
                    'end_time': end_time.isoformat()
                })
            else:
                return Response(
                    {'error': 'Failed to create calendar event. Please check Google Calendar configuration.'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        except Exception as e:
            logger.error(f"Error scheduling meeting: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="List upcoming meetings from Google Calendar",
        manual_parameters=[
            openapi.Parameter('max_results', openapi.IN_QUERY, description="Maximum number of events", type=openapi.TYPE_INTEGER)
        ],
        responses={200: openapi.Schema(type=openapi.TYPE_OBJECT)}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStaffOrAdmin])
    def list_meetings(self, request):
        """List upcoming meetings from Google Calendar"""
        try:
            max_results = int(request.query_params.get('max_results', 10))
            
            calendar_service = GoogleCalendarService()
            events = calendar_service.list_events(max_results=max_results)
            
            meetings = []
            for event in events:
                meetings.append({
                    'id': event.get('id'),
                    'title': event.get('summary'),
                    'description': event.get('description', ''),
                    'start_time': event.get('start', {}).get('dateTime'),
                    'end_time': event.get('end', {}).get('dateTime'),
                    'location': event.get('location', ''),
                    'attendees': [a.get('email') for a in event.get('attendees', [])],
                    'link': event.get('htmlLink')
                })
            
            return Response({
                'count': len(meetings),
                'meetings': meetings
            })
        
        except Exception as e:
            logger.error(f"Error listing meetings: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Create attendance sheet in Google Sheets for a course",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['course'],
            properties={
                'course': openapi.Schema(type=openapi.TYPE_STRING, description='Course name or code'),
                'spreadsheet_id': openapi.Schema(type=openapi.TYPE_STRING, description='Existing spreadsheet ID (optional)'),
            }
        ),
        responses={200: openapi.Schema(type=openapi.TYPE_OBJECT)}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def create_attendance_sheet(self, request):
        """Create attendance sheet in Google Sheets for a course"""
        try:
            course_query = request.data.get('course')
            spreadsheet_id = request.data.get('spreadsheet_id')
            
            if not course_query:
                return Response(
                    {'error': 'course parameter is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get course
            try:
                course = Course.objects.get(
                    Q(course_name__icontains=course_query) | Q(course_code__icontains=course_query),
                    is_active=True
                )
            except Course.DoesNotExist:
                return Response(
                    {'error': 'Course not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get students
            students = Student.objects.filter(
                course_applied=course.course_name,
                is_active=True
            ).select_related('user')
            
            students_data = [
                {
                    'erp_id': s.user.erp_id,
                    'name': f"{s.first_name} {s.last_name}"
                }
                for s in students
            ]
            
            # Create or use existing spreadsheet
            sheets_service = GoogleSheetsService()
            
            if not spreadsheet_id:
                spreadsheet = sheets_service.create_spreadsheet(
                    f"Attendance - {course.course_name}"
                )
                if spreadsheet:
                    spreadsheet_id = spreadsheet.get('spreadsheetId')
                else:
                    return Response(
                        {'error': 'Failed to create spreadsheet. Please check Google Sheets configuration.'},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )
            
            # Create attendance sheet
            success = sheets_service.create_attendance_sheet(
                spreadsheet_id,
                course.course_code,
                students_data
            )
            
            if success:
                return Response({
                    'message': 'Attendance sheet created successfully',
                    'spreadsheet_id': spreadsheet_id,
                    'spreadsheet_url': f'https://docs.google.com/spreadsheets/d/{spreadsheet_id}',
                    'course': course.course_name,
                    'student_count': len(students_data)
                })
            else:
                return Response(
                    {'error': 'Failed to create attendance sheet'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        except Exception as e:
            logger.error(f"Error creating attendance sheet: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Create marks sheet in Google Sheets for a course",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['course'],
            properties={
                'course': openapi.Schema(type=openapi.TYPE_STRING, description='Course name or code'),
                'spreadsheet_id': openapi.Schema(type=openapi.TYPE_STRING, description='Existing spreadsheet ID (optional)'),
            }
        ),
        responses={200: openapi.Schema(type=openapi.TYPE_OBJECT)}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def create_marks_sheet(self, request):
        """Create marks sheet in Google Sheets for a course"""
        try:
            course_query = request.data.get('course')
            spreadsheet_id = request.data.get('spreadsheet_id')
            
            if not course_query:
                return Response(
                    {'error': 'course parameter is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get course
            try:
                course = Course.objects.get(
                    Q(course_name__icontains=course_query) | Q(course_code__icontains=course_query),
                    is_active=True
                )
            except Course.DoesNotExist:
                return Response(
                    {'error': 'Course not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get students
            students = Student.objects.filter(
                course_applied=course.course_name,
                is_active=True
            ).select_related('user')
            
            students_data = [
                {
                    'erp_id': s.user.erp_id,
                    'name': f"{s.first_name} {s.last_name}"
                }
                for s in students
            ]
            
            # Get subjects
            subjects = Subject.objects.filter(
                course=course,
                is_active=True
            ).order_by('semester', 'subject_name')
            
            subject_names = [f"{s.subject_code} - {s.subject_name}" for s in subjects]
            
            # Create or use existing spreadsheet
            sheets_service = GoogleSheetsService()
            
            if not spreadsheet_id:
                spreadsheet = sheets_service.create_spreadsheet(
                    f"Marks - {course.course_name}"
                )
                if spreadsheet:
                    spreadsheet_id = spreadsheet.get('spreadsheetId')
                else:
                    return Response(
                        {'error': 'Failed to create spreadsheet. Please check Google Sheets configuration.'},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )
            
            # Create marks sheet
            success = sheets_service.create_marks_sheet(
                spreadsheet_id,
                course.course_code,
                students_data,
                subject_names
            )
            
            if success:
                return Response({
                    'message': 'Marks sheet created successfully',
                    'spreadsheet_id': spreadsheet_id,
                    'spreadsheet_url': f'https://docs.google.com/spreadsheets/d/{spreadsheet_id}',
                    'course': course.course_name,
                    'student_count': len(students_data),
                    'subject_count': len(subject_names)
                })
            else:
                return Response(
                    {'error': 'Failed to create marks sheet'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        except Exception as e:
            logger.error(f"Error creating marks sheet: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

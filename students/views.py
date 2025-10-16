from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import razorpay
import hmac
import hashlib
import logging

from .models import Student, Transaction, HostelApplication
from allocations.models import Course, Subject, CourseStaff
from .serializers import (
    StudentSerializer, AdmissionFormSerializer, StudentStatusSerializer,
    HostelApplicationSerializer, TransactionSerializer,
    PaymentInitiateSerializer, PaymentVerifySerializer
)
from .utils import (
    send_admission_confirmation_email, send_payment_success_email,
    send_payment_failed_email, send_refund_confirmation_email,
    send_parent_admission_notification, send_parent_progress_report,
    send_hostel_application_email, calculate_payment_summary,
    get_due_payments_list
)

logger = logging.getLogger('students')

class IsStudent(permissions.BasePermission):
    """Custom permission to only allow students to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role == 'student'


class IsStaffOrAdmin(permissions.BasePermission):
    """Custom permission to only allow staff or admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role in ['staff', 'admin']


class StudentViewSet(viewsets.ModelViewSet):
    """ViewSet for Student CRUD operations"""
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        # Handle Swagger schema generation
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return Student.objects.none()
        
        if user.user_role == 'student':
            # Students can only see their own profile
            return Student.objects.filter(user=user)
        elif user.user_role in ['staff', 'admin']:
            # Staff and admin can see all students
            return Student.objects.all()
        return Student.objects.none()
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action == 'list':
            return [IsStaffOrAdmin()]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="Get current student's profile",
        responses={200: StudentSerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def me(self, request):
        """Get current student's profile"""
        try:
            student = request.user.student_profile
            serializer = self.get_serializer(student)
            return Response(serializer.data)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @swagger_auto_schema(
        operation_description="Check student status, eligibility, and validity",
        responses={200: StudentStatusSerializer()}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def status(self, request):
        """Check student status, eligibility, and validity"""
        try:
            student = request.user.student_profile
            serializer = StudentStatusSerializer(student)
            return Response(serializer.data)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    @swagger_auto_schema(
        operation_description="Submit admission form",
        request_body=AdmissionFormSerializer,
        responses={201: AdmissionFormSerializer()}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStudent])
    def submit_admission(self, request):
        """Submit admission form - only for students"""
        try:
            # Check if student profile already exists
            if hasattr(request.user, 'student_profile'):
                student = request.user.student_profile
                serializer = AdmissionFormSerializer(student, data=request.data, partial=True)
            else:
                serializer = AdmissionFormSerializer(data=request.data)
            
            if serializer.is_valid():
                if hasattr(request.user, 'student_profile'):
                    serializer.save()
                else:
                    serializer.save(user=request.user)
                
                logger.info(f"Admission form submitted by {request.user.erp_id}")
                
                # Send confirmation email using utils
                student_obj = request.user.student_profile if hasattr(request.user, 'student_profile') else serializer.instance
                send_admission_confirmation_email(student_obj, request.user.email)
                
                return Response(
                    {
                        'message': 'Admission form submitted successfully',
                        'data': serializer.data
                    },
                    status=status.HTTP_201_CREATED
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error submitting admission form: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get course staff list for student's course",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'course': openapi.Schema(type=openapi.TYPE_STRING),
                'staff_count': openapi.Schema(type=openapi.TYPE_INTEGER),
                'staff': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def course_staff(self, request):
        """Get list of staff teaching in student's course"""
        try:
            student = request.user.student_profile
            
            if not student.course_applied:
                return Response(
                    {'error': 'No course applied yet'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get course
            try:
                course = Course.objects.get(course_name=student.course_applied)
            except Course.DoesNotExist:
                return Response(
                    {'error': 'Course not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get staff assigned to this course
            course_staff = CourseStaff.objects.filter(
                course=course,
                is_active=True
            ).select_related('staff', 'subject')
            
            staff_list = []
            for assignment in course_staff:
                staff_data = {
                    'staff_name': f"{assignment.staff.first_name} {assignment.staff.last_name}",
                    'employee_id': assignment.staff.employee_id,
                    'designation': assignment.staff.get_designation_display(),
                    'department': assignment.staff.get_department_display(),
                    'role': assignment.get_role_display(),
                    'email': assignment.staff.user.email,
                    'phone': assignment.staff.user.phone_number,
                }
                
                if assignment.subject:
                    staff_data['subject'] = assignment.subject.subject_name
                    staff_data['subject_code'] = assignment.subject.subject_code
                else:
                    staff_data['subject'] = 'Course Coordinator'
                    staff_data['subject_code'] = course.course_code
                
                staff_list.append(staff_data)
            
            return Response({
                'course': course.course_name,
                'course_code': course.course_code,
                'staff_count': len(staff_list),
                'staff': staff_list
            })
        
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error fetching course staff: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get subjects and their codes for student's course",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'course': openapi.Schema(type=openapi.TYPE_STRING),
                'total_subjects': openapi.Schema(type=openapi.TYPE_INTEGER),
                'subjects': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT))
            }
        )}
    )
    @action(detail=False, methods=['get'], permission_classes=[IsStudent])
    def course_subjects(self, request):
        """Get list of subjects for student's course"""
        try:
            student = request.user.student_profile
            
            if not student.course_applied:
                return Response(
                    {'error': 'No course applied yet'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get course
            try:
                course = Course.objects.get(course_name=student.course_applied)
            except Course.DoesNotExist:
                return Response(
                    {'error': 'Course not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get subjects for this course
            subjects = Subject.objects.filter(
                course=course,
                is_active=True
            ).order_by('semester', 'subject_name')
            
            # Group by semester
            subjects_by_semester = {}
            for subject in subjects:
                semester = f"Semester {subject.semester}"
                if semester not in subjects_by_semester:
                    subjects_by_semester[semester] = []
                
                # Get staff teaching this subject
                subject_staff = CourseStaff.objects.filter(
                    subject=subject,
                    is_active=True
                ).select_related('staff')
                
                professors = [
                    {
                        'name': f"{cs.staff.first_name} {cs.staff.last_name}",
                        'employee_id': cs.staff.employee_id,
                        'role': cs.get_role_display()
                    }
                    for cs in subject_staff
                ]
                
                subjects_by_semester[semester].append({
                    'subject_name': subject.subject_name,
                    'subject_code': subject.subject_code,
                    'credits': subject.credits,
                    'description': subject.description,
                    'professors': professors
                })
            
            return Response({
                'course': course.course_name,
                'course_code': course.course_code,
                'total_subjects': subjects.count(),
                'subjects_by_semester': subjects_by_semester
            })
        
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error fetching course subjects: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Send admission notification to parent email (Staff/Admin only)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'student_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='Student ID'),
                'parent_email': openapi.Schema(type=openapi.TYPE_STRING, description='Parent email address'),
            },
            required=['student_id', 'parent_email']
        ),
        responses={200: 'Parent notification sent successfully'}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def send_parent_notification(self, request):
        """Send admission notification to parent when student passes entrance and gets admission"""
        try:
            student_id = request.data.get('student_id')
            parent_email = request.data.get('parent_email')
            
            if not student_id or not parent_email:
                return Response(
                    {'error': 'student_id and parent_email are required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                student = Student.objects.get(id=student_id)
            except Student.DoesNotExist:
                return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)
            
            # Check if student has passed entrance and is admitted
            if not student.entrance_exam_passed:
                return Response(
                    {'error': 'Student has not passed the entrance exam yet'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if student.admission_status not in ['admitted', 'entrance_exam_passed', 'video_interview_passed', 'counseling_passed']:
                return Response(
                    {'error': 'Student is not in admitted status'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Update parent email in student profile
            student.parent_email = parent_email
            student.save()
            
            # Send notification
            success = send_parent_admission_notification(student, parent_email)
            
            if success:
                logger.info(f"Parent notification sent to {parent_email} for student {student.user.erp_id}")
                return Response({
                    'message': 'Parent notification sent successfully',
                    'student_erp_id': student.user.erp_id,
                    'parent_email': parent_email
                })
            else:
                return Response(
                    {'error': 'Failed to send email. Please check the email address and try again.'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        except Exception as e:
            logger.error(f"Error sending parent notification: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Send progress report to parent (Staff/Admin only)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'student_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='Student ID'),
                'attendance_percentage': openapi.Schema(type=openapi.TYPE_NUMBER, description='Attendance percentage'),
                'include_results': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Include results summary'),
            },
            required=['student_id']
        ),
        responses={200: 'Progress report sent successfully'}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def send_progress_report(self, request):
        """Send progress report to parent with attendance and results"""
        try:
            student_id = request.data.get('student_id')
            attendance_percentage = request.data.get('attendance_percentage')
            include_results = request.data.get('include_results', True)
            
            if not student_id:
                return Response({'error': 'student_id is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                student = Student.objects.get(id=student_id)
            except Student.DoesNotExist:
                return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if not student.parent_email:
                return Response(
                    {'error': 'Parent email not found. Please add parent email first.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get results summary if requested
            results_summary = None
            if include_results:
                from results.models import StudentResult
                results = StudentResult.objects.filter(student=student, is_published=True)
                
                if results.exists():
                    total_percentage = sum(
                        (float(r.total_marks) / 500) * 100 if r.total_marks else 0
                        for r in results
                    )
                    avg_percentage = round(total_percentage / results.count(), 2)
                    
                    # Determine grade
                    if avg_percentage >= 90:
                        grade = 'A+'
                    elif avg_percentage >= 80:
                        grade = 'A'
                    elif avg_percentage >= 70:
                        grade = 'B+'
                    elif avg_percentage >= 60:
                        grade = 'B'
                    elif avg_percentage >= 50:
                        grade = 'C'
                    elif avg_percentage >= 40:
                        grade = 'D'
                    else:
                        grade = 'F'
                    
                    results_summary = {
                        'total_subjects': Subject.objects.filter(
                            course__course_name=student.course_applied,
                            is_active=True
                        ).count(),
                        'results_published': results.count(),
                        'average_percentage': avg_percentage,
                        'overall_grade': grade
                    }
            
            # Send progress report
            success = send_parent_progress_report(
                student,
                student.parent_email,
                attendance_percentage,
                results_summary
            )
            
            if success:
                logger.info(f"Progress report sent to {student.parent_email} for student {student.user.erp_id}")
                return Response({
                    'message': 'Progress report sent successfully',
                    'student_erp_id': student.user.erp_id,
                    'parent_email': student.parent_email
                })
            else:
                return Response(
                    {'error': 'Failed to send email. Please try again.'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        except Exception as e:
            logger.error(f"Error sending progress report: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class HostelApplicationViewSet(viewsets.ModelViewSet):
    """ViewSet for Hostel Application"""
    queryset = HostelApplication.objects.all()
    serializer_class = HostelApplicationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter queryset based on user role"""
        user = self.request.user
        
        # Handle Swagger schema generation
        if not user.is_authenticated or not hasattr(user, 'user_role'):
            return HostelApplication.objects.none()
        
        if user.user_role == 'student':
            # Students can only see their own applications
            return HostelApplication.objects.filter(student__user=user)
        elif user.user_role in ['staff', 'admin']:
            # Staff and admin can see all applications
            return HostelApplication.objects.all()
        return HostelApplication.objects.none()
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['create']:
            return [IsStudent()]
        return super().get_permissions()
    
    def perform_create(self, serializer):
        """Override to add student and validation logic"""
        student = self.request.user.student_profile
        
        # Check if student is eligible
        if not student.is_eligible_for_hostel():
            raise permissions.PermissionDenied({
                'error': 'You are not qualified for hostel',
                'message': 'You must pass entrance exam, video interview, and counseling to apply for hostel',
                'entrance_exam_passed': student.entrance_exam_passed,
                'video_interview_passed': student.video_interview_passed,
                'counseling_passed': student.counseling_passed
            })
        
        # Check if already applied
        if HostelApplication.objects.filter(student=student, status='pending').exists():
            raise permissions.PermissionDenied('You have already submitted a hostel application')
        
        serializer.save(student=student)
        
        # Update hostel status
        student.hostel_status = 'applied'
        student.save()
        
        logger.info(f"Hostel application submitted by {self.request.user.erp_id}")
        
        # Send confirmation email using utils
        send_hostel_application_email(student, self.request.user.email)


# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


class PaymentViewSet(viewsets.ViewSet):
    """ViewSet for payment operations"""
    permission_classes = [IsStudent]
    
    @swagger_auto_schema(
        operation_description="Initiate payment for fee",
        request_body=PaymentInitiateSerializer,
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'order_id': openapi.Schema(type=openapi.TYPE_STRING),
                'amount': openapi.Schema(type=openapi.TYPE_NUMBER),
                'currency': openapi.Schema(type=openapi.TYPE_STRING),
                'razorpay_key': openapi.Schema(type=openapi.TYPE_STRING),
            }
        )}
    )
    @action(detail=False, methods=['post'])
    def initiate(self, request):
        """Initiate payment for fee"""
        try:
            student = request.user.student_profile
            
            serializer = PaymentInitiateSerializer(data=request.data, context={'request': request})
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            amount = float(serializer.validated_data['amount'])
            description = serializer.validated_data.get('description', 'Fee Payment')
            
            # Create Razorpay order
            amount_in_paise = int(amount * 100)  # Convert to paise
            
            order_data = {
                'amount': amount_in_paise,
                'currency': 'INR',
                'receipt': f'receipt_{student.user.erp_id}_{Transaction.objects.count() + 1}',
                'notes': {
                    'student_id': str(student.id),
                    'erp_id': student.user.erp_id,
                    'description': description
                }
            }
            
            razorpay_order = razorpay_client.order.create(data=order_data)
            
            # Create transaction record
            transaction = Transaction.objects.create(
                student=student,
                razorpay_order_id=razorpay_order['id'],
                amount=amount,
                currency='INR',
                description=description,
                receipt=order_data['receipt'],
                status='initiated'
            )
            
            logger.info(f"Payment initiated by {request.user.erp_id} - Order ID: {razorpay_order['id']}")
            
            return Response({
                'order_id': razorpay_order['id'],
                'amount': amount,
                'currency': 'INR',
                'razorpay_key': settings.RAZORPAY_KEY_ID,
                'student_name': f"{student.first_name} {student.last_name}",
                'student_email': request.user.email,
                'student_phone': request.user.phone_number or '',
            })
        except Student.DoesNotExist:
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error initiating payment: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


    @swagger_auto_schema(
        operation_description="Verify payment after successful transaction",
        request_body=PaymentVerifySerializer,
        responses={200: openapi.Response('Payment verified successfully')}
    )
    @action(detail=False, methods=['post'])
    def verify(self, request):
        """Verify payment after successful transaction"""
        try:
            student = request.user.student_profile
            
            serializer = PaymentVerifySerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            razorpay_order_id = serializer.validated_data['razorpay_order_id']
            razorpay_payment_id = serializer.validated_data['razorpay_payment_id']
            razorpay_signature = serializer.validated_data['razorpay_signature']
            
            # Verify signature
            generated_signature = hmac.new(
                settings.RAZORPAY_KEY_SECRET.encode(),
                f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
                hashlib.sha256
            ).hexdigest()
            
            if generated_signature != razorpay_signature:
                logger.warning(f"Payment verification failed for {request.user.erp_id}")
                return Response({'error': 'Payment verification failed'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Update transaction
            try:
                transaction = Transaction.objects.get(razorpay_order_id=razorpay_order_id)
                transaction.razorpay_payment_id = razorpay_payment_id
                transaction.razorpay_signature = razorpay_signature
                transaction.status = 'success'
                transaction.save()
                
                # Update student payment status
                student.amount_paid += transaction.amount
                if student.amount_paid >= student.total_fee:
                    student.payment_status = 'completed'
                else:
                    student.payment_status = 'partial'
                student.save()
                
                logger.info(f"Payment verified for {request.user.erp_id} - Payment ID: {razorpay_payment_id}")
                
                # Send confirmation email using utils
                send_payment_success_email(student, transaction, request.user.email)
                
                return Response({
                    'message': 'Payment verified successfully',
                    'transaction_id': razorpay_payment_id,
                    'amount_paid': float(transaction.amount),
                    'total_paid': float(student.amount_paid),
                    'remaining_fee': float(student.get_remaining_fee()),
                    'payment_status': student.payment_status
                })
            except Transaction.DoesNotExist:
                return Response({'error': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error verifying payment: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @swagger_auto_schema(
        operation_description="Get payment history of student",
        responses={200: TransactionSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get payment history of student"""
        try:
            student = request.user.student_profile
            transactions = Transaction.objects.filter(student=student)
            serializer = TransactionSerializer(transactions, many=True)
            return Response({
                'transactions': serializer.data,
                'total_paid': float(student.amount_paid),
                'total_fee': float(student.total_fee),
                'remaining_fee': float(student.get_remaining_fee()),
                'payment_status': student.payment_status
            })
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching payment history: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get comprehensive payment summary including all transaction statistics",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'total_fee': openapi.Schema(type=openapi.TYPE_NUMBER),
                'amount_paid': openapi.Schema(type=openapi.TYPE_NUMBER),
                'remaining_fee': openapi.Schema(type=openapi.TYPE_NUMBER),
                'payment_status': openapi.Schema(type=openapi.TYPE_STRING),
                'total_transactions': openapi.Schema(type=openapi.TYPE_INTEGER),
                'successful_payments': openapi.Schema(type=openapi.TYPE_INTEGER),
                'failed_payments': openapi.Schema(type=openapi.TYPE_INTEGER),
                'pending_payments': openapi.Schema(type=openapi.TYPE_INTEGER),
                'refunded_payments': openapi.Schema(type=openapi.TYPE_INTEGER),
            }
        )}
    )
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get comprehensive payment summary"""
        try:
            student = request.user.student_profile
            summary = calculate_payment_summary(student)
            return Response(summary)
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching payment summary: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get list of due payments",
        responses={200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'total_due': openapi.Schema(type=openapi.TYPE_NUMBER),
                'due_payments': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_OBJECT)),
            }
        )}
    )
    @action(detail=False, methods=['get'])
    def due_payments(self, request):
        """Get list of due payments for the student"""
        try:
            student = request.user.student_profile
            due_list = get_due_payments_list(student)
            
            return Response({
                'total_due': float(student.get_remaining_fee()),
                'payment_status': student.payment_status,
                'due_payments': due_list
            })
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching due payments: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get successful payment transactions",
        responses={200: TransactionSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def successful_payments(self, request):
        """Get list of successful payment transactions"""
        try:
            student = request.user.student_profile
            transactions = Transaction.objects.filter(student=student, status='success')
            serializer = TransactionSerializer(transactions, many=True)
            
            total_successful = sum(float(t.amount) for t in transactions)
            
            return Response({
                'count': transactions.count(),
                'total_amount': total_successful,
                'transactions': serializer.data
            })
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching successful payments: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Get failed payment transactions",
        responses={200: TransactionSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def failed_payments(self, request):
        """Get list of failed payment transactions"""
        try:
            student = request.user.student_profile
            transactions = Transaction.objects.filter(student=student, status='failed')
            serializer = TransactionSerializer(transactions, many=True)
            
            return Response({
                'count': transactions.count(),
                'transactions': serializer.data,
                'message': 'These payments were not successful. Please try again or contact support.'
            })
        except Student.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching failed payments: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Mark a payment as failed (Staff/Admin only)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'transaction_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='Transaction ID'),
                'reason': openapi.Schema(type=openapi.TYPE_STRING, description='Reason for failure'),
            },
            required=['transaction_id']
        ),
        responses={200: 'Payment marked as failed'}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def mark_failed(self, request):
        """Mark a payment as failed (Staff/Admin only)"""
        try:
            transaction_id = request.data.get('transaction_id')
            reason = request.data.get('reason', 'Payment processing failed')
            
            if not transaction_id:
                return Response({'error': 'transaction_id is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                transaction = Transaction.objects.get(id=transaction_id)
            except Transaction.DoesNotExist:
                return Response({'error': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)
            
            # Update transaction status
            transaction.status = 'failed'
            transaction.description = f"{transaction.description} - Failed: {reason}"
            transaction.save()
            
            logger.info(f"Transaction {transaction_id} marked as failed by {request.user.erp_id}")
            
            # Send failure email
            send_payment_failed_email(transaction.student, transaction, transaction.student.user.email)
            
            return Response({
                'message': 'Payment marked as failed successfully',
                'transaction_id': transaction_id,
                'status': 'failed'
            })
        except Exception as e:
            logger.error(f"Error marking payment as failed: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @swagger_auto_schema(
        operation_description="Process refund for a payment (Staff/Admin only)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'transaction_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='Transaction ID'),
                'reason': openapi.Schema(type=openapi.TYPE_STRING, description='Reason for refund'),
            },
            required=['transaction_id']
        ),
        responses={200: 'Refund processed successfully'}
    )
    @action(detail=False, methods=['post'], permission_classes=[IsStaffOrAdmin])
    def process_refund(self, request):
        """Process refund for a payment (Staff/Admin only)"""
        try:
            transaction_id = request.data.get('transaction_id')
            reason = request.data.get('reason', 'Refund requested')
            
            if not transaction_id:
                return Response({'error': 'transaction_id is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                transaction = Transaction.objects.get(id=transaction_id)
            except Transaction.DoesNotExist:
                return Response({'error': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if transaction.status != 'success':
                return Response(
                    {'error': 'Only successful payments can be refunded'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Update transaction status
            transaction.status = 'refunded'
            transaction.description = f"{transaction.description} - Refunded: {reason}"
            transaction.save()
            
            # Update student payment status
            student = transaction.student
            student.amount_paid -= transaction.amount
            if student.amount_paid < student.total_fee:
                student.payment_status = 'partial' if student.amount_paid > 0 else 'pending'
            student.save()
            
            logger.info(f"Refund processed for transaction {transaction_id} by {request.user.erp_id}")
            
            # Send refund confirmation email
            send_refund_confirmation_email(student, transaction, student.user.email)
            
            return Response({
                'message': 'Refund processed successfully',
                'transaction_id': transaction_id,
                'refund_amount': float(transaction.amount),
                'student_remaining_fee': float(student.get_remaining_fee())
            })
        except Exception as e:
            logger.error(f"Error processing refund: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

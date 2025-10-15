from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from django.core.mail import send_mail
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
                
                # Send confirmation email
                try:
                    send_mail(
                        subject='Admission Form Submitted Successfully',
                        message=f'Dear {serializer.validated_data["first_name"]},\n\nYour admission form has been submitted successfully. We will review your application and get back to you soon.\n\nBest Regards,\nERP Team',
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[request.user.email],
                        fail_silently=True,
                    )
                except Exception as e:
                    logger.error(f"Failed to send email: {str(e)}")
                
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
        
        # Send confirmation email
        try:
            send_mail(
                subject='Hostel Application Submitted',
                message=f'Dear {student.first_name},\n\nYour hostel application has been submitted successfully. We will review your application and get back to you soon.\n\nBest Regards,\nERP Team',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.request.user.email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")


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
                
                # Send confirmation email
                try:
                    send_mail(
                        subject='Payment Successful',
                        message=f'Dear {student.first_name},\n\nYour payment of ₹{transaction.amount} has been received successfully.\n\nTransaction ID: {razorpay_payment_id}\nRemaining Fee: ₹{student.get_remaining_fee()}\n\nBest Regards,\nERP Team',
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[request.user.email],
                        fail_silently=True,
                    )
                except Exception as e:
                    logger.error(f"Failed to send email: {str(e)}")
                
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

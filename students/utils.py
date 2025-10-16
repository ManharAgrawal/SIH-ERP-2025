"""
Utility functions for students app
Contains helper functions for email notifications, payment processing, and other reusable logic
"""

from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import logging

logger = logging.getLogger('students')


def send_admission_confirmation_email(student, user_email):
    """Send admission confirmation email to student"""
    try:
        subject = 'Admission Form Submitted Successfully'
        message = f"""
Dear {student.first_name},

Your admission form has been submitted successfully. We will review your application and get back to you soon.

Application Details:
- Name: {student.first_name} {student.last_name}
- Course Applied: {student.course_applied or 'Not specified'}
- ERP ID: {student.user.erp_id}

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=True,
        )
        logger.info(f"Admission confirmation email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send admission confirmation email: {str(e)}")
        return False


def send_payment_success_email(student, transaction, user_email):
    """Send payment success email to student"""
    try:
        subject = 'Payment Successful'
        message = f"""
Dear {student.first_name},

Your payment has been received successfully.

Payment Details:
- Amount Paid: ₹{transaction.amount}
- Transaction ID: {transaction.razorpay_payment_id}
- Date: {transaction.updated_at.strftime('%d %B %Y, %I:%M %p')}

Fee Summary:
- Total Fee: ₹{student.total_fee}
- Total Paid: ₹{student.amount_paid}
- Remaining Fee: ₹{student.get_remaining_fee()}
- Payment Status: {student.get_payment_status_display()}

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=True,
        )
        logger.info(f"Payment success email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send payment success email: {str(e)}")
        return False


def send_payment_failed_email(student, transaction, user_email):
    """Send payment failed email to student"""
    try:
        subject = 'Payment Failed'
        message = f"""
Dear {student.first_name},

Unfortunately, your payment could not be processed.

Payment Details:
- Amount: ₹{transaction.amount}
- Order ID: {transaction.razorpay_order_id}
- Status: Failed

Please try again or contact support if the issue persists.

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=True,
        )
        logger.info(f"Payment failed email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send payment failed email: {str(e)}")
        return False


def send_refund_confirmation_email(student, transaction, user_email):
    """Send refund confirmation email to student"""
    try:
        subject = 'Refund Processed Successfully'
        message = f"""
Dear {student.first_name},

Your refund has been processed successfully.

Refund Details:
- Amount Refunded: ₹{transaction.amount}
- Transaction ID: {transaction.razorpay_payment_id}
- Date: {transaction.updated_at.strftime('%d %B %Y, %I:%M %p')}

The refund will be credited to your original payment method within 5-7 business days.

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=True,
        )
        logger.info(f"Refund confirmation email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send refund confirmation email: {str(e)}")
        return False


def send_parent_admission_notification(student, parent_email):
    """
    Send email to parent when student passes entrance test and gets admission
    This email includes tracking information about student's progress
    """
    try:
        subject = f'Admission Confirmation - {student.first_name} {student.last_name}'
        message = f"""
Dear Parent/Guardian,

We are pleased to inform you that {student.first_name} {student.last_name} has successfully passed the entrance examination and has been admitted to our institution.

Student Details:
- Name: {student.first_name} {student.last_name}
- ERP ID: {student.user.erp_id}
- Course: {student.course_applied}
- Admission Status: {student.get_admission_status_display()}

You can track your child's academic progress through our ERP system:
- Attendance records
- Academic results and grades
- Subject-wise performance
- Fee payment status
- Hostel information (if applicable)

To access the parent portal, please contact the administration office for your login credentials.

Important Information:
- Total Fee: ₹{student.total_fee}
- Amount Paid: ₹{student.amount_paid}
- Remaining Fee: ₹{student.get_remaining_fee()}

For any queries, please contact:
Email: {settings.DEFAULT_FROM_EMAIL}

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[parent_email],
            fail_silently=True,
        )
        logger.info(f"Parent admission notification sent to {parent_email} for student {student.user.erp_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send parent admission notification: {str(e)}")
        return False


def send_parent_progress_report(student, parent_email, attendance_percentage=None, results_summary=None):
    """
    Send periodic progress report to parents
    
    Args:
        student: Student instance
        parent_email: Parent's email address
        attendance_percentage: Overall attendance percentage
        results_summary: Dictionary containing results summary
    """
    try:
        subject = f'Progress Report - {student.first_name} {student.last_name}'
        
        # Build results section
        results_text = ""
        if results_summary:
            results_text = f"""
Academic Performance:
- Total Subjects: {results_summary.get('total_subjects', 0)}
- Results Published: {results_summary.get('results_published', 0)}
- Average Percentage: {results_summary.get('average_percentage', 0)}%
- Overall Grade: {results_summary.get('overall_grade', 'N/A')}
            """
        
        # Build attendance section
        attendance_text = ""
        if attendance_percentage is not None:
            attendance_text = f"""
Attendance:
- Overall Attendance: {attendance_percentage}%
            """
        
        message = f"""
Dear Parent/Guardian,

This is a progress report for {student.first_name} {student.last_name}.

Student Details:
- Name: {student.first_name} {student.last_name}
- ERP ID: {student.user.erp_id}
- Course: {student.course_applied}
{attendance_text}
{results_text}

Fee Status:
- Total Fee: ₹{student.total_fee}
- Amount Paid: ₹{student.amount_paid}
- Remaining Fee: ₹{student.get_remaining_fee()}
- Payment Status: {student.get_payment_status_display()}

For detailed information, please login to the parent portal or contact the administration.

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[parent_email],
            fail_silently=True,
        )
        logger.info(f"Progress report sent to {parent_email} for student {student.user.erp_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send progress report: {str(e)}")
        return False


def send_hostel_application_email(student, user_email):
    """Send hostel application confirmation email"""
    try:
        subject = 'Hostel Application Submitted'
        message = f"""
Dear {student.first_name},

Your hostel application has been submitted successfully. We will review your application and get back to you soon.

Application Status: Pending Review

Best Regards,
ERP Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=True,
        )
        logger.info(f"Hostel application email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send hostel application email: {str(e)}")
        return False


def calculate_payment_summary(student):
    """
    Calculate comprehensive payment summary for a student
    
    Returns:
        dict: Payment summary with all relevant information
    """
    from .models import Transaction
    
    transactions = Transaction.objects.filter(student=student)
    
    successful_payments = transactions.filter(status='success')
    failed_payments = transactions.filter(status='failed')
    pending_payments = transactions.filter(status='initiated')
    refunded_payments = transactions.filter(status='refunded')
    
    total_successful = sum(t.amount for t in successful_payments)
    total_failed = sum(t.amount for t in failed_payments)
    total_refunded = sum(t.amount for t in refunded_payments)
    
    return {
        'total_fee': float(student.total_fee),
        'amount_paid': float(student.amount_paid),
        'remaining_fee': float(student.get_remaining_fee()),
        'payment_status': student.payment_status,
        'total_transactions': transactions.count(),
        'successful_payments': successful_payments.count(),
        'failed_payments': failed_payments.count(),
        'pending_payments': pending_payments.count(),
        'refunded_payments': refunded_payments.count(),
        'total_successful_amount': float(total_successful),
        'total_failed_amount': float(total_failed),
        'total_refunded_amount': float(total_refunded),
    }


def get_due_payments_list(student):
    """
    Get list of due payments for a student
    
    Returns:
        list: List of due payment items
    """
    remaining_fee = student.get_remaining_fee()
    
    if remaining_fee <= 0:
        return []
    
    # This is a simple implementation. You can customize based on your fee structure
    # For example, semester-wise fees, installment-based fees, etc.
    
    due_payments = []
    
    if student.payment_status == 'pending':
        due_payments.append({
            'description': 'Full Admission Fee',
            'amount': float(student.total_fee),
            'due_date': 'Immediate',
            'status': 'pending'
        })
    elif student.payment_status == 'partial':
        due_payments.append({
            'description': 'Remaining Fee',
            'amount': float(remaining_fee),
            'due_date': 'Immediate',
            'status': 'partial'
        })
    
    return due_payments

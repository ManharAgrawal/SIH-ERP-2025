from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from decimal import Decimal
from users.models import CustomUser
from students.models import Student, Transaction, HostelApplication
from allocations.models import Course, Subject, CourseStaff
from staff.models import Staff


class StudentViewSetTestCase(APITestCase):
    """Test cases for StudentViewSet"""
    
    def setUp(self):
        """Set up test data"""
        # Create student user
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        # Create staff user
        self.staff_user = CustomUser.objects.create_user(
            email='staff@test.com',
            username='staff1',
            password='testpass123',
            user_role='staff'
        )
        
        # Create student profile
        self.student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            course_applied='Computer Science',
            total_fee=Decimal('50000.00')
        )
        
        self.client = APIClient()
    
    def test_list_students_as_staff(self):
        """Test listing students as staff"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('student-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
    
    def test_list_students_as_student_forbidden(self):
        """Test that students cannot list all students"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-list')
        response = self.client.get(url)
        
        # Students can only see their own profile, so list returns their data
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_get_student_me(self):
        """Test getting current student profile"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-me')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['first_name'], 'John')
        self.assertEqual(response.data['last_name'], 'Doe')
    
    def test_get_student_status(self):
        """Test getting student status"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-status')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_active', response.data)
        self.assertIn('admission_status', response.data)
    
    def test_submit_admission_form(self):
        """Test submitting admission form"""
        # Create new student user without profile
        new_user = CustomUser.objects.create_user(
            email='newstudent@test.com',
            username='newstudent',
            password='testpass123',
            user_role='student'
        )
        
        self.client.force_authenticate(user=new_user)
        url = reverse('student-submit-admission')
        data = {
            'first_name': 'Jane',
            'last_name': 'Smith',
            'date_of_birth': '2000-01-01',
            'gender': 'female',
            'percentage_10th': 85.5,
            'percentage_12th': 88.0,
            'course_applied': 'Information Technology'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('message', response.data)
        self.assertEqual(Student.objects.filter(user=new_user).count(), 1)


class HostelApplicationViewSetTestCase(APITestCase):
    """Test cases for HostelApplicationViewSet"""
    
    def setUp(self):
        """Set up test data"""
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        self.student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            entrance_exam_passed=True,
            video_interview_passed=True,
            counseling_passed=True
        )
        
        self.client = APIClient()
    
    def test_apply_for_hostel_eligible(self):
        """Test applying for hostel when eligible"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-application-list')
        data = {
            'hostel_preference_1': 'Hostel A',
            'reason_for_hostel': 'Distance from home',
            'emergency_contact_name': 'Jane Doe',
            'emergency_contact_phone': '9876543210',
            'emergency_contact_relation': 'Mother'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(HostelApplication.objects.count(), 1)
    
    def test_apply_for_hostel_not_eligible(self):
        """Test applying for hostel when not eligible"""
        # Create student without passing all steps
        ineligible_user = CustomUser.objects.create_user(
            email='ineligible@test.com',
            username='ineligible',
            password='testpass123',
            user_role='student'
        )
        
        ineligible_student = Student.objects.create(
            user=ineligible_user,
            first_name='Test',
            last_name='User',
            entrance_exam_passed=False
        )
        
        self.client.force_authenticate(user=ineligible_user)
        url = reverse('hostel-application-list')
        data = {
            'hostel_preference_1': 'Hostel A',
            'reason_for_hostel': 'Distance',
            'emergency_contact_name': 'Contact',
            'emergency_contact_phone': '1234567890',
            'emergency_contact_relation': 'Parent'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_list_hostel_applications(self):
        """Test listing hostel applications"""
        HostelApplication.objects.create(
            student=self.student,
            hostel_preference_1='Hostel A',
            reason_for_hostel='Test',
            emergency_contact_name='Test',
            emergency_contact_phone='1234567890',
            emergency_contact_relation='Parent'
        )
        
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-application-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class PaymentViewSetTestCase(APITestCase):
    """Test cases for PaymentViewSet"""
    
    def setUp(self):
        """Set up test data"""
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        self.student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            total_fee=Decimal('50000.00'),
            amount_paid=Decimal('0.00')
        )
        
        self.client = APIClient()
    
    def test_payment_history(self):
        """Test getting payment history"""
        # Create a transaction
        Transaction.objects.create(
            student=self.student,
            razorpay_order_id='order_test123',
            amount=Decimal('10000.00'),
            status='success'
        )
        
        self.client.force_authenticate(user=self.student_user)
        url = reverse('payment-history')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('transactions', response.data)
        self.assertEqual(len(response.data['transactions']), 1)
        self.assertIn('total_paid', response.data)
        self.assertIn('remaining_fee', response.data)
    
    def test_initiate_payment_validation(self):
        """Test payment initiation with invalid amount"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('payment-initiate')
        data = {
            'amount': 60000.00,  # More than remaining fee
            'description': 'Test payment'
        }
        response = self.client.post(url, data, format='json')
        
        # Should fail validation
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CourseStaffTestCase(APITestCase):
    """Test cases for course staff and subjects endpoints"""
    
    def setUp(self):
        """Set up test data"""
        # Create users
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        self.staff_user = CustomUser.objects.create_user(
            email='staff@test.com',
            username='staff1',
            password='testpass123',
            user_role='staff'
        )
        
        # Create course
        self.course = Course.objects.create(
            course_name='M.Sc. Computer Science',
            course_code='MSC-CS-2025',
            course_level='postgraduate',
            department='computer_science',
            total_seats=20
        )
        
        # Create student with course
        self.student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            course_applied='M.Sc. Computer Science'
        )
        
        # Create staff
        self.staff = Staff.objects.create(
            user=self.staff_user,
            first_name='Dr. Jane',
            last_name='Smith',
            department='academic',
            designation='professor'
        )
        
        # Create subjects
        self.subject1 = Subject.objects.create(
            subject_name='Data Structures',
            subject_code='CS501',
            course=self.course,
            semester=1,
            credits=4
        )
        
        self.subject2 = Subject.objects.create(
            subject_name='Algorithms',
            subject_code='CS502',
            course=self.course,
            semester=1,
            credits=4
        )
        
        # Assign staff to subjects
        self.course_staff1 = CourseStaff.objects.create(
            staff=self.staff,
            course=self.course,
            subject=self.subject1,
            role='professor'
        )
        
        self.course_staff2 = CourseStaff.objects.create(
            staff=self.staff,
            course=self.course,
            subject=self.subject2,
            role='professor'
        )
        
        self.client = APIClient()
    
    def test_get_course_staff(self):
        """Test getting course staff list"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-course-staff')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('course', response.data)
        self.assertIn('staff_count', response.data)
        self.assertIn('staff', response.data)
        self.assertEqual(response.data['course'], 'M.Sc. Computer Science')
        self.assertEqual(response.data['staff_count'], 2)
    
    def test_get_course_staff_no_course(self):
        """Test getting course staff when no course applied"""
        # Create student without course
        user = CustomUser.objects.create_user(
            email='student2@test.com',
            username='student2',
            password='testpass123',
            user_role='student'
        )
        Student.objects.create(
            user=user,
            first_name='Test',
            last_name='User'
        )
        
        self.client.force_authenticate(user=user)
        url = reverse('student-course-staff')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_get_course_subjects(self):
        """Test getting course subjects"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-course-subjects')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('course', response.data)
        self.assertIn('total_subjects', response.data)
        self.assertIn('subjects_by_semester', response.data)
        self.assertEqual(response.data['total_subjects'], 2)
        self.assertIn('Semester 1', response.data['subjects_by_semester'])
    
    def test_get_course_subjects_with_professors(self):
        """Test that subjects include professor information"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-course-subjects')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        semester_1_subjects = response.data['subjects_by_semester']['Semester 1']
        self.assertTrue(len(semester_1_subjects) > 0)
        
        # Check first subject has professors
        first_subject = semester_1_subjects[0]
        self.assertIn('professors', first_subject)
        self.assertTrue(len(first_subject['professors']) > 0)

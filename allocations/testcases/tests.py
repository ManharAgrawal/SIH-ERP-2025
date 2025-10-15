from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from users.models import CustomUser
from students.models import Student
from allocations.models import Hostel, Course

class HostelViewSetTestCase(APITestCase):
    """Test cases for HostelViewSet"""
    
    def setUp(self):
        """Set up test data"""
        # Create users
        self.staff_user = CustomUser.objects.create_user(
            email='staff@test.com',
            username='staff1',
            password='testpass123',
            user_role='staff'
        )
        
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        # Create hostel
        self.hostel = Hostel.objects.create(
            name='Hostel A',
            hostel_type='boys',
            total_seats=120,
            location='North Campus'
        )
        
        self.client = APIClient()
    
    def test_list_hostels(self):
        """Test listing all hostels"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertIn('booked_seats', response.data[0])
        self.assertIn('available_seats', response.data[0])
    
    def test_create_hostel_as_staff(self):
        """Test creating hostel as staff"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('hostel-list')
        data = {
            'name': 'Hostel B',
            'hostel_type': 'girls',
            'total_seats': 100,
            'location': 'South Campus'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Hostel.objects.count(), 2)
    
    def test_create_hostel_as_student_forbidden(self):
        """Test that students cannot create hostels"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-list')
        data = {
            'name': 'Hostel C',
            'hostel_type': 'boys',
            'total_seats': 80
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_hostel_summary(self):
        """Test getting hostel summary"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-hostel-summary')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_hostels', response.data)
        self.assertIn('total_seats', response.data)
        self.assertIn('total_booked', response.data)
        self.assertIn('total_available', response.data)
    
    def test_hostel_availability(self):
        """Test checking hostel availability"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-availability', kwargs={'pk': self.hostel.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['hostel_name'], 'Hostel A')
        self.assertEqual(response.data['total_seats'], 120)
        self.assertEqual(response.data['booked_seats'], 0)
        self.assertEqual(response.data['available_seats'], 120)
    
    def test_hostel_dynamic_seat_counting(self):
        """Test that hostel seats update when student is allotted"""
        # Create student and allot hostel
        student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            hostel_allotted='Hostel A',
            hostel_status='allotted'
        )
        
        self.client.force_authenticate(user=self.student_user)
        url = reverse('hostel-availability', kwargs={'pk': self.hostel.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['booked_seats'], 1)
        self.assertEqual(response.data['available_seats'], 119)


class CourseViewSetTestCase(APITestCase):
    """Test cases for CourseViewSet"""
    
    def setUp(self):
        """Set up test data"""
        self.staff_user = CustomUser.objects.create_user(
            email='staff@test.com',
            username='staff1',
            password='testpass123',
            user_role='staff'
        )
        
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        self.course = Course.objects.create(
            course_name='M.Sc. Computer Science',
            course_code='MSC-CS-2025',
            course_level='postgraduate',
            department='computer_science',
            total_seats=20
        )
        
        self.client = APIClient()
    
    def test_list_courses(self):
        """Test listing all courses"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('course-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertIn('admitted_students', response.data[0])
        self.assertIn('available_seats', response.data[0])
    
    def test_create_course_as_staff(self):
        """Test creating course as staff"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('course-list')
        data = {
            'course_name': 'B.Sc. Computer Science',
            'course_code': 'BSC-CS-2025',
            'course_level': 'undergraduate',
            'department': 'computer_science',
            'total_seats': 30
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Course.objects.count(), 2)
    
    def test_create_course_as_student_forbidden(self):
        """Test that students cannot create courses"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('course-list')
        data = {
            'course_name': 'Test Course',
            'course_code': 'TEST-2025',
            'course_level': 'undergraduate',
            'department': 'other',
            'total_seats': 10
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_update_course_as_staff(self):
        """Test updating course as staff"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('course-detail', kwargs={'pk': self.course.pk})
        data = {
            'total_seats': 25
        }
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course.refresh_from_db()
        self.assertEqual(self.course.total_seats, 25)
    
    def test_delete_course_as_staff(self):
        """Test deleting course as staff"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('course-detail', kwargs={'pk': self.course.pk})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Course.objects.count(), 0)
    
    def test_course_summary(self):
        """Test getting course summary"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('course-course-summary')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_courses', response.data)
        self.assertIn('total_seats', response.data)
        self.assertIn('total_admitted', response.data)
    
    def test_course_availability(self):
        """Test checking course availability"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('course-availability', kwargs={'pk': self.course.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['course_name'], 'M.Sc. Computer Science')
        self.assertEqual(response.data['total_seats'], 20)
        self.assertEqual(response.data['admitted_students'], 0)
    
    def test_update_seats_only(self):
        """Test updating only seat count"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('course-update-seats', kwargs={'pk': self.course.pk})
        data = {'total_seats': 25}
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['new_seats'], 25)
        self.course.refresh_from_db()
        self.assertEqual(self.course.total_seats, 25)
    
    def test_course_dynamic_seat_counting(self):
        """Test that course seats update when student is admitted"""
        # Create student with course applied
        student = Student.objects.create(
            user=self.student_user,
            first_name='John',
            last_name='Doe',
            course_applied='M.Sc. Computer Science',
            admission_status='entrance_exam_passed'
        )
        
        self.client.force_authenticate(user=self.student_user)
        url = reverse('course-availability', kwargs={'pk': self.course.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['admitted_students'], 1)
        self.assertEqual(response.data['available_seats'], 19)


class AllocationStatisticsViewSetTestCase(APITestCase):
    """Test cases for AllocationStatisticsViewSet"""
    
    def setUp(self):
        """Set up test data"""
        self.student_user = CustomUser.objects.create_user(
            email='student@test.com',
            username='student1',
            password='testpass123',
            user_role='student'
        )
        
        # Create hostel and course
        Hostel.objects.create(
            name='Hostel A',
            hostel_type='boys',
            total_seats=120
        )
        
        Course.objects.create(
            course_name='Test Course',
            course_code='TEST-2025',
            course_level='undergraduate',
            department='computer_science',
            total_seats=30
        )
        
        self.client = APIClient()
    
    def test_get_overall_statistics(self):
        """Test getting overall allocation statistics"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('statistics-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('hostel_stats', response.data)
        self.assertIn('course_stats', response.data)
        
        # Check hostel stats
        self.assertEqual(response.data['hostel_stats']['total_hostels'], 1)
        self.assertEqual(response.data['hostel_stats']['total_seats'], 120)
        
        # Check course stats
        self.assertEqual(response.data['course_stats']['total_courses'], 1)
        self.assertEqual(response.data['course_stats']['total_seats'], 30)

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import logging

from .models import Hostel, Course, HostelAllocation, CourseAllocation
from .serializers import (
    HostelSerializer, CourseSerializer, HostelSummarySerializer,
    CourseSummarySerializer, HostelAllocationSerializer, CourseAllocationSerializer
)

logger = logging.getLogger('allocations')


class IsStaffOrAdmin(permissions.BasePermission):
    """Custom permission to only allow staff or admin to access"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_role in ['staff', 'admin']


class HostelViewSet(viewsets.ModelViewSet):
    """ViewSet for Hostel CRUD operations"""
    queryset = Hostel.objects.all()
    serializer_class = HostelSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'hostel_summary']:
            # Anyone authenticated can view
            return [IsAuthenticated()]
        else:
            # Only staff/admin can create, update, delete
            return [IsStaffOrAdmin()]
    
    @swagger_auto_schema(
        operation_description="Get hostel summary with total statistics",
        responses={200: HostelSummarySerializer()}
    )
    @action(detail=False, methods=['get'])
    def hostel_summary(self, request):
        """Get hostel summary with statistics"""
        hostels = Hostel.objects.filter(is_active=True)
        
        total_seats = sum(h.total_seats for h in hostels)
        total_booked = sum(h.get_booked_seats() for h in hostels)
        total_available = total_seats - total_booked
        occupancy_percentage = round((total_booked / total_seats * 100), 2) if total_seats > 0 else 0
        
        data = {
            'total_hostels': hostels.count(),
            'total_seats': total_seats,
            'total_booked': total_booked,
            'total_available': total_available,
            'occupancy_percentage': occupancy_percentage,
            'hostels': hostels
        }
        
        serializer = HostelSummarySerializer(data)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Get available seats for a specific hostel",
        responses={200: openapi.Response(
            'Hostel seat availability',
            openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'hostel_name': openapi.Schema(type=openapi.TYPE_STRING),
                    'total_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'booked_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'available_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'is_available': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                }
            )
        )}
    )
    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        """Get seat availability for specific hostel"""
        hostel = self.get_object()
        
        return Response({
            'hostel_name': hostel.name,
            'hostel_type': hostel.hostel_type,
            'total_seats': hostel.total_seats,
            'booked_seats': hostel.get_booked_seats(),
            'available_seats': hostel.get_available_seats(),
            'is_available': hostel.is_seat_available(),
            'occupancy_percentage': round((hostel.get_booked_seats() / hostel.total_seats * 100), 2) if hostel.total_seats > 0 else 0
        })


class CourseViewSet(viewsets.ModelViewSet):
    """ViewSet for Course CRUD operations"""
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'course_summary']:
            # Anyone authenticated can view
            return [IsAuthenticated()]
        else:
            # Only staff/admin can create, update, delete
            return [IsStaffOrAdmin()]
    
    def perform_create(self, serializer):
        """Override to add logging on create"""
        instance = serializer.save()
        logger.info(f"Course created: {instance.course_name} by {self.request.user.erp_id}")
    
    def perform_update(self, serializer):
        """Override to add logging on update"""
        instance = serializer.save()
        logger.info(f"Course updated: {instance.course_name} by {self.request.user.erp_id}")
    
    def perform_destroy(self, instance):
        """Override to add logging on delete"""
        course_name = instance.course_name
        instance.delete()
        logger.info(f"Course deleted: {course_name} by {self.request.user.erp_id}")
    
    @swagger_auto_schema(
        operation_description="Get course summary with total statistics",
        responses={200: CourseSummarySerializer()}
    )
    @action(detail=False, methods=['get'])
    def course_summary(self, request):
        """Get course summary with statistics"""
        courses = Course.objects.filter(is_active=True)
        
        total_seats = sum(c.total_seats for c in courses)
        total_admitted = sum(c.get_admitted_students() for c in courses)
        total_available = total_seats - total_admitted
        occupancy_percentage = round((total_admitted / total_seats * 100), 2) if total_seats > 0 else 0
        
        data = {
            'total_courses': courses.count(),
            'total_seats': total_seats,
            'total_admitted': total_admitted,
            'total_available': total_available,
            'occupancy_percentage': occupancy_percentage,
            'courses': courses
        }
        
        serializer = CourseSummarySerializer(data)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Get available seats for a specific course",
        responses={200: openapi.Response(
            'Course seat availability',
            openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'course_name': openapi.Schema(type=openapi.TYPE_STRING),
                    'course_code': openapi.Schema(type=openapi.TYPE_STRING),
                    'total_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'admitted_students': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'available_seats': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'is_available': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                }
            )
        )}
    )
    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        """Get seat availability for specific course"""
        course = self.get_object()
        
        return Response({
            'course_name': course.course_name,
            'course_code': course.course_code,
            'course_level': course.course_level,
            'department': course.department,
            'total_seats': course.total_seats,
            'admitted_students': course.get_admitted_students(),
            'available_seats': course.get_available_seats(),
            'is_available': course.is_seat_available(),
            'occupancy_percentage': round((course.get_admitted_students() / course.total_seats * 100), 2) if course.total_seats > 0 else 0
        })
    
    @swagger_auto_schema(
        operation_description="Update only the seat count for a course",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'total_seats': openapi.Schema(type=openapi.TYPE_INTEGER, description='New total seats')
            },
            required=['total_seats']
        ),
        responses={200: 'Seat count updated successfully'}
    )
    @action(detail=True, methods=['patch'])
    def update_seats(self, request, pk=None):
        """Update seat count for a course (Staff/Admin only)"""
        course = self.get_object()
        new_seats = request.data.get('total_seats')
        
        if not new_seats:
            return Response(
                {'error': 'total_seats is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            new_seats = int(new_seats)
            if new_seats < 1:
                return Response(
                    {'error': 'total_seats must be at least 1'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except ValueError:
            return Response(
                {'error': 'total_seats must be a valid integer'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        old_seats = course.total_seats
        course.total_seats = new_seats
        course.save()
        
        logger.info(f"Course seats updated: {course.course_name} from {old_seats} to {new_seats} by {request.user.erp_id}")
        
        return Response({
            'message': 'Seat count updated successfully',
            'course_name': course.course_name,
            'old_seats': old_seats,
            'new_seats': new_seats,
            'available_seats': course.get_available_seats()
        })


class AllocationStatisticsViewSet(viewsets.ViewSet):
    """ViewSet for overall allocation statistics"""
    permission_classes = [IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get overall allocation statistics for hostels and courses",
        responses={200: openapi.Response(
            'Overall statistics',
            openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'hostel_stats': openapi.Schema(type=openapi.TYPE_OBJECT),
                    'course_stats': openapi.Schema(type=openapi.TYPE_OBJECT),
                }
            )
        )}
    )
    def list(self, request):
        """Get overall allocation statistics for both hostels and courses"""
        # Hostel statistics
        hostels = Hostel.objects.filter(is_active=True)
        hostel_total_seats = sum(h.total_seats for h in hostels)
        hostel_booked = sum(h.get_booked_seats() for h in hostels)
        hostel_available = hostel_total_seats - hostel_booked
        
        # Course statistics
        courses = Course.objects.filter(is_active=True)
        course_total_seats = sum(c.total_seats for c in courses)
        course_admitted = sum(c.get_admitted_students() for c in courses)
        course_available = course_total_seats - course_admitted
        
        return Response({
            'hostel_stats': {
                'total_hostels': hostels.count(),
                'total_seats': hostel_total_seats,
                'booked_seats': hostel_booked,
                'available_seats': hostel_available,
                'occupancy_percentage': round((hostel_booked / hostel_total_seats * 100), 2) if hostel_total_seats > 0 else 0
            },
            'course_stats': {
                'total_courses': courses.count(),
                'total_seats': course_total_seats,
                'admitted_students': course_admitted,
                'available_seats': course_available,
                'occupancy_percentage': round((course_admitted / course_total_seats * 100), 2) if course_total_seats > 0 else 0
            }
        })

"""
Google Calendar and Google Sheets integration services
"""
try:
    from google.oauth2.credentials import Credentials
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False
    HttpError = Exception  # Fallback

from django.conf import settings
import logging
from datetime import datetime, timedelta

logger = logging.getLogger('staff')


class GoogleCalendarService:
    """Service for Google Calendar integration"""
    
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    
    def __init__(self, credentials_path=None):
        """Initialize Google Calendar service"""
        self.credentials_path = credentials_path or getattr(settings, 'GOOGLE_CREDENTIALS_PATH', None)
        self.service = None
        
        if not GOOGLE_AVAILABLE:
            logger.warning("Google API libraries not installed. Install with: pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")
            return
        
        if self.credentials_path:
            try:
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_path,
                    scopes=self.SCOPES
                )
                self.service = build('calendar', 'v3', credentials=credentials)
            except Exception as e:
                logger.error(f"Failed to initialize Google Calendar service: {str(e)}")
    
    def create_event(self, summary, description, start_time, end_time, attendees=None, location=None):
        """
        Create a calendar event
        
        Args:
            summary: Event title
            description: Event description
            start_time: Start datetime
            end_time: End datetime
            attendees: List of email addresses
            location: Event location
        
        Returns:
            Event object or None
        """
        if not self.service:
            logger.warning("Google Calendar service not initialized")
            return None
        
        try:
            event = {
                'summary': summary,
                'description': description,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},
                        {'method': 'popup', 'minutes': 30},
                    ],
                },
            }
            
            if location:
                event['location'] = location
            
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            event = self.service.events().insert(
                calendarId='primary',
                body=event,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Calendar event created: {event.get('id')}")
            return event
        
        except HttpError as error:
            logger.error(f"Failed to create calendar event: {error}")
            return None
    
    def list_events(self, max_results=10, time_min=None):
        """
        List upcoming events
        
        Args:
            max_results: Maximum number of events to return
            time_min: Minimum time for events (default: now)
        
        Returns:
            List of events
        """
        if not self.service:
            logger.warning("Google Calendar service not initialized")
            return []
        
        try:
            if not time_min:
                time_min = datetime.utcnow().isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            return events
        
        except HttpError as error:
            logger.error(f"Failed to list calendar events: {error}")
            return []
    
    def update_event(self, event_id, **kwargs):
        """Update an existing event"""
        if not self.service:
            return None
        
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            # Update fields
            for key, value in kwargs.items():
                if key in ['summary', 'description', 'location']:
                    event[key] = value
                elif key == 'start_time':
                    event['start'] = {
                        'dateTime': value.isoformat(),
                        'timeZone': 'Asia/Kolkata',
                    }
                elif key == 'end_time':
                    event['end'] = {
                        'dateTime': value.isoformat(),
                        'timeZone': 'Asia/Kolkata',
                    }
            
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event
            ).execute()
            
            logger.info(f"Calendar event updated: {event_id}")
            return updated_event
        
        except HttpError as error:
            logger.error(f"Failed to update calendar event: {error}")
            return None
    
    def delete_event(self, event_id):
        """Delete a calendar event"""
        if not self.service:
            return False
        
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            logger.info(f"Calendar event deleted: {event_id}")
            return True
        
        except HttpError as error:
            logger.error(f"Failed to delete calendar event: {error}")
            return False


class GoogleSheetsService:
    """Service for Google Sheets integration"""
    
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
    
    def __init__(self, credentials_path=None):
        """Initialize Google Sheets service"""
        self.credentials_path = credentials_path or getattr(settings, 'GOOGLE_CREDENTIALS_PATH', None)
        self.service = None
        
        if not GOOGLE_AVAILABLE:
            logger.warning("Google API libraries not installed. Install with: pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")
            return
        
        if self.credentials_path:
            try:
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_path,
                    scopes=self.SCOPES
                )
                self.service = build('sheets', 'v4', credentials=credentials)
            except Exception as e:
                logger.error(f"Failed to initialize Google Sheets service: {str(e)}")
    
    def create_spreadsheet(self, title):
        """Create a new spreadsheet"""
        if not self.service:
            logger.warning("Google Sheets service not initialized")
            return None
        
        try:
            spreadsheet = {
                'properties': {
                    'title': title
                }
            }
            
            spreadsheet = self.service.spreadsheets().create(
                body=spreadsheet,
                fields='spreadsheetId'
            ).execute()
            
            logger.info(f"Spreadsheet created: {spreadsheet.get('spreadsheetId')}")
            return spreadsheet
        
        except HttpError as error:
            logger.error(f"Failed to create spreadsheet: {error}")
            return None
    
    def write_data(self, spreadsheet_id, range_name, values):
        """
        Write data to spreadsheet
        
        Args:
            spreadsheet_id: The spreadsheet ID
            range_name: Range in A1 notation (e.g., 'Sheet1!A1:D5')
            values: 2D array of values
        
        Returns:
            Update response or None
        """
        if not self.service:
            logger.warning("Google Sheets service not initialized")
            return None
        
        try:
            body = {
                'values': values
            }
            
            result = self.service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            logger.info(f"Data written to sheet: {result.get('updatedCells')} cells updated")
            return result
        
        except HttpError as error:
            logger.error(f"Failed to write data to sheet: {error}")
            return None
    
    def read_data(self, spreadsheet_id, range_name):
        """Read data from spreadsheet"""
        if not self.service:
            logger.warning("Google Sheets service not initialized")
            return []
        
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            return values
        
        except HttpError as error:
            logger.error(f"Failed to read data from sheet: {error}")
            return []
    
    def append_data(self, spreadsheet_id, range_name, values):
        """Append data to spreadsheet"""
        if not self.service:
            logger.warning("Google Sheets service not initialized")
            return None
        
        try:
            body = {
                'values': values
            }
            
            result = self.service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            logger.info(f"Data appended to sheet: {result.get('updates').get('updatedCells')} cells updated")
            return result
        
        except HttpError as error:
            logger.error(f"Failed to append data to sheet: {error}")
            return None
    
    def create_attendance_sheet(self, spreadsheet_id, course_name, students):
        """
        Create attendance sheet for a course
        
        Args:
            spreadsheet_id: The spreadsheet ID
            course_name: Name of the course
            students: List of student dictionaries with 'erp_id' and 'name'
        
        Returns:
            Success boolean
        """
        if not self.service:
            return False
        
        try:
            # Create headers
            headers = ['ERP ID', 'Student Name'] + [f'Day {i+1}' for i in range(30)]
            
            # Create rows
            rows = [headers]
            for student in students:
                row = [student.get('erp_id', ''), student.get('name', '')] + [''] * 30
                rows.append(row)
            
            # Write to sheet
            range_name = f'{course_name}!A1'
            self.write_data(spreadsheet_id, range_name, rows)
            
            logger.info(f"Attendance sheet created for {course_name}")
            return True
        
        except Exception as error:
            logger.error(f"Failed to create attendance sheet: {error}")
            return False
    
    def create_marks_sheet(self, spreadsheet_id, course_name, students, subjects):
        """
        Create marks sheet for a course
        
        Args:
            spreadsheet_id: The spreadsheet ID
            course_name: Name of the course
            students: List of student dictionaries
            subjects: List of subject names
        
        Returns:
            Success boolean
        """
        if not self.service:
            return False
        
        try:
            # Create headers
            headers = ['ERP ID', 'Student Name'] + subjects + ['Total', 'Percentage']
            
            # Create rows
            rows = [headers]
            for student in students:
                row = [student.get('erp_id', ''), student.get('name', '')] + [''] * (len(subjects) + 2)
                rows.append(row)
            
            # Write to sheet
            range_name = f'{course_name}_Marks!A1'
            self.write_data(spreadsheet_id, range_name, rows)
            
            logger.info(f"Marks sheet created for {course_name}")
            return True
        
        except Exception as error:
            logger.error(f"Failed to create marks sheet: {error}")
            return False

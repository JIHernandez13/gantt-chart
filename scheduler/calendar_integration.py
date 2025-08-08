"""Google Calendar integration module."""

import os
import pickle
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from icalendar import Calendar, Event as ICSEvent
import pytz


class GoogleCalendarManager:
    """Manages Google Calendar API interactions."""
    
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    
    def __init__(self, credentials_path: str = 'credentials.json', token_path: str = 'token.pickle'):
        """Initialize the calendar manager.
        
        Args:
            credentials_path: Path to the Google API credentials file
            token_path: Path to store the authentication token
        """
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Calendar API."""
        creds = None
        
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Credentials file not found at {self.credentials_path}. "
                        "Please download it from Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        self.service = build('calendar', 'v3', credentials=creds)
    
    def get_calendars(self) -> List[Dict[str, Any]]:
        """Get list of available calendars.
        
        Returns:
            List of calendar dictionaries with id, summary, and other metadata
        """
        calendar_list = self.service.calendarList().list().execute()
        return calendar_list.get('items', [])
    
    def get_events(self, calendar_id: str = 'primary', 
                   time_min: Optional[datetime] = None,
                   time_max: Optional[datetime] = None,
                   max_results: int = 100) -> List[Dict[str, Any]]:
        """Get events from a calendar.
        
        Args:
            calendar_id: Calendar ID ('primary' for main calendar)
            time_min: Start time for event search
            time_max: End time for event search
            max_results: Maximum number of events to return
            
        Returns:
            List of event dictionaries
        """
        if time_min is None:
            time_min = datetime.now()
        if time_max is None:
            time_max = time_min + timedelta(days=30)
        
        events_result = self.service.events().list(
            calendarId=calendar_id,
            timeMin=time_min.isoformat() + 'Z',
            timeMax=time_max.isoformat() + 'Z',
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        return events_result.get('items', [])
    
    def create_event(self, calendar_id: str = 'primary', **kwargs) -> Dict[str, Any]:
        """Create a new event in the calendar.
        
        Args:
            calendar_id: Calendar ID to create event in
            **kwargs: Event properties (summary, start, end, description, etc.)
            
        Returns:
            Created event dictionary
        """
        event = self.service.events().insert(
            calendarId=calendar_id, body=kwargs
        ).execute()
        return event
    
    def update_event(self, calendar_id: str, event_id: str, **kwargs) -> Dict[str, Any]:
        """Update an existing event.
        
        Args:
            calendar_id: Calendar ID containing the event
            event_id: ID of the event to update
            **kwargs: Updated event properties
            
        Returns:
            Updated event dictionary
        """
        event = self.service.events().update(
            calendarId=calendar_id, eventId=event_id, body=kwargs
        ).execute()
        return event
    
    def delete_event(self, calendar_id: str, event_id: str):
        """Delete an event from the calendar.
        
        Args:
            calendar_id: Calendar ID containing the event
            event_id: ID of the event to delete
        """
        self.service.events().delete(
            calendarId=calendar_id, eventId=event_id
        ).execute()
    
    def export_to_ics(self, events: List[Dict[str, Any]], filename: str):
        """Export events to ICS file format.
        
        Args:
            events: List of event dictionaries
            filename: Output filename for ICS file
        """
        cal = Calendar()
        cal.add('prodid', '-//Gantt Chart Scheduler//EN')
        cal.add('version', '2.0')
        
        for event_data in events:
            event = ICSEvent()
            event.add('summary', event_data.get('summary', 'Untitled Event'))
            
            start_time = event_data.get('start', {})
            end_time = event_data.get('end', {})
            
            if 'dateTime' in start_time:
                start_dt = datetime.fromisoformat(start_time['dateTime'].replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(end_time['dateTime'].replace('Z', '+00:00'))
            else:
                start_dt = datetime.fromisoformat(start_time.get('date', ''))
                end_dt = datetime.fromisoformat(end_time.get('date', ''))
            
            event.add('dtstart', start_dt)
            event.add('dtend', end_dt)
            
            if 'description' in event_data:
                event.add('description', event_data['description'])
            if 'location' in event_data:
                event.add('location', event_data['location'])
            
            event.add('uid', event_data.get('id', ''))
            
            cal.add_component(event)
        
        with open(filename, 'wb') as f:
            f.write(cal.to_ical())
    
    def import_from_ics(self, filename: str, calendar_id: str = 'primary') -> List[Dict[str, Any]]:
        """Import events from ICS file to Google Calendar.
        
        Args:
            filename: ICS file to import
            calendar_id: Target calendar ID
            
        Returns:
            List of created event dictionaries
        """
        with open(filename, 'rb') as f:
            cal = Calendar.from_ical(f.read())
        
        created_events = []
        
        for component in cal.walk():
            if component.name == "VEVENT":
                event_data = {
                    'summary': str(component.get('summary', '')),
                    'start': {
                        'dateTime': component.get('dtstart').dt.isoformat(),
                        'timeZone': str(component.get('dtstart').dt.tzinfo or 'UTC'),
                    },
                    'end': {
                        'dateTime': component.get('dtend').dt.isoformat(),
                        'timeZone': str(component.get('dtend').dt.tzinfo or 'UTC'),
                    }
                }
                
                if component.get('description'):
                    event_data['description'] = str(component.get('description'))
                if component.get('location'):
                    event_data['location'] = str(component.get('location'))
                
                created_event = self.create_event(calendar_id, **event_data)
                created_events.append(created_event)
        
        return created_events
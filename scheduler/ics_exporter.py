"""ICS file export functionality for calendars and Gantt charts."""

from icalendar import Calendar, Event, Todo, Alarm
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional
import pytz
from uuid import uuid4
import os


class ICSExporter:
    """Export schedules and Gantt charts to ICS format."""
    
    def __init__(self, timezone: str = 'UTC'):
        """Initialize ICS exporter.
        
        Args:
            timezone: Default timezone for events
        """
        self.timezone = pytz.timezone(timezone)
        self.prodid = "-//Gantt Chart Scheduler//EN"
    
    def export_schedule_to_ics(self, 
                              events: List[Dict[str, Any]], 
                              filename: str,
                              calendar_name: str = "Schedule") -> str:
        """Export a daily/weekly schedule to ICS file.
        
        Args:
            events: List of event dictionaries
            filename: Output filename
            calendar_name: Name of the calendar
            
        Returns:
            Path to the created ICS file
        """
        cal = Calendar()
        cal.add('prodid', self.prodid)
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('x-wr-calname', calendar_name)
        cal.add('x-wr-timezone', str(self.timezone))
        
        for event_data in events:
            event = Event()
            
            # Basic event information
            event.add('uid', event_data.get('id', str(uuid4())))
            event.add('summary', event_data.get('summary', 'Untitled Event'))
            
            # Parse start and end times
            start_time, end_time = self._parse_event_times(event_data)
            event.add('dtstart', start_time)
            event.add('dtend', end_time)
            
            # Optional fields
            if 'description' in event_data:
                event.add('description', event_data['description'])
            
            if 'location' in event_data:
                event.add('location', event_data['location'])
            
            # Priority (1-9, where 1 is highest)
            if 'priority' in event_data:
                priority = min(9, max(1, int(event_data['priority'])))
                event.add('priority', priority)
            
            # Categories/tags
            if 'categories' in event_data:
                event.add('categories', event_data['categories'])
            elif 'event_type' in event_data:
                event.add('categories', [event_data['event_type']])
            
            # Status
            status = event_data.get('status', 'CONFIRMED')
            event.add('status', status.upper())
            
            # Transparency (for free/busy time)
            transparency = 'OPAQUE' if event_data.get('blocks_time', True) else 'TRANSPARENT'
            event.add('transp', transparency)
            
            # Add alarms/reminders if specified
            if 'reminders' in event_data:
                self._add_reminders(event, event_data['reminders'])
            
            # Creation and modification timestamps
            now = datetime.now(self.timezone)
            event.add('created', now)
            event.add('dtstamp', now)
            event.add('last-modified', now)
            
            cal.add_component(event)
        
        # Write to file
        with open(filename, 'wb') as f:
            f.write(cal.to_ical())
        
        return filename
    
    def export_gantt_to_ics(self, 
                           tasks: List[Dict[str, Any]], 
                           filename: str,
                           project_name: str = "Gantt Project") -> str:
        """Export Gantt chart tasks to ICS file.
        
        Args:
            tasks: List of task dictionaries
            filename: Output filename  
            project_name: Name of the project
            
        Returns:
            Path to the created ICS file
        """
        cal = Calendar()
        cal.add('prodid', self.prodid)
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('x-wr-calname', f"{project_name} - Gantt Chart")
        cal.add('x-wr-timezone', str(self.timezone))
        
        for task_data in tasks:
            # Create VTODO for tasks
            todo = Todo()
            
            todo.add('uid', task_data.get('id', str(uuid4())))
            todo.add('summary', task_data.get('name', 'Untitled Task'))
            
            # Due date
            if 'end_date' in task_data or 'end' in task_data:
                due_date = self._parse_date(task_data.get('end_date', task_data.get('end')))
                todo.add('due', due_date)
            
            # Start date
            if 'start_date' in task_data or 'start' in task_data:
                start_date = self._parse_date(task_data.get('start_date', task_data.get('start')))
                todo.add('dtstart', start_date)
            
            # Description with dependencies and resource info
            description_parts = []
            
            if 'description' in task_data:
                description_parts.append(task_data['description'])
            
            if 'dependencies' in task_data and task_data['dependencies']:
                deps = ', '.join(task_data['dependencies'])
                description_parts.append(f"Dependencies: {deps}")
            
            if 'required_resources' in task_data and task_data['required_resources']:
                resources = ', '.join(f"{k}: {v}" for k, v in task_data['required_resources'].items())
                description_parts.append(f"Required Resources: {resources}")
            
            if 'duration_days' in task_data:
                description_parts.append(f"Duration: {task_data['duration_days']} days")
            
            if description_parts:
                todo.add('description', '\n'.join(description_parts))
            
            # Priority (1-9, where 1 is highest)
            priority = task_data.get('priority', 5)
            todo.add('priority', min(9, max(1, int(priority))))
            
            # Status
            status_mapping = {
                'not_started': 'NEEDS-ACTION',
                'in_progress': 'IN-PROCESS',
                'completed': 'COMPLETED',
                'blocked': 'NEEDS-ACTION',
                'cancelled': 'CANCELLED'
            }
            
            status = status_mapping.get(task_data.get('status', 'not_started'), 'NEEDS-ACTION')
            todo.add('status', status)
            
            # Completion percentage
            if 'progress' in task_data:
                progress = int(task_data['progress'] * 100)
                todo.add('percent-complete', progress)
            
            # Categories
            categories = []
            if 'is_critical' in task_data and task_data['is_critical']:
                categories.append('Critical Path')
            if 'is_milestone' in task_data and task_data['is_milestone']:
                categories.append('Milestone')
            if task_data.get('event_type'):
                categories.append(task_data['event_type'])
            
            if categories:
                todo.add('categories', categories)
            
            # Creation timestamp
            now = datetime.now(self.timezone)
            todo.add('created', now)
            todo.add('dtstamp', now)
            
            cal.add_component(todo)
            
            # Also create calendar events for visual representation
            if ('start_date' in task_data or 'start' in task_data) and \
               ('end_date' in task_data or 'end' in task_data):
                
                event = Event()
                event.add('uid', f"event-{task_data.get('id', str(uuid4()))}")
                event.add('summary', f"[TASK] {task_data.get('name', 'Untitled Task')}")
                
                start_date = self._parse_date(task_data.get('start_date', task_data.get('start')))
                end_date = self._parse_date(task_data.get('end_date', task_data.get('end')))
                
                # For all-day events (typical for Gantt chart tasks)
                if isinstance(start_date, date) and not isinstance(start_date, datetime):
                    event.add('dtstart', start_date)
                    event.add('dtend', end_date + timedelta(days=1))  # ICS all-day events are exclusive
                else:
                    event.add('dtstart', start_date)
                    event.add('dtend', end_date)
                
                # Mark as transparent so it doesn't block calendar time
                event.add('transp', 'TRANSPARENT')
                
                # Add categories and status
                if categories:
                    event.add('categories', categories)
                
                event.add('description', '\n'.join(description_parts) if description_parts else '')
                event.add('created', now)
                event.add('dtstamp', now)
                
                cal.add_component(event)
        
        # Write to file
        with open(filename, 'wb') as f:
            f.write(cal.to_ical())
        
        return filename
    
    def export_mixed_calendar(self, 
                             events: List[Dict[str, Any]],
                             tasks: List[Dict[str, Any]], 
                             filename: str,
                             calendar_name: str = "Mixed Schedule") -> str:
        """Export both events and tasks to a single ICS file.
        
        Args:
            events: List of calendar events
            tasks: List of Gantt chart tasks
            filename: Output filename
            calendar_name: Name of the calendar
            
        Returns:
            Path to the created ICS file
        """
        cal = Calendar()
        cal.add('prodid', self.prodid)
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('x-wr-calname', calendar_name)
        cal.add('x-wr-timezone', str(self.timezone))
        
        # Add regular events
        for event_data in events:
            event = self._create_calendar_event(event_data)
            cal.add_component(event)
        
        # Add task-related events and todos
        for task_data in tasks:
            # Add as TODO
            todo = self._create_todo(task_data)
            cal.add_component(todo)
            
            # Add as calendar event for visual representation
            if self._has_valid_dates(task_data):
                event = self._create_task_event(task_data)
                cal.add_component(event)
        
        # Write to file
        with open(filename, 'wb') as f:
            f.write(cal.to_ical())
        
        return filename
    
    def create_calendar_subscription(self, 
                                   events: List[Dict[str, Any]],
                                   filename: str,
                                   refresh_interval_hours: int = 1) -> str:
        """Create an ICS file suitable for calendar subscription.
        
        Args:
            events: List of events
            filename: Output filename
            refresh_interval_hours: How often calendar apps should refresh
            
        Returns:
            Path to the created ICS file
        """
        cal = Calendar()
        cal.add('prodid', self.prodid)
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('method', 'PUBLISH')
        
        # Set refresh interval
        cal.add('x-published-ttl', f"PT{refresh_interval_hours}H")
        
        for event_data in events:
            event = self._create_calendar_event(event_data)
            cal.add_component(event)
        
        with open(filename, 'wb') as f:
            f.write(cal.to_ical())
        
        return filename
    
    def _create_calendar_event(self, event_data: Dict[str, Any]) -> Event:
        """Create a calendar event from event data."""
        event = Event()
        
        event.add('uid', event_data.get('id', str(uuid4())))
        event.add('summary', event_data.get('summary', 'Untitled Event'))
        
        start_time, end_time = self._parse_event_times(event_data)
        event.add('dtstart', start_time)
        event.add('dtend', end_time)
        
        if 'description' in event_data:
            event.add('description', event_data['description'])
        
        if 'location' in event_data:
            event.add('location', event_data['location'])
        
        # Add other fields...
        now = datetime.now(self.timezone)
        event.add('created', now)
        event.add('dtstamp', now)
        
        return event
    
    def _create_todo(self, task_data: Dict[str, Any]) -> Todo:
        """Create a TODO from task data."""
        todo = Todo()
        
        todo.add('uid', task_data.get('id', str(uuid4())))
        todo.add('summary', task_data.get('name', 'Untitled Task'))
        
        if 'end_date' in task_data or 'end' in task_data:
            due_date = self._parse_date(task_data.get('end_date', task_data.get('end')))
            todo.add('due', due_date)
        
        now = datetime.now(self.timezone)
        todo.add('created', now)
        todo.add('dtstamp', now)
        
        return todo
    
    def _create_task_event(self, task_data: Dict[str, Any]) -> Event:
        """Create a calendar event from task data for visual representation."""
        event = Event()
        
        event.add('uid', f"task-{task_data.get('id', str(uuid4()))}")
        event.add('summary', f"[TASK] {task_data.get('name', 'Untitled Task')}")
        
        start_date = self._parse_date(task_data.get('start_date', task_data.get('start')))
        end_date = self._parse_date(task_data.get('end_date', task_data.get('end')))
        
        event.add('dtstart', start_date)
        if isinstance(start_date, date) and not isinstance(start_date, datetime):
            event.add('dtend', end_date + timedelta(days=1))
        else:
            event.add('dtend', end_date)
        
        event.add('transp', 'TRANSPARENT')
        
        now = datetime.now(self.timezone)
        event.add('created', now)
        event.add('dtstamp', now)
        
        return event
    
    def _parse_event_times(self, event_data: Dict[str, Any]) -> tuple:
        """Parse event start and end times from various formats."""
        start = event_data.get('start', {})
        end = event_data.get('end', {})
        
        if isinstance(start, dict):
            if 'dateTime' in start:
                start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
            else:
                start_time = datetime.fromisoformat(start.get('date', '')).date()
        else:
            start_time = start if isinstance(start, (datetime, date)) else self._parse_date(str(start))
        
        if isinstance(end, dict):
            if 'dateTime' in end:
                end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
            else:
                end_time = datetime.fromisoformat(end.get('date', '')).date()
        else:
            end_time = end if isinstance(end, (datetime, date)) else self._parse_date(str(end))
        
        return start_time, end_time
    
    def _parse_date(self, date_str: Any) -> date:
        """Parse date from various formats."""
        if isinstance(date_str, (date, datetime)):
            return date_str
        
        if isinstance(date_str, str):
            try:
                return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            except ValueError:
                try:
                    return datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        
        raise ValueError(f"Unable to parse date: {date_str}")
    
    def _add_reminders(self, event: Event, reminders: List[Dict[str, Any]]):
        """Add reminder alarms to an event."""
        for reminder in reminders:
            alarm = Alarm()
            alarm.add('action', 'DISPLAY')
            alarm.add('description', 'Reminder')
            
            # Parse trigger time
            if 'minutes_before' in reminder:
                alarm.add('trigger', timedelta(minutes=-reminder['minutes_before']))
            elif 'hours_before' in reminder:
                alarm.add('trigger', timedelta(hours=-reminder['hours_before']))
            else:
                alarm.add('trigger', timedelta(minutes=-15))  # Default 15 minutes
            
            event.add_component(alarm)
    
    def _has_valid_dates(self, task_data: Dict[str, Any]) -> bool:
        """Check if task has valid start and end dates."""
        return (('start_date' in task_data or 'start' in task_data) and 
                ('end_date' in task_data or 'end' in task_data))
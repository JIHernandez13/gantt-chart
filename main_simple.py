#!/usr/bin/env python3
"""
Simple main application interface without Unicode characters.
"""

import argparse
import sys
from datetime import datetime, date, timedelta
from pathlib import Path

from scheduler import (
    GoogleCalendarManager,
    ScheduleOptimizer, 
    GanttPlanner,
    ScheduleVisualizer,
    ICSExporter
)
from scheduler.gantt_planner import Task, Resource, TaskStatus
from scheduler.schedule_optimizer import EventType, Priority


class SchedulerApp:
    """Main application class for the Gantt Chart Scheduler."""
    
    def __init__(self):
        """Initialize the scheduler application."""
        self.calendar_manager = None
        self.optimizer = ScheduleOptimizer()
        self.gantt_planner = GanttPlanner()
        self.visualizer = ScheduleVisualizer()
        self.ics_exporter = ICSExporter()
    
    def setup_google_calendar(self, credentials_path: str = "credentials.json"):
        """Set up Google Calendar integration."""
        try:
            self.calendar_manager = GoogleCalendarManager(credentials_path)
            print("Google Calendar integration set up successfully!")
            return True
        except FileNotFoundError:
            print(f"Credentials file not found at {credentials_path}")
            print("Please download your Google Calendar API credentials and place them at the specified path.")
            return False
        except Exception as e:
            print(f"Error setting up Google Calendar: {e}")
            return False
    
    def demo_schedule_optimization(self):
        """Demonstrate schedule optimization capabilities."""
        print("\nSCHEDULE OPTIMIZATION DEMO")
        print("=" * 50)
        
        # Create sample events
        today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        sample_events = [
            {
                'id': '1',
                'summary': 'Team Meeting',
                'start': {'dateTime': today.isoformat()},
                'end': {'dateTime': (today + timedelta(hours=1)).isoformat()},
                'event_type': 'meeting',
                'priority': 3,
                'is_flexible': False
            },
            {
                'id': '2', 
                'summary': 'Deep Work - Project A',
                'start': {'dateTime': (today + timedelta(hours=2)).isoformat()},
                'end': {'dateTime': (today + timedelta(hours=4)).isoformat()},
                'event_type': 'task',
                'priority': 4,
                'is_flexible': True
            },
            {
                'id': '3',
                'summary': 'Client Call',
                'start': {'dateTime': (today + timedelta(hours=5)).isoformat()},
                'end': {'dateTime': (today + timedelta(hours=5.5)).isoformat()},
                'event_type': 'meeting',
                'priority': 4,
                'is_flexible': False
            }
        ]
        
        print("Original Schedule:")
        for event in sample_events:
            start_time = datetime.fromisoformat(event['start']['dateTime'])
            end_time = datetime.fromisoformat(event['end']['dateTime'])
            print(f"  {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']}")
        
        # Optimize schedule
        optimized_events = self.optimizer.optimize_daily_schedule(sample_events, today)
        
        print("\nOptimized Schedule:")
        for event in optimized_events:
            start_time = datetime.fromisoformat(event['start']['dateTime'])
            end_time = datetime.fromisoformat(event['end']['dateTime'])
            print(f"  {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']}")
        
        # Get suggestions
        suggestions = self.optimizer.suggest_schedule_improvements(sample_events, today)
        print(f"\nSchedule Suggestions ({len(suggestions)}):")
        for suggestion in suggestions:
            print(f"  - {suggestion['message']} (Priority: {suggestion['severity']})")
        
        # Calculate score
        score = self.optimizer.calculate_schedule_score(optimized_events, today)
        print(f"\nSchedule Quality Score: {score:.1f}/100")
        
        return sample_events, optimized_events
    
    def demo_gantt_planning(self):
        """Demonstrate Gantt chart planning capabilities."""
        print("\nGANTT CHART PLANNING DEMO")  
        print("=" * 50)
        
        # Add resources
        self.gantt_planner.add_resource(Resource(
            name="Alice",
            capacity=1.0,
            skills={"programming", "analysis"}
        ))
        
        self.gantt_planner.add_resource(Resource(
            name="Bob", 
            capacity=1.0,
            skills={"design", "testing"}
        ))
        
        # Add tasks
        tasks_data = [
            {
                'id': 'task1',
                'name': 'Requirements Analysis',
                'duration_days': 3,
                'priority': 9,
                'required_resources': {'Alice': 1.0},
                'required_skills': {'analysis'}
            },
            {
                'id': 'task2',
                'name': 'System Design',
                'duration_days': 5,
                'priority': 8,
                'dependencies': ['task1'],
                'required_resources': {'Alice': 0.5, 'Bob': 0.5},
                'required_skills': {'programming', 'design'}
            },
            {
                'id': 'task3',
                'name': 'Implementation',
                'duration_days': 8,
                'priority': 9,
                'dependencies': ['task2'],
                'required_resources': {'Alice': 1.0},
                'required_skills': {'programming'}
            },
            {
                'id': 'task4',
                'name': 'Testing',
                'duration_days': 4,
                'priority': 7,
                'dependencies': ['task3'],
                'required_resources': {'Bob': 1.0},
                'required_skills': {'testing'}
            }
        ]
        
        # Create and add tasks
        for task_data in tasks_data:
            task = Task(
                id=task_data['id'],
                name=task_data['name'],
                duration_days=task_data['duration_days'],
                priority=task_data['priority'],
                dependencies=task_data.get('dependencies', []),
                required_resources=task_data.get('required_resources', {}),
                required_skills=set(task_data.get('required_skills', []))
            )
            self.gantt_planner.add_task(task)
        
        # Add dependencies
        dependencies = [
            ('task1', 'task2'),
            ('task2', 'task3'),
            ('task3', 'task4')
        ]
        
        for pred, succ in dependencies:
            self.gantt_planner.add_dependency(pred, succ)
        
        # Schedule project
        result = self.gantt_planner.schedule_project(method='cpm')
        
        if 'error' in result:
            print(f"Scheduling Error: {result['error']}")
            return None
        
        print("Project Scheduling Results:")
        print(f"  Project Duration: {result['total_duration']} days")
        print(f"  Critical Path: {' -> '.join(result['critical_path'])}")
        
        print("\nTask Schedule:")
        for task_id, task in self.gantt_planner.tasks.items():
            if task.start_date and task.end_date:
                critical = "[CRITICAL]" if task.is_critical else "          "
                print(f"  {critical} {task.name}: {task.start_date} to {task.end_date}")
        
        return tasks_data
    
    def run_simple_demo(self):
        """Run simplified demonstration."""
        print("GANTT CHART SCHEDULER - DEMONSTRATION")
        print("=" * 60)
        
        # Schedule optimization demo
        events, optimized_events = self.demo_schedule_optimization()
        
        # Gantt planning demo  
        tasks_data = self.demo_gantt_planning()
        
        print("\nDEMO COMPLETED SUCCESSFULLY!")
        print("Key features demonstrated:")
        print("  - Schedule optimization with energy-aware placement")
        print("  - Gantt chart planning with dependency tracking")
        print("  - Critical path identification")
        print("  - Resource management and allocation")


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(description="Gantt Chart Scheduler")
    parser.add_argument(
        '--demo', 
        action='store_true',
        help='Run demonstration of core features'
    )
    
    args = parser.parse_args()
    
    app = SchedulerApp()
    
    if args.demo:
        print("Starting demonstration...")
        app.run_simple_demo()
    else:
        print("Gantt Chart Scheduler")
        print("Use --demo to run a demonstration")
        print("Use --help for more options")


if __name__ == '__main__':
    main()
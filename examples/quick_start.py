#!/usr/bin/env python3
"""
Quick start example for the Gantt Chart Scheduler.

This example demonstrates basic usage of the key features:
- Schedule optimization
- Gantt chart planning
- Visualization
- ICS export
"""

from datetime import datetime, timedelta, date
from scheduler import (
    GoogleCalendarManager,
    ScheduleOptimizer,
    GanttPlanner, 
    ScheduleVisualizer,
    ICSExporter
)
from scheduler.gantt_planner import Task, Resource
from scheduler.schedule_optimizer import EventType, Priority


def optimize_daily_schedule():
    """Example: Optimize a daily schedule."""
    print("📅 Daily Schedule Optimization Example")
    print("-" * 40)
    
    optimizer = ScheduleOptimizer()
    
    # Create sample events for today
    today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    events = [
        {
            'id': '1',
            'summary': 'Morning Team Standup',
            'start': {'dateTime': today.isoformat()},
            'end': {'dateTime': (today + timedelta(minutes=30)).isoformat()},
            'event_type': 'meeting',
            'priority': 3,
            'is_flexible': False
        },
        {
            'id': '2',
            'summary': 'Deep Work Block',
            'start': {'dateTime': (today + timedelta(hours=1)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=3)).isoformat()},
            'event_type': 'task', 
            'priority': 4,
            'is_flexible': True
        },
        {
            'id': '3',
            'summary': 'Client Presentation',
            'start': {'dateTime': (today + timedelta(hours=4)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=5)).isoformat()},
            'event_type': 'meeting',
            'priority': 4,
            'is_flexible': False
        }
    ]
    
    # Optimize the schedule
    optimized_events = optimizer.optimize_daily_schedule(events, today)
    
    # Get improvement suggestions
    suggestions = optimizer.suggest_schedule_improvements(events, today)
    
    print("Original vs Optimized Schedule:")
    for i, (orig, opt) in enumerate(zip(events, optimized_events)):
        orig_start = datetime.fromisoformat(orig['start']['dateTime'])
        opt_start = datetime.fromisoformat(opt['start']['dateTime'])
        print(f"  {orig['summary']}:")
        print(f"    Original: {orig_start.strftime('%H:%M')}")
        print(f"    Optimized: {opt_start.strftime('%H:%M')}")
    
    if suggestions:
        print(f"\nSuggestions ({len(suggestions)}):")
        for suggestion in suggestions:
            print(f"  • {suggestion['message']}")
    
    return optimized_events


def create_project_plan():
    """Example: Create and schedule a project plan."""
    print("\n📋 Project Planning Example")
    print("-" * 40)
    
    planner = GanttPlanner(project_start=date.today())
    
    # Add team members as resources
    planner.add_resource(Resource("Sarah", capacity=1.0, skills={"backend", "database"}))
    planner.add_resource(Resource("Mike", capacity=1.0, skills={"frontend", "ui"}))
    planner.add_resource(Resource("Alex", capacity=0.5, skills={"testing", "qa"}))  # Part-time
    
    # Define project tasks
    tasks = [
        Task("design", "System Design", duration_days=3, priority=9),
        Task("backend", "Backend Development", duration_days=8, priority=8, 
             dependencies=["design"], required_resources={"Sarah": 1.0}),
        Task("frontend", "Frontend Development", duration_days=6, priority=8,
             dependencies=["design"], required_resources={"Mike": 1.0}),
        Task("integration", "System Integration", duration_days=3, priority=7,
             dependencies=["backend", "frontend"], required_resources={"Sarah": 0.5, "Mike": 0.5}),
        Task("testing", "Testing & QA", duration_days=4, priority=6,
             dependencies=["integration"], required_resources={"Alex": 0.5})
    ]
    
    # Add tasks to planner
    for task in tasks:
        planner.add_task(task)
    
    # Schedule the project
    result = planner.schedule_project(method='cpm')
    
    if 'error' not in result:
        print(f"Project scheduled successfully!")
        print(f"Total duration: {result['total_duration']} days")
        print(f"Critical path: {' → '.join(result['critical_path'])}")
        
        print("\nTask Schedule:")
        for task_id, task in planner.tasks.items():
            if task.start_date:
                status = "⭐" if task.is_critical else "  "
                print(f"  {status} {task.name}: {task.start_date} to {task.end_date}")
        
        # Get project metrics
        metrics = planner.calculate_project_metrics()
        print(f"\nProject Metrics:")
        print(f"  Total tasks: {metrics['total_tasks']}")
        print(f"  Total work days: {metrics['total_work_days']}")
        
        return tasks
    
    return []


def visualize_schedule(events):
    """Example: Create visualizations."""
    print("\n📊 Visualization Example") 
    print("-" * 40)
    
    visualizer = ScheduleVisualizer()
    today = datetime.now()
    
    try:
        # Create daily schedule plot
        fig = visualizer.plot_daily_schedule(events, today)
        fig.savefig('example_schedule.png', dpi=150, bbox_inches='tight')
        print("📈 Daily schedule chart saved as 'example_schedule.png'")
        
        # Create weekly heatmap
        week_start = today.date() - timedelta(days=today.weekday())
        fig2 = visualizer.plot_weekly_heatmap(events, week_start)
        fig2.savefig('example_heatmap.png', dpi=150, bbox_inches='tight')  
        print("📈 Weekly heatmap saved as 'example_heatmap.png'")
        
        # Close figures to free memory
        import matplotlib.pyplot as plt
        plt.close('all')
        
    except Exception as e:
        print(f"⚠️ Visualization error: {e}")
        print("Make sure matplotlib is installed and you have a display available.")


def export_to_calendar(events, tasks):
    """Example: Export to ICS calendar files."""
    print("\n📁 Calendar Export Example")
    print("-" * 40)
    
    exporter = ICSExporter()
    
    try:
        # Export daily schedule
        schedule_file = exporter.export_schedule_to_ics(
            events, 
            'example_schedule.ics',
            'My Optimized Schedule'
        )
        print(f"📄 Schedule exported to {schedule_file}")
        
        # Export project tasks
        if tasks:
            # Convert Task objects to dict format for export
            task_dicts = []
            for task in tasks:
                task_dict = {
                    'id': task.id,
                    'name': task.name,
                    'duration_days': task.duration_days,
                    'priority': task.priority
                }
                if task.start_date:
                    task_dict['start_date'] = task.start_date
                if task.end_date:
                    task_dict['end_date'] = task.end_date
                    
                task_dicts.append(task_dict)
            
            gantt_file = exporter.export_gantt_to_ics(
                task_dicts,
                'example_project.ics', 
                'My Project Plan'
            )
            print(f"📄 Project plan exported to {gantt_file}")
        
        print("\n💡 Import these .ics files into Google Calendar, Outlook, or any calendar app!")
        
    except Exception as e:
        print(f"⚠️ Export error: {e}")


def google_calendar_example():
    """Example: Google Calendar integration (requires credentials)."""
    print("\n☁️ Google Calendar Integration Example")
    print("-" * 40)
    
    try:
        # Initialize calendar manager (requires credentials.json)
        calendar = GoogleCalendarManager()
        
        # Get upcoming events
        events = calendar.get_events(max_results=10)
        print(f"Found {len(events)} upcoming events:")
        
        for event in events[:3]:  # Show first 3
            start = event['start'].get('dateTime', event['start'].get('date'))
            summary = event.get('summary', 'No title')
            print(f"  • {summary} at {start}")
        
        return events
        
    except FileNotFoundError:
        print("❌ Google Calendar credentials not found.")
        print("To use Google Calendar integration:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a project and enable the Calendar API")
        print("3. Download credentials.json to this directory")
        return []
    
    except Exception as e:
        print(f"⚠️ Google Calendar error: {e}")
        return []


def main():
    """Run all examples."""
    print("🚀 Gantt Chart Scheduler - Quick Start Examples")
    print("=" * 60)
    
    # Example 1: Schedule optimization
    optimized_events = optimize_daily_schedule()
    
    # Example 2: Project planning
    tasks = create_project_plan()
    
    # Example 3: Visualization
    visualize_schedule(optimized_events)
    
    # Example 4: Calendar export
    export_to_calendar(optimized_events, tasks)
    
    # Example 5: Google Calendar (optional)
    google_events = google_calendar_example()
    
    print("\n🎉 Quick start examples completed!")
    print("\nNext steps:")
    print("  • Customize the optimization parameters")
    print("  • Add your own tasks and resources")
    print("  • Set up Google Calendar integration")
    print("  • Explore the interactive visualizations")


if __name__ == '__main__':
    main()
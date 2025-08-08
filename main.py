#!/usr/bin/env python3
"""
Main application interface for the Gantt Chart Scheduler.

This module provides a command-line interface and demonstration of the
schedule visualization, optimization, and Gantt chart planning capabilities.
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
from scheduler.gantt_planner import Task, Resource, TaskStatus, Priority
from scheduler.schedule_optimizer import EventType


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
            print("✅ Google Calendar integration set up successfully!")
            return True
        except FileNotFoundError:
            print(f"❌ Credentials file not found at {credentials_path}")
            print("Please download your Google Calendar API credentials and place them at the specified path.")
            return False
        except Exception as e:
            print(f"❌ Error setting up Google Calendar: {e}")
            return False
    
    def demo_schedule_optimization(self):
        """Demonstrate schedule optimization capabilities."""
        print("\n🔧 Schedule Optimization Demo")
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
            },
            {
                'id': '4',
                'summary': 'Email Processing',
                'start': {'dateTime': (today + timedelta(hours=6)).isoformat()},
                'end': {'dateTime': (today + timedelta(hours=6.5)).isoformat()},
                'event_type': 'task',
                'priority': 2,
                'is_flexible': True
            }
        ]
        
        print("📅 Original Schedule:")
        for event in sample_events:
            start_time = datetime.fromisoformat(event['start']['dateTime'])
            end_time = datetime.fromisoformat(event['end']['dateTime'])
            print(f"  {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']}")
        
        # Optimize schedule
        optimized_events = self.optimizer.optimize_daily_schedule(sample_events, today)
        
        print("\n🎯 Optimized Schedule:")
        for event in optimized_events:
            start_time = datetime.fromisoformat(event['start']['dateTime'])
            end_time = datetime.fromisoformat(event['end']['dateTime'])
            print(f"  {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']}")
        
        # Get suggestions
        suggestions = self.optimizer.suggest_schedule_improvements(sample_events, today)
        print(f"\n💡 Schedule Suggestions ({len(suggestions)}):")
        for suggestion in suggestions:
            print(f"  • {suggestion['message']} (Priority: {suggestion['severity']})")
        
        # Calculate score
        score = self.optimizer.calculate_schedule_score(optimized_events, today)
        print(f"\n📊 Schedule Quality Score: {score:.1f}/100")
        
        return sample_events, optimized_events
    
    def demo_gantt_planning(self):
        """Demonstrate Gantt chart planning capabilities."""
        print("\n📋 Gantt Chart Planning Demo")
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
                'name': 'UI Mockups',
                'duration_days': 3,
                'priority': 6,
                'dependencies': ['task1'],
                'required_resources': {'Bob': 1.0},
                'required_skills': {'design'}
            },
            {
                'id': 'task4',
                'name': 'Backend Development',
                'duration_days': 8,
                'priority': 9,
                'dependencies': ['task2'],
                'required_resources': {'Alice': 1.0},
                'required_skills': {'programming'}
            },
            {
                'id': 'task5',
                'name': 'Frontend Development', 
                'duration_days': 6,
                'priority': 8,
                'dependencies': ['task2', 'task3'],
                'required_resources': {'Bob': 1.0},
                'required_skills': {'programming', 'design'}
            },
            {
                'id': 'task6',
                'name': 'Testing & QA',
                'duration_days': 4,
                'priority': 7,
                'dependencies': ['task4', 'task5'],
                'required_resources': {'Alice': 0.5, 'Bob': 0.5},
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
            ('task1', 'task3'), 
            ('task2', 'task4'),
            ('task2', 'task5'),
            ('task3', 'task5'),
            ('task4', 'task6'),
            ('task5', 'task6')
        ]
        
        for pred, succ in dependencies:
            self.gantt_planner.add_dependency(pred, succ)
        
        # Schedule project
        result = self.gantt_planner.schedule_project(method='cmp')
        
        if 'error' in result:
            print(f"❌ Scheduling Error: {result['error']}")
            return None
        
        print("📈 Project Scheduling Results:")
        print(f"  📅 Project Duration: {result['total_duration']} days")
        print(f"  🎯 Critical Path: {' → '.join(result['critical_path'])}")
        
        print("\n📋 Task Schedule:")
        for task_id, task in self.gantt_planner.tasks.items():
            if task.start_date and task.end_date:
                critical = "⭐" if task.is_critical else "  "
                print(f"  {critical} {task.name}: {task.start_date} to {task.end_date}")
        
        # Get parallel tasks
        parallel_groups = self.gantt_planner.identify_parallel_tasks()
        if parallel_groups:
            print(f"\n🔄 Parallel Task Groups ({len(parallel_groups)}):")
            for i, group in enumerate(parallel_groups, 1):
                task_names = [self.gantt_planner.tasks[tid].name for tid in group]
                print(f"  Group {i}: {', '.join(task_names)}")
        
        # Get optimization suggestions  
        suggestions = self.gantt_planner.suggest_optimizations()
        if suggestions:
            print(f"\n💡 Optimization Suggestions ({len(suggestions)}):")
            for suggestion in suggestions:
                print(f"  • {suggestion['message']} (Priority: {suggestion['severity']})")
        
        # Calculate metrics
        metrics = self.gantt_planner.calculate_project_metrics()
        print(f"\n📊 Project Metrics:")
        print(f"  Total Tasks: {metrics['total_tasks']}")
        print(f"  Completed: {metrics['completed_tasks']}")
        print(f"  In Progress: {metrics['in_progress_tasks']}")
        print(f"  Completion: {metrics['completion_percentage']:.1f}%")
        
        return tasks_data
    
    def demo_visualization(self, events, optimized_events):
        """Demonstrate visualization capabilities."""
        print("\n📊 Visualization Demo")
        print("=" * 50)
        
        target_date = datetime.now()
        
        # Create daily schedule plot
        print("Creating daily schedule visualization...")
        fig1 = self.visualizer.plot_daily_schedule(events, target_date)
        fig1.savefig('daily_schedule_original.png', dpi=150, bbox_inches='tight')
        print("📈 Original daily schedule saved as 'daily_schedule_original.png'")
        
        # Create optimized schedule plot  
        fig2 = self.visualizer.plot_daily_schedule(optimized_events, target_date, 
                                                   title="Optimized Daily Schedule")
        fig2.savefig('daily_schedule_optimized.png', dpi=150, bbox_inches='tight')
        print("📈 Optimized daily schedule saved as 'daily_schedule_optimized.png'")
        
        # Create comparison plot
        fig3 = self.visualizer.plot_schedule_optimization(events, optimized_events, target_date)
        fig3.savefig('schedule_comparison.png', dpi=150, bbox_inches='tight')
        print("📈 Schedule comparison saved as 'schedule_comparison.png'")
        
        # Create weekly heatmap
        week_start = target_date.date() - timedelta(days=target_date.weekday())
        fig4 = self.visualizer.plot_weekly_heatmap(events, week_start)
        fig4.savefig('weekly_heatmap.png', dpi=150, bbox_inches='tight')
        print("📈 Weekly heatmap saved as 'weekly_heatmap.png'")
        
        # Close figures to free memory
        import matplotlib.pyplot as plt
        plt.close('all')
    
    def demo_gantt_visualization(self, tasks_data):
        """Demonstrate Gantt chart visualization."""
        print("\nCreating Gantt chart visualization...")
        
        # Convert tasks to visualization format
        vis_tasks = []
        for task_id, task in self.gantt_planner.tasks.items():
            if task.start_date and task.end_date:
                vis_tasks.append({
                    'name': task.name,
                    'start': task.start_date,
                    'end': task.end_date,
                    'dependencies': task.dependencies,
                    'resource': list(task.required_resources.keys())[0] if task.required_resources else 'Unassigned'
                })
        
        if vis_tasks:
            # Matplotlib Gantt chart
            fig = self.visualizer.plot_gantt_chart(vis_tasks, interactive=False)
            fig.savefig('gantt_chart.png', dpi=150, bbox_inches='tight')
            print("📈 Gantt chart saved as 'gantt_chart.png'")
            
            # Interactive Plotly Gantt chart
            try:
                plotly_fig = self.visualizer.plot_gantt_chart(vis_tasks, interactive=True)
                plotly_fig.write_html('gantt_chart_interactive.html')
                print("📈 Interactive Gantt chart saved as 'gantt_chart_interactive.html'")
            except Exception as e:
                print(f"⚠️ Could not create interactive Gantt chart: {e}")
    
    def demo_ics_export(self, events, tasks_data):
        """Demonstrate ICS export capabilities."""
        print("\n📁 ICS Export Demo")
        print("=" * 50)
        
        # Export schedule to ICS
        schedule_file = self.ics_exporter.export_schedule_to_ics(
            events, 'schedule_export.ics', 'Daily Schedule'
        )
        print(f"📄 Schedule exported to {schedule_file}")
        
        # Export Gantt chart to ICS
        gantt_file = self.ics_exporter.export_gantt_to_ics(
            tasks_data, 'gantt_export.ics', 'Project Tasks'
        )
        print(f"📄 Gantt chart exported to {gantt_file}")
        
        # Export mixed calendar
        mixed_file = self.ics_exporter.export_mixed_calendar(
            events, tasks_data, 'mixed_schedule.ics', 'Complete Schedule'
        )
        print(f"📄 Mixed calendar exported to {mixed_file}")
        
        print("\nℹ️ You can import these ICS files into Google Calendar, Outlook, or any other calendar application.")
    
    def run_full_demo(self):
        """Run complete demonstration of all features."""
        print("🚀 Gantt Chart Scheduler - Full Demo")
        print("=" * 60)
        
        # Schedule optimization demo
        events, optimized_events = self.demo_schedule_optimization()
        
        # Gantt planning demo  
        tasks_data = self.demo_gantt_planning()
        
        if tasks_data:
            # Visualization demos
            self.demo_visualization(events, optimized_events)
            self.demo_gantt_visualization(tasks_data)
            
            # Export demo
            self.demo_ics_export(optimized_events, tasks_data)
        
        print("\n🎉 Demo completed successfully!")
        print("Check the generated files in the current directory.")


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(description="Gantt Chart Scheduler")
    parser.add_argument(
        '--demo', 
        action='store_true',
        help='Run full demonstration of all features'
    )
    parser.add_argument(
        '--google-credentials',
        default='credentials.json',
        help='Path to Google Calendar API credentials file'
    )
    
    args = parser.parse_args()
    
    app = SchedulerApp()
    
    if args.demo:
        print("Starting full demo...")
        app.run_full_demo()
    else:
        print("Gantt Chart Scheduler")
        print("Use --demo to run a demonstration of all features")
        print("Use --help for more options")
        
        # Try to set up Google Calendar if credentials exist
        if Path(args.google_credentials).exists():
            app.setup_google_calendar(args.google_credentials)
        else:
            print(f"\nℹ️ Google Calendar credentials not found at {args.google_credentials}")
            print("To enable Google Calendar integration, download your credentials file from:")
            print("https://console.cloud.google.com/apis/credentials")


if __name__ == '__main__':
    main()
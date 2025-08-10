#!/usr/bin/env python3
"""
Simple demo without external dependencies to show the core functionality.
"""

import os
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

# Add the scheduler module to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4
from datetime import date, datetime, timedelta

from scheduler import GanttPlanner, ScheduleOptimizer
from scheduler.gantt_planner import Task
from scheduler.schedule_optimizer import EventType, Priority


def run_schedule_demo():
    print("SCHEDULE OPTIMIZATION DEMO")
    print("=" * 50)
    optimizer = ScheduleOptimizer()
    today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    events = [
        {
            'id': '1',
            'summary': 'Team Standup',
            'start': {'dateTime': today.isoformat()},
            'end': {'dateTime': (today + timedelta(hours=0.5)).isoformat()},
            'event_type': EventType.MEETING.value,
            'priority': Priority.MEDIUM.value,
            'is_flexible': False
        },
        {
            'id': '2',
            'summary': 'Deep Work - Code Review',
            'start': {'dateTime': (today + timedelta(hours=6)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=8)).isoformat()},
            'event_type': EventType.TASK.value,
            'priority': Priority.HIGH.value,
            'is_flexible': True
        },
        {
            'id': '3',
            'summary': 'Client Call',
            'start': {'dateTime': (today + timedelta(hours=4)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=5)).isoformat()},
            'event_type': EventType.MEETING.value,
            'priority': Priority.HIGH.value,
            'is_flexible': False
        },
        {
            'id': '4',
            'summary': 'Email Processing',
            'start': {'dateTime': (today + timedelta(hours=7)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=7.5)).isoformat()},
            'event_type': EventType.TASK.value,
            'priority': Priority.LOW.value,
            'is_flexible': True
        }
    ]
    print("📅 ORIGINAL SCHEDULE:")
    for event in sorted(events, key=lambda e: e['start']['dateTime']):
        start_time = datetime.fromisoformat(event['start']['dateTime'])
        end_time = datetime.fromisoformat(event['end']['dateTime'])
        flexible = "🔄" if event.get('is_flexible') else "📌"
        priority = "⭐" * event.get('priority', 1)
        print(f"  {flexible} {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']} {priority}")
    optimized = optimizer.optimize_daily_schedule(events, today)
    print("\n🏁 OPTIMIZED SCHEDULE:")
    for event in sorted(optimized, key=lambda e: e['start']['dateTime']):
        start_time = datetime.fromisoformat(event['start']['dateTime'])
        end_time = datetime.fromisoformat(event['end']['dateTime'])
        flexible = "🔄" if event.get('is_flexible') else "📌"
        priority = "⭐" * event.get('priority', 1)
        energy = optimizer.productivity_curve.get(start_time.hour, 0.5)
        energy_bar = "🟢" if energy >= 0.9 else "🟡" if energy >= 0.7 else "🔴"
        print(f"  {flexible} {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']} {priority} {energy_bar}")
    suggestions = optimizer.suggest_schedule_improvements(events, today)
    print(f"\n💡 IMPROVEMENT SUGGESTIONS ({len(suggestions)}):")
    for suggestion in suggestions:
        severity_icon = "🚨" if suggestion['severity'] == 'high' else "⚠️" if suggestion['severity'] == 'medium' else "ℹ️"
        print(f"  {severity_icon} {suggestion['message']}")
    original_score = optimizer.calculate_schedule_score(events, today)
    optimized_score = optimizer.calculate_schedule_score(optimized, today)
    print(f"\n📊 SCHEDULE SCORES:")
    print(f"  Original: {original_score:.1f}/100")
    print(f"  Optimized: {optimized_score:.1f}/100")
    improvement = optimized_score - original_score
    print(f"  Improvement: {'+' if improvement >= 0 else ''}{improvement:.1f} points")
    return events, optimized

            'end': {'dateTime': (today + timedelta(hours=0.5)).isoformat()},
    print("\n📋 GANTT CHART PLANNING DEMO")
    print("=" * 50)
    planner = GanttPlanner(project_start=date.today())
    tasks = [
        Task("requirements", "Requirements Analysis", 3, [], 9),
        Task("design", "System Design", 5, ["requirements"], 8),
        Task("ui_design", "UI/UX Design", 4, ["requirements"], 7),
        Task("backend", "Backend Development", 8, ["design"], 9),
        Task("frontend", "Frontend Development", 6, ["design", "ui_design"], 8),
        Task("api", "API Integration", 3, ["backend", "frontend"], 7),
        Task("testing", "Testing & QA", 5, ["api"], 8),
        Task("deployment", "Deployment", 2, ["testing"], 6)
    ]
    for task in tasks:
        planner.add_task(task)
    print("📋 PROJECT TASKS:")
    for task in tasks:
        deps = " (depends on: " + ", ".join(task.dependencies) + ")" if task.dependencies else ""
        priority_stars = "⭐" * (task.priority // 2)
        print(f"  • {task.name} - {task.duration_days} days {priority_stars}{deps}")
    result = planner.schedule_project(method='cpm')
    if result.get('success'):
        print(f"\n📈 SCHEDULING RESULTS:")
        print(f"  🏁 Project Duration: {result['total_duration']} working days")
        print(f"  📅 Project End: {result['project_end']}")
        print(f"  🏆 Critical Path: {' -> '.join([planner.tasks[tid].name for tid in result['critical_path']])}")
        print(f"\n📋 DETAILED SCHEDULE:")
        for task_id in sorted(planner.tasks.keys(), key=lambda tid: planner.tasks[tid].start_date or date.max):
            task = planner.tasks[task_id]
            if task.start_date:
                critical = "⭐" if task_id in result['critical_path'] else "  "
                duration_bar = "█" * min(10, int(task.duration_days))
                print(f"  {critical} {task.name:<25} │ {task.start_date} to {task.end_date} │ {duration_bar}")
        parallel_groups = planner.identify_parallel_tasks() if hasattr(planner, 'identify_parallel_tasks') else []
        if parallel_groups:
            print(f"\n🔄 PARALLEL TASK OPPORTUNITIES ({len(parallel_groups)} groups):")
            for i, group in enumerate(parallel_groups, 1):
                task_names = [planner.tasks[tid].name for tid in group]
                print(f"  Group {i}: {', '.join(task_names)} (can run simultaneously)")
        return tasks, result
    else:
        print(f"❌ Scheduling failed: {result.get('error', 'Unknown error')}")
        return tasks, None

            'event_type': 'meeting',
    print("\n⚡ PRODUCTIVITY CURVE")
    print("=" * 50)
    optimizer = ScheduleOptimizer()
    print("Energy levels throughout the day (higher = better for important tasks):")
    for hour in sorted(optimizer.productivity_curve.keys()):
        energy = optimizer.productivity_curve[hour]
        bar_length = int(energy * 20)
        bar = "█" * bar_length + "░" * (20 - bar_length)
        energy_label = "🟢 High" if energy >= 0.9 else "🟡 Medium" if energy >= 0.7 else "🔴 Low"
        print(f"  {hour:2d}:00 │{bar}│ {energy:.1f} {energy_label}")

            'priority': 3,
    print("🚀 GANTT CHART SCHEDULER - DEMO")
    print("=" * 60)
    print("Demonstrating schedule optimization and project planning capabilities")
    print("=" * 60)
    print_productivity_curve()
    events, optimized_events = run_schedule_demo()
    tasks, gantt_result = run_gantt_demo()
    print("\n🎉 DEMO SUMMARY")
    print("=" * 50)
    print("✅ Schedule Optimization: Moved flexible tasks to high-energy time slots")
    print("✅ Gantt Planning: Created project schedule with dependency tracking")
    print("✅ Parallel Analysis: Identified tasks that can run simultaneously")
    print("✅ Critical Path: Found the longest sequence of dependent tasks")
    print(f"\n🔧 KEY CAPABILITIES DEMONSTRATED:")
    print(f"  • Energy-aware scheduling (moves important tasks to peak hours)")
    print(f"  • Dependency management (ensures prerequisites are completed first)")
    print(f"  • Resource optimization (identifies parallelization opportunities)")
    print(f"  • Schedule scoring (quantifies schedule quality)")
    print(f"  • Smart suggestions (recommends breaks and improvements)")
    print(f"\n💡 NEXT STEPS:")
    print(f"  • Install full dependencies: poetry install")
    print(f"  • Set up Google Calendar integration")
    print(f"  • Generate visual charts and export ICS files")
    print(f"  • Customize productivity curves for your schedule")
    print(f"\n📦 Full feature set available with dependencies installed!")

if __name__ == "__main__":
    main()
            'is_flexible': False
        },
        {
            'id': '2',
            'summary': 'Deep Work - Code Review',
            'start': {'dateTime': (today + timedelta(hours=6)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=8)).isoformat()},
            'event_type': 'task',
            'priority': 4,
            'is_flexible': True
        },
        {
            'id': '3',
            'summary': 'Client Call',
            'start': {'dateTime': (today + timedelta(hours=4)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=5)).isoformat()},
            'event_type': 'meeting',
            'priority': 4,
            'is_flexible': False
        },
        {
            'id': '4',
            'summary': 'Email Processing',
            'start': {'dateTime': (today + timedelta(hours=7)).isoformat()},
            'end': {'dateTime': (today + timedelta(hours=7.5)).isoformat()},
            'event_type': 'task',
            'priority': 2,
            'is_flexible': True
        }
    ]

    print("📅 ORIGINAL SCHEDULE:")
    for event in sorted(events, key=lambda e: e['start']['dateTime']):
        start_time = datetime.fromisoformat(event['start']['dateTime'])
        end_time = datetime.fromisoformat(event['end']['dateTime'])
        flexible = "🔄" if event.get('is_flexible') else "📌"
        priority = "⭐" * event.get('priority', 1)
        print(f"  {flexible} {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']} {priority}")

    # Optimize schedule
    optimized = optimizer.optimize_schedule(events)

    print("\n🎯 OPTIMIZED SCHEDULE:")
    for event in sorted(optimized, key=lambda e: e['start']['dateTime']):
        start_time = datetime.fromisoformat(event['start']['dateTime'])
        end_time = datetime.fromisoformat(event['end']['dateTime'])
        flexible = "🔄" if event.get('is_flexible') else "📌"
        priority = "⭐" * event.get('priority', 1)
        energy = optimizer.productivity_curve.get(start_time.hour, 0.5)
        energy_bar = "🟢" if energy >= 0.9 else "🟡" if energy >= 0.7 else "🔴"
        print(f"  {flexible} {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}: {event['summary']} {priority} {energy_bar}")

    # Get suggestions
    suggestions = optimizer.suggest_improvements(events)
    print(f"\n💡 IMPROVEMENT SUGGESTIONS ({len(suggestions)}):")
    for suggestion in suggestions:
        severity_icon = "🚨" if suggestion['severity'] == 'high' else "⚠️" if suggestion['severity'] == 'medium' else "ℹ️"
        print(f"  {severity_icon} {suggestion['message']}")

    # Calculate scores
    original_score = optimizer.calculate_score(events)
    optimized_score = optimizer.calculate_score(optimized)
    print(f"\n📊 SCHEDULE SCORES:")
    print(f"  Original: {original_score:.1f}/100")
    print(f"  Optimized: {optimized_score:.1f}/100")
    improvement = optimized_score - original_score
    print(f"  Improvement: {'+' if improvement >= 0 else ''}{improvement:.1f} points")

    return events, optimized

def run_gantt_demo():
    """Demonstrate Gantt chart planning."""
    print("\n📋 GANTT CHART PLANNING DEMO")
    print("=" * 50)

    planner = SimpleGanttPlanner()

    # Define a software project
    tasks = [
        SimpleTask("requirements", "Requirements Analysis", 3, [], 9),
        SimpleTask("design", "System Design", 5, ["requirements"], 8),
        SimpleTask("ui_design", "UI/UX Design", 4, ["requirements"], 7),
        SimpleTask("backend", "Backend Development", 8, ["design"], 9),
        SimpleTask("frontend", "Frontend Development", 6, ["design", "ui_design"], 8),
        SimpleTask("api", "API Integration", 3, ["backend", "frontend"], 7),
        SimpleTask("testing", "Testing & QA", 5, ["api"], 8),
        SimpleTask("deployment", "Deployment", 2, ["testing"], 6)
    ]

    # Add tasks to planner
    for task in tasks:
        planner.add_task(task)

    print("📋 PROJECT TASKS:")
    for task in tasks:
        deps = " (depends on: " + ", ".join(task.dependencies) + ")" if task.dependencies else ""
        priority_stars = "⭐" * (task.priority // 2)
        print(f"  • {task.name} - {task.duration_days} days {priority_stars}{deps}")

    # Schedule project
    result = planner.schedule_project()

    if result.get('success'):
        print(f"\n📈 SCHEDULING RESULTS:")
        print(f"  🏁 Project Duration: {result['total_duration']} working days")
        print(f"  📅 Project End: {result['project_end']}")
        print(f"  🎯 Critical Path: {' → '.join([planner.tasks[tid].name for tid in result['critical_path']])}")

        print(f"\n📋 DETAILED SCHEDULE:")
        for task_id in sorted(planner.tasks.keys(), key=lambda tid: planner.tasks[tid].start_date or date.max):
            task = planner.tasks[task_id]
            if task.start_date:
                critical = "⭐" if task_id in result['critical_path'] else "  "
                duration_bar = "█" * min(10, int(task.duration_days))
                print(f"  {critical} {task.name:<25} │ {task.start_date} to {task.end_date} │ {duration_bar}")

        # Find parallel tasks
        parallel_groups = planner.get_parallel_tasks()
        if parallel_groups:
            print(f"\n🔄 PARALLEL TASK OPPORTUNITIES ({len(parallel_groups)} groups):")
            for i, group in enumerate(parallel_groups, 1):
                task_names = [planner.tasks[tid].name for tid in group]
                print(f"  Group {i}: {', '.join(task_names)} (can run simultaneously)")

        return tasks, result
    else:
        print(f"❌ Scheduling failed: {result.get('error', 'Unknown error')}")
        return tasks, None

def print_productivity_curve():
    """Show the productivity curve used for optimization."""
    print("\n⚡ PRODUCTIVITY CURVE")
    print("=" * 50)

    optimizer = SimpleScheduleOptimizer()
    print("Energy levels throughout the day (higher = better for important tasks):")

    for hour in sorted(optimizer.productivity_curve.keys()):
        energy = optimizer.productivity_curve[hour]
        bar_length = int(energy * 20)  # Scale to 20 characters
        bar = "█" * bar_length + "░" * (20 - bar_length)
        energy_label = "🟢 High" if energy >= 0.9 else "🟡 Medium" if energy >= 0.7 else "🔴 Low"
        print(f"  {hour:2d}:00 │{bar}│ {energy:.1f} {energy_label}")

def main():
    """Run the complete demo."""
    print("🚀 GANTT CHART SCHEDULER - DEMO")
    print("=" * 60)
    print("Demonstrating schedule optimization and project planning capabilities")
    print("=" * 60)

    # Show productivity curve
    print_productivity_curve()

    # Schedule optimization demo
    events, optimized_events = run_schedule_demo()

    # Gantt planning demo
    tasks, gantt_result = run_gantt_demo()

    print("\n🎉 DEMO SUMMARY")
    print("=" * 50)
    print("✅ Schedule Optimization: Moved flexible tasks to high-energy time slots")
    print("✅ Gantt Planning: Created project schedule with dependency tracking")
    print("✅ Parallel Analysis: Identified tasks that can run simultaneously")
    print("✅ Critical Path: Found the longest sequence of dependent tasks")

    print(f"\n🔧 KEY CAPABILITIES DEMONSTRATED:")
    print(f"  • Energy-aware scheduling (moves important tasks to peak hours)")
    print(f"  • Dependency management (ensures prerequisites are completed first)")
    print(f"  • Resource optimization (identifies parallelization opportunities)")
    print(f"  • Schedule scoring (quantifies schedule quality)")
    print(f"  • Smart suggestions (recommends breaks and improvements)")

    print(f"\n💡 NEXT STEPS:")
    print(f"  • Install full dependencies: poetry install")
    print(f"  • Set up Google Calendar integration")
    print(f"  • Generate visual charts and export ICS files")
    print(f"  • Customize productivity curves for your schedule")

    print(f"\n📦 Full feature set available with dependencies installed!")

if __name__ == "__main__":
    main()

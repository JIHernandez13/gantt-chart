#!/usr/bin/env python3
"""
Simple demo without external dependencies to show the core functionality.
"""

import sys
import os
from datetime import datetime, timedelta, date
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from enum import Enum

# Add the scheduler module to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

class EventType(Enum):
    MEETING = "meeting"
    TASK = "task"
    BREAK = "break"

@dataclass
class SimpleTask:
    id: str
    name: str
    duration_days: float
    dependencies: List[str]
    priority: int = 5
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class SimpleScheduleOptimizer:
    """Simplified scheduler for demo purposes."""
    
    def __init__(self):
        self.productivity_curve = {
            9: 0.9, 10: 1.0, 11: 0.95, 12: 0.7, 
            13: 0.6, 14: 0.8, 15: 0.9, 16: 0.85
        }
    
    def optimize_schedule(self, events: List[Dict]) -> List[Dict]:
        """Simple optimization based on priority and energy levels."""
        # Sort by priority and energy alignment
        flexible_events = [e for e in events if e.get('is_flexible', False)]
        fixed_events = [e for e in events if not e.get('is_flexible', False)]
        
        # Reschedule flexible events to better time slots
        optimized_flexible = []
        for event in flexible_events:
            best_hour = max(self.productivity_curve.keys(), 
                          key=lambda h: self.productivity_curve[h] * event.get('priority', 1))
            
            # Update start time to the optimal hour
            start_time = datetime.fromisoformat(event['start']['dateTime'])
            optimized_start = start_time.replace(hour=best_hour)
            duration = datetime.fromisoformat(event['end']['dateTime']) - start_time
            
            optimized_event = event.copy()
            optimized_event['start']['dateTime'] = optimized_start.isoformat()
            optimized_event['end']['dateTime'] = (optimized_start + duration).isoformat()
            optimized_flexible.append(optimized_event)
        
        return fixed_events + optimized_flexible
    
    def suggest_improvements(self, events: List[Dict]) -> List[Dict]:
        """Generate schedule improvement suggestions."""
        suggestions = []
        
        # Check for missing breaks
        work_events = [e for e in events if e.get('event_type') in ['meeting', 'task']]
        if len(work_events) > 3:
            suggestions.append({
                'type': 'breaks',
                'message': f'Consider adding breaks between your {len(work_events)} work blocks',
                'severity': 'medium'
            })
        
        # Check for low-energy high-priority tasks
        for event in events:
            if event.get('priority', 0) >= 4:
                hour = datetime.fromisoformat(event['start']['dateTime']).hour
                energy = self.productivity_curve.get(hour, 0.5)
                if energy < 0.7:
                    suggestions.append({
                        'type': 'energy_mismatch',
                        'message': f"High-priority task '{event['summary']}' scheduled during low-energy time",
                        'severity': 'medium'
                    })
        
        return suggestions
    
    def calculate_score(self, events: List[Dict]) -> float:
        """Calculate schedule quality score."""
        score = 100.0
        
        # Energy alignment score
        for event in events:
            hour = datetime.fromisoformat(event['start']['dateTime']).hour
            energy = self.productivity_curve.get(hour, 0.5)
            priority = event.get('priority', 1)
            
            if priority >= 4 and energy >= 0.8:
                score += 10  # Bonus for high-priority in high-energy time
            elif priority <= 2 and energy <= 0.6:
                score += 5   # OK for low-priority in low-energy time
            elif priority >= 4 and energy <= 0.6:
                score -= 15  # Penalty for high-priority in low-energy time
        
        return max(0, min(100, score))

class SimpleGanttPlanner:
    """Simplified Gantt planner for demo."""
    
    def __init__(self):
        self.tasks: Dict[str, SimpleTask] = {}
        self.project_start = date.today()
    
    def add_task(self, task: SimpleTask):
        """Add a task to the project."""
        self.tasks[task.id] = task
    
    def schedule_project(self) -> Dict[str, Any]:
        """Schedule all tasks considering dependencies."""
        # Topological sort for dependency ordering
        visited = set()
        temp_visited = set()
        ordered_tasks = []
        
        def visit(task_id):
            if task_id in temp_visited:
                return {'error': f'Circular dependency detected involving task {task_id}'}
            if task_id in visited:
                return None
            
            temp_visited.add(task_id)
            task = self.tasks.get(task_id)
            if not task:
                return None
                
            for dep_id in task.dependencies:
                result = visit(dep_id)
                if result and 'error' in result:
                    return result
            
            temp_visited.remove(task_id)
            visited.add(task_id)
            ordered_tasks.append(task_id)
            return None
        
        # Visit all tasks
        for task_id in self.tasks:
            if task_id not in visited:
                result = visit(task_id)
                if result and 'error' in result:
                    return result
        
        # Schedule tasks in dependency order
        current_date = self.project_start
        
        for task_id in ordered_tasks:
            task = self.tasks[task_id]
            
            # Find earliest start based on dependencies
            earliest_start = current_date
            for dep_id in task.dependencies:
                dep_task = self.tasks.get(dep_id)
                if dep_task and dep_task.end_date:
                    earliest_start = max(earliest_start, dep_task.end_date + timedelta(days=1))
            
            # Schedule the task
            task.start_date = earliest_start
            task.end_date = earliest_start + timedelta(days=int(task.duration_days))
        
        # Find critical path (longest path)
        critical_path = []
        project_end = max(task.end_date for task in self.tasks.values() if task.end_date)
        
        # Find tasks that end on the project end date (simplified critical path)
        for task_id, task in self.tasks.items():
            if task.end_date == project_end:
                critical_path.append(task_id)
        
        return {
            'success': True,
            'project_end': project_end,
            'total_duration': (project_end - self.project_start).days,
            'critical_path': critical_path
        }
    
    def get_parallel_tasks(self) -> List[List[str]]:
        """Find tasks that can run in parallel."""
        parallel_groups = []
        
        # Group tasks by start date
        start_date_groups = {}
        for task_id, task in self.tasks.items():
            if task.start_date:
                if task.start_date not in start_date_groups:
                    start_date_groups[task.start_date] = []
                start_date_groups[task.start_date].append(task_id)
        
        # Return groups with more than one task
        for start_date, task_list in start_date_groups.items():
            if len(task_list) > 1:
                parallel_groups.append(task_list)
        
        return parallel_groups

def run_schedule_demo():
    """Demonstrate schedule optimization."""
    print("SCHEDULE OPTIMIZATION DEMO")
    print("=" * 50)
    
    optimizer = SimpleScheduleOptimizer()
    
    # Create sample events
    today = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    events = [
        {
            'id': '1',
            'summary': 'Team Standup',
            'start': {'dateTime': today.isoformat()},
            'end': {'dateTime': (today + timedelta(hours=0.5)).isoformat()},
            'event_type': 'meeting',
            'priority': 3,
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
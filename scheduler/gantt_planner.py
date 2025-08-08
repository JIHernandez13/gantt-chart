"""Gantt chart planner with dependency tracking and resource management."""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import networkx as nx
from collections import defaultdict, deque
import warnings


class TaskStatus(Enum):
    """Task status options."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class DependencyType(Enum):
    """Types of task dependencies."""
    FINISH_TO_START = "fs"  # Task B starts after Task A finishes
    START_TO_START = "ss"   # Task B starts when Task A starts
    FINISH_TO_FINISH = "ff" # Task B finishes when Task A finishes
    START_TO_FINISH = "sf"  # Task B finishes when Task A starts


@dataclass
class Resource:
    """Represents a resource (person, equipment, etc.)."""
    name: str
    capacity: float = 1.0  # How much work they can do (1.0 = full-time)
    cost_per_hour: float = 0.0
    availability: Dict[date, float] = field(default_factory=dict)
    skills: Set[str] = field(default_factory=set)
    
    def is_available(self, target_date: date, required_capacity: float = 1.0) -> bool:
        """Check if resource is available on a given date."""
        available_capacity = self.availability.get(target_date, self.capacity)
        return available_capacity >= required_capacity


@dataclass
class Task:
    """Represents a task in the Gantt chart."""
    id: str
    name: str
    duration_days: float
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: TaskStatus = TaskStatus.NOT_STARTED
    priority: int = 5  # 1-10, higher is more important
    progress: float = 0.0  # 0.0 to 1.0
    
    # Dependencies
    dependencies: List[str] = field(default_factory=list)
    dependency_types: Dict[str, DependencyType] = field(default_factory=dict)
    
    # Resource requirements
    required_resources: Dict[str, float] = field(default_factory=dict)
    required_skills: Set[str] = field(default_factory=set)
    
    # Constraints
    earliest_start: Optional[date] = None
    latest_finish: Optional[date] = None
    is_milestone: bool = False
    is_critical: bool = False
    
    # Work patterns
    can_work_weekends: bool = False
    can_work_holidays: bool = False
    buffer_time_days: float = 0.0
    
    @property
    def is_completed(self) -> bool:
        """Check if task is completed."""
        return self.status == TaskStatus.COMPLETED
    
    @property
    def actual_duration(self) -> float:
        """Get actual duration including buffer time."""
        return self.duration_days + self.buffer_time_days


class GanttPlanner:
    """Advanced Gantt chart planner with dependency tracking and optimization."""
    
    def __init__(self, project_start: date = None):
        """Initialize the Gantt planner.
        
        Args:
            project_start: Project start date (defaults to today)
        """
        self.project_start = project_start or date.today()
        self.tasks: Dict[str, Task] = {}
        self.resources: Dict[str, Resource] = {}
        self.dependency_graph = nx.DiGraph()
        self.holidays: Set[date] = set()
        
        # Project constraints
        self.project_deadline: Optional[date] = None
        self.work_days = [0, 1, 2, 3, 4]  # Monday to Friday (0=Monday)
        
    def add_task(self, task: Task) -> None:
        """Add a task to the project."""
        self.tasks[task.id] = task
        self.dependency_graph.add_node(task.id)
        
        # Add dependency edges
        for dep_id in task.dependencies:
            if dep_id in self.tasks:
                self.dependency_graph.add_edge(dep_id, task.id)
    
    def add_resource(self, resource: Resource) -> None:
        """Add a resource to the project."""
        self.resources[resource.name] = resource
    
    def add_dependency(self, predecessor_id: str, successor_id: str, 
                      dependency_type: DependencyType = DependencyType.FINISH_TO_START) -> None:
        """Add a dependency between two tasks."""
        if predecessor_id in self.tasks and successor_id in self.tasks:
            self.tasks[successor_id].dependencies.append(predecessor_id)
            self.tasks[successor_id].dependency_types[predecessor_id] = dependency_type
            self.dependency_graph.add_edge(predecessor_id, successor_id)
        else:
            raise ValueError(f"One or both tasks not found: {predecessor_id}, {successor_id}")
    
    def remove_dependency(self, predecessor_id: str, successor_id: str) -> None:
        """Remove a dependency between two tasks."""
        if predecessor_id in self.tasks[successor_id].dependencies:
            self.tasks[successor_id].dependencies.remove(predecessor_id)
            self.tasks[successor_id].dependency_types.pop(predecessor_id, None)
            self.dependency_graph.remove_edge(predecessor_id, successor_id)
    
    def schedule_project(self, method: str = 'cpm') -> Dict[str, Any]:
        """Schedule the entire project using specified method.
        
        Args:
            method: Scheduling method ('cpm', 'resource_leveling', 'priority_based')
            
        Returns:
            Scheduling results with critical path and resource allocation
        """
        if not self.tasks:
            return {'error': 'No tasks to schedule'}
        
        # Check for circular dependencies
        if not nx.is_directed_acyclic_graph(self.dependency_graph):
            cycles = list(nx.simple_cycles(self.dependency_graph))
            return {'error': f'Circular dependencies detected: {cycles}'}
        
        if method == 'cpm':
            return self._schedule_cpm()
        elif method == 'resource_leveling':
            return self._schedule_resource_leveling()
        elif method == 'priority_based':
            return self._schedule_priority_based()
        else:
            raise ValueError(f"Unknown scheduling method: {method}")
    
    def _schedule_cpm(self) -> Dict[str, Any]:
        """Schedule using Critical Path Method."""
        # Forward pass - calculate earliest start/finish times
        topological_order = list(nx.topological_sort(self.dependency_graph))
        earliest_times = {}
        
        for task_id in topological_order:
            task = self.tasks[task_id]
            
            # Find earliest start time based on dependencies
            earliest_start = self.project_start
            
            for dep_id in task.dependencies:
                dep_task = self.tasks[dep_id]
                dep_type = task.dependency_types.get(dep_id, DependencyType.FINISH_TO_START)
                
                if dep_type == DependencyType.FINISH_TO_START:
                    earliest_start = max(earliest_start, earliest_times[dep_id]['finish'])
                elif dep_type == DependencyType.START_TO_START:
                    earliest_start = max(earliest_start, earliest_times[dep_id]['start'])
                # Add more dependency types as needed
            
            # Apply earliest start constraint
            if task.earliest_start:
                earliest_start = max(earliest_start, task.earliest_start)
            
            # Calculate working days
            earliest_finish = self._add_working_days(earliest_start, task.actual_duration, task.can_work_weekends)
            
            earliest_times[task_id] = {
                'start': earliest_start,
                'finish': earliest_finish
            }
            
            # Update task dates
            task.start_date = earliest_start
            task.end_date = earliest_finish
        
        # Backward pass - calculate latest start/finish times and slack
        latest_times = {}
        project_end = max(earliest_times[task_id]['finish'] for task_id in earliest_times)
        
        if self.project_deadline:
            project_end = min(project_end, self.project_deadline)
        
        for task_id in reversed(topological_order):
            task = self.tasks[task_id]
            
            # Find latest finish time
            latest_finish = project_end
            
            # Check successors
            successors = list(self.dependency_graph.successors(task_id))
            if successors:
                latest_finish = min(latest_times[succ_id]['start'] for succ_id in successors)
            
            # Apply latest finish constraint
            if task.latest_finish:
                latest_finish = min(latest_finish, task.latest_finish)
            
            # Calculate latest start
            latest_start = self._subtract_working_days(latest_finish, task.actual_duration, task.can_work_weekends)
            
            latest_times[task_id] = {
                'start': latest_start,
                'finish': latest_finish
            }
        
        # Calculate critical path and slack
        critical_path = []
        for task_id in topological_order:
            slack = (latest_times[task_id]['start'] - earliest_times[task_id]['start']).days
            if slack == 0:
                critical_path.append(task_id)
                self.tasks[task_id].is_critical = True
        
        return {
            'method': 'cpm',
            'project_start': self.project_start,
            'project_end': project_end,
            'critical_path': critical_path,
            'total_duration': (project_end - self.project_start).days,
            'earliest_times': earliest_times,
            'latest_times': latest_times
        }
    
    def _schedule_resource_leveling(self) -> Dict[str, Any]:
        """Schedule with resource leveling to avoid over-allocation."""
        # Start with CPM schedule
        cpm_result = self._schedule_cpm()
        
        if 'error' in cmp_result:
            return cmp_result
        
        # Resource allocation tracking
        resource_allocation = defaultdict(lambda: defaultdict(float))  # resource -> date -> allocation
        
        # Sort tasks by priority and early start date
        tasks_by_priority = sorted(
            self.tasks.values(),
            key=lambda t: (t.priority, t.start_date),
            reverse=True
        )
        
        # Reschedule tasks to level resources
        for task in tasks_by_priority:
            # Find earliest feasible start date considering resource constraints
            feasible_start = self._find_resource_feasible_start(task, resource_allocation)
            
            if feasible_start > task.start_date:
                # Update task dates
                task.start_date = feasible_start
                task.end_date = self._add_working_days(feasible_start, task.actual_duration, task.can_work_weekends)
            
            # Allocate resources for the task duration
            self._allocate_task_resources(task, resource_allocation)
        
        # Recalculate project end date
        project_end = max(task.end_date for task in self.tasks.values())
        
        return {
            'method': 'resource_leveling',
            'project_start': self.project_start,
            'project_end': project_end,
            'total_duration': (project_end - self.project_start).days,
            'resource_allocation': dict(resource_allocation)
        }
    
    def _schedule_priority_based(self) -> Dict[str, Any]:
        """Schedule based on task priorities while respecting dependencies."""
        # Topological sort to respect dependencies
        try:
            dependency_order = list(nx.topological_sort(self.dependency_graph))
        except nx.NetworkXError:
            return {'error': 'Circular dependencies detected'}
        
        # Group tasks by their dependency level
        levels = {}
        for task_id in dependency_order:
            level = 0
            for dep_id in self.tasks[task_id].dependencies:
                level = max(level, levels[dep_id] + 1)
            levels[task_id] = level
        
        # Schedule level by level, prioritizing high-priority tasks within each level
        current_date = self.project_start
        
        max_level = max(levels.values()) if levels else 0
        
        for level in range(max_level + 1):
            level_tasks = [task_id for task_id, task_level in levels.items() if task_level == level]
            level_tasks.sort(key=lambda tid: self.tasks[tid].priority, reverse=True)
            
            # Schedule tasks in this level
            for task_id in level_tasks:
                task = self.tasks[task_id]
                
                # Find earliest start based on dependencies
                earliest_start = current_date
                for dep_id in task.dependencies:
                    dep_task = self.tasks[dep_id]
                    if dep_task.end_date:
                        earliest_start = max(earliest_start, dep_task.end_date)
                
                # Apply constraints
                if task.earliest_start:
                    earliest_start = max(earliest_start, task.earliest_start)
                
                # Schedule the task
                task.start_date = earliest_start
                task.end_date = self._add_working_days(earliest_start, task.actual_duration, task.can_work_weekends)
        
        # Calculate project end
        project_end = max(task.end_date for task in self.tasks.values())
        
        return {
            'method': 'priority_based',
            'project_start': self.project_start,
            'project_end': project_end,
            'total_duration': (project_end - self.project_start).days,
            'task_levels': levels
        }
    
    def get_critical_path(self) -> List[str]:
        """Get the critical path of the project."""
        if not any(task.is_critical for task in self.tasks.values()):
            # Run CPM if not already done
            self._schedule_cmp()
        
        return [task_id for task_id, task in self.tasks.items() if task.is_critical]
    
    def calculate_project_metrics(self) -> Dict[str, Any]:
        """Calculate various project metrics."""
        if not self.tasks:
            return {}
        
        scheduled_tasks = [task for task in self.tasks.values() if task.start_date and task.end_date]
        
        if not scheduled_tasks:
            return {'error': 'No tasks have been scheduled yet'}
        
        total_duration = max(task.end_date for task in scheduled_tasks) - self.project_start
        total_work_days = sum(task.duration_days for task in scheduled_tasks)
        
        completed_tasks = [task for task in scheduled_tasks if task.is_completed]
        in_progress_tasks = [task for task in scheduled_tasks if task.status == TaskStatus.IN_PROGRESS]
        
        completion_percentage = len(completed_tasks) / len(scheduled_tasks) * 100
        
        # Resource utilization
        resource_utilization = {}
        for resource_name, resource in self.resources.items():
            allocated_days = sum(
                task.required_resources.get(resource_name, 0) * task.duration_days
                for task in scheduled_tasks
            )
            total_available_days = resource.capacity * total_duration.days
            utilization = allocated_days / total_available_days * 100 if total_available_days > 0 else 0
            resource_utilization[resource_name] = utilization
        
        return {
            'total_duration_days': total_duration.days,
            'total_work_days': total_work_days,
            'total_tasks': len(scheduled_tasks),
            'completed_tasks': len(completed_tasks),
            'in_progress_tasks': len(in_progress_tasks),
            'completion_percentage': completion_percentage,
            'resource_utilization': resource_utilization,
            'critical_path_length': len(self.get_critical_path())
        }
    
    def identify_parallel_tasks(self) -> List[List[str]]:
        """Identify tasks that can be executed in parallel."""
        parallel_groups = []
        
        # Get tasks sorted by their earliest start time
        sorted_tasks = sorted(
            [(task.start_date, task_id) for task_id, task in self.tasks.items() if task.start_date],
            key=lambda x: x[0]
        )
        
        current_group = []
        current_start_date = None
        
        for start_date, task_id in sorted_tasks:
            if current_start_date is None or start_date == current_start_date:
                current_group.append(task_id)
                current_start_date = start_date
            else:
                if len(current_group) > 1:
                    parallel_groups.append(current_group)
                current_group = [task_id]
                current_start_date = start_date
        
        # Add the last group if it has multiple tasks
        if len(current_group) > 1:
            parallel_groups.append(current_group)
        
        return parallel_groups
    
    def suggest_optimizations(self) -> List[Dict[str, str]]:
        """Suggest project optimizations."""
        suggestions = []
        
        # Check for resource over-allocation
        resource_allocation = defaultdict(lambda: defaultdict(float))
        for task in self.tasks.values():
            if task.start_date and task.end_date:
                self._allocate_task_resources(task, resource_allocation)
        
        for resource_name, daily_allocation in resource_allocation.items():
            resource = self.resources.get(resource_name)
            if resource:
                overallocated_days = [
                    day for day, allocation in daily_allocation.items()
                    if allocation > resource.capacity
                ]
                
                if overallocated_days:
                    suggestions.append({
                        'type': 'resource_overallocation',
                        'message': f'Resource {resource_name} is over-allocated on {len(overallocated_days)} days',
                        'severity': 'high'
                    })
        
        # Check for tasks without resource assignment
        unassigned_tasks = [
            task.name for task in self.tasks.values()
            if not task.required_resources and not task.is_milestone
        ]
        
        if unassigned_tasks:
            suggestions.append({
                'type': 'unassigned_resources',
                'message': f'{len(unassigned_tasks)} tasks have no resource assignments',
                'severity': 'medium'
            })
        
        # Check for long critical path
        critical_path = self.get_critical_path()
        if len(critical_path) > len(self.tasks) * 0.7:
            suggestions.append({
                'type': 'long_critical_path',
                'message': 'Critical path is very long - consider parallelizing tasks',
                'severity': 'medium'
            })
        
        # Check for tasks with excessive buffer time
        buffered_tasks = [
            task.name for task in self.tasks.values()
            if task.buffer_time_days > task.duration_days * 0.5
        ]
        
        if buffered_tasks:
            suggestions.append({
                'type': 'excessive_buffer',
                'message': f'{len(buffered_tasks)} tasks have excessive buffer time',
                'severity': 'low'
            })
        
        return suggestions
    
    def export_to_dict(self) -> Dict[str, Any]:
        """Export the project plan to a dictionary format."""
        return {
            'project_start': self.project_start.isoformat(),
            'project_deadline': self.project_deadline.isoformat() if self.project_deadline else None,
            'tasks': {
                task_id: {
                    'name': task.name,
                    'duration_days': task.duration_days,
                    'start_date': task.start_date.isoformat() if task.start_date else None,
                    'end_date': task.end_date.isoformat() if task.end_date else None,
                    'status': task.status.value,
                    'priority': task.priority,
                    'progress': task.progress,
                    'dependencies': task.dependencies,
                    'required_resources': task.required_resources,
                    'is_critical': task.is_critical,
                    'is_milestone': task.is_milestone
                }
                for task_id, task in self.tasks.items()
            },
            'resources': {
                name: {
                    'capacity': resource.capacity,
                    'cost_per_hour': resource.cost_per_hour,
                    'skills': list(resource.skills)
                }
                for name, resource in self.resources.items()
            }
        }
    
    def _add_working_days(self, start_date: date, duration: float, include_weekends: bool = False) -> date:
        """Add working days to a start date."""
        current_date = start_date
        days_added = 0
        
        while days_added < duration:
            if include_weekends or current_date.weekday() in self.work_days:
                if current_date not in self.holidays:
                    days_added += 1
            current_date += timedelta(days=1)
        
        return current_date - timedelta(days=1)
    
    def _subtract_working_days(self, end_date: date, duration: float, include_weekends: bool = False) -> date:
        """Subtract working days from an end date."""
        current_date = end_date
        days_subtracted = 0
        
        while days_subtracted < duration:
            if include_weekends or current_date.weekday() in self.work_days:
                if current_date not in self.holidays:
                    days_subtracted += 1
            current_date -= timedelta(days=1)
        
        return current_date + timedelta(days=1)
    
    def _find_resource_feasible_start(self, task: Task, resource_allocation: Dict) -> date:
        """Find earliest start date when required resources are available."""
        if not task.required_resources or not task.start_date:
            return task.start_date or self.project_start
        
        current_date = task.start_date
        duration = int(task.actual_duration)
        
        while True:
            # Check if resources are available for the entire task duration
            can_schedule = True
            
            for resource_name, required_amount in task.required_resources.items():
                resource = self.resources.get(resource_name)
                if not resource:
                    continue
                
                # Check each day in the task duration
                for day_offset in range(duration):
                    check_date = current_date + timedelta(days=day_offset)
                    
                    # Skip weekends if task doesn't allow weekend work
                    if not task.can_work_weekends and check_date.weekday() not in self.work_days:
                        continue
                    
                    current_allocation = resource_allocation[resource_name][check_date]
                    available_capacity = resource.availability.get(check_date, resource.capacity)
                    
                    if current_allocation + required_amount > available_capacity:
                        can_schedule = False
                        break
                
                if not can_schedule:
                    break
            
            if can_schedule:
                return current_date
            
            current_date += timedelta(days=1)
    
    def _allocate_task_resources(self, task: Task, resource_allocation: Dict) -> None:
        """Allocate resources for a task across its duration."""
        if not task.required_resources or not task.start_date or not task.end_date:
            return
        
        current_date = task.start_date
        
        while current_date <= task.end_date:
            # Skip weekends if task doesn't allow weekend work
            if not task.can_work_weekends and current_date.weekday() not in self.work_days:
                current_date += timedelta(days=1)
                continue
            
            # Skip holidays if task doesn't allow holiday work
            if current_date in self.holidays and not task.can_work_holidays:
                current_date += timedelta(days=1)
                continue
            
            # Allocate each required resource
            for resource_name, required_amount in task.required_resources.items():
                resource_allocation[resource_name][current_date] += required_amount
            
            current_date += timedelta(days=1)
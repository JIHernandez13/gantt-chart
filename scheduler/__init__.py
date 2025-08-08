"""
Gantt Chart Scheduler - A Python module for schedule visualization and optimization.

This module provides functionality for:
- Google Calendar integration
- Schedule visualization and optimization
- Gantt chart planning with dependency tracking
- ICS file export
"""

__version__ = "0.1.0"

from .calendar_integration import GoogleCalendarManager
from .schedule_optimizer import ScheduleOptimizer
from .gantt_planner import GanttPlanner
from .visualization import ScheduleVisualizer
from .ics_exporter import ICSExporter

__all__ = ["GoogleCalendarManager", "ScheduleOptimizer", "GanttPlanner", "ScheduleVisualizer", "ICSExporter"]
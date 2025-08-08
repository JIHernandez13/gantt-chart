"""Schedule visualization module using matplotlib, seaborn, and plotly."""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
import seaborn as sns
import plotly.figure_factory as ff
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import colorsys


class ScheduleVisualizer:
    """Visualizes schedules and Gantt charts with various styling options."""
    
    def __init__(self, style: str = 'seaborn-v0_8'):
        """Initialize the visualizer.
        
        Args:
            style: Matplotlib style to use
        """
        plt.style.use(style)
        self.colors = self._generate_colors()
    
    def _generate_colors(self, n_colors: int = 20) -> List[str]:
        """Generate visually distinct colors for events/tasks.
        
        Args:
            n_colors: Number of colors to generate
            
        Returns:
            List of hex color codes
        """
        colors = []
        for i in range(n_colors):
            hue = i / n_colors
            saturation = 0.7 + (i % 3) * 0.1
            lightness = 0.5 + (i % 2) * 0.2
            rgb = colorsys.hls_to_rgb(hue, lightness, saturation)
            hex_color = '#{:02x}{:02x}{:02x}'.format(
                int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255)
            )
            colors.append(hex_color)
        return colors
    
    def plot_daily_schedule(self, events: List[Dict[str, Any]], 
                           date: datetime, 
                           figsize: Tuple[int, int] = (12, 8),
                           title: Optional[str] = None) -> plt.Figure:
        """Create a timeline visualization of daily schedule.
        
        Args:
            events: List of event dictionaries with start/end times
            date: Date to visualize
            figsize: Figure size tuple
            title: Custom title for the plot
            
        Returns:
            matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=figsize)
        
        day_events = self._filter_events_by_date(events, date)
        
        if not day_events:
            ax.text(0.5, 0.5, 'No events scheduled', 
                   ha='center', va='center', transform=ax.transAxes, 
                   fontsize=16, alpha=0.5)
            ax.set_xlim(0, 24)
            ax.set_ylim(-1, 1)
        else:
            for i, event in enumerate(day_events):
                start_time, end_time = self._parse_event_times(event)
                duration = (end_time - start_time).total_seconds() / 3600
                
                y_pos = i * 0.8
                color = self.colors[i % len(self.colors)]
                
                rect = Rectangle((start_time.hour + start_time.minute/60, y_pos), 
                               duration, 0.6, 
                               facecolor=color, alpha=0.7, edgecolor='black')
                ax.add_patch(rect)
                
                ax.text(start_time.hour + start_time.minute/60 + duration/2, 
                       y_pos + 0.3,
                       event.get('summary', 'Untitled'), 
                       ha='center', va='center', fontsize=10, weight='bold')
        
        ax.set_xlim(0, 24)
        ax.set_ylim(-0.5, len(day_events) * 0.8)
        ax.set_xlabel('Hour of Day', fontsize=12)
        ax.set_ylabel('Events', fontsize=12)
        ax.set_xticks(range(0, 25, 2))
        ax.set_xticklabels([f'{h:02d}:00' for h in range(0, 25, 2)])
        ax.grid(True, alpha=0.3)
        
        if title:
            ax.set_title(title, fontsize=14, weight='bold')
        else:
            ax.set_title(f'Daily Schedule - {date.strftime("%Y-%m-%d")}', 
                        fontsize=14, weight='bold')
        
        plt.tight_layout()
        return fig
    
    def plot_weekly_heatmap(self, events: List[Dict[str, Any]], 
                           start_date: datetime,
                           figsize: Tuple[int, int] = (14, 8)) -> plt.Figure:
        """Create a heatmap showing schedule intensity across the week.
        
        Args:
            events: List of event dictionaries
            start_date: Start of the week to visualize
            figsize: Figure size tuple
            
        Returns:
            matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=figsize)
        
        # Create 7-day x 24-hour matrix
        schedule_matrix = np.zeros((7, 24))
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        for event in events:
            start_time, end_time = self._parse_event_times(event)
            
            if start_date <= start_time.date() < (start_date + timedelta(days=7)).date():
                day_idx = (start_time.date() - start_date.date()).days
                
                for hour in range(start_time.hour, min(end_time.hour + 1, 24)):
                    if day_idx < 7:
                        schedule_matrix[day_idx, hour] += 1
        
        sns.heatmap(schedule_matrix, 
                   xticklabels=[f'{h:02d}:00' for h in range(24)],
                   yticklabels=days,
                   annot=True, fmt='.0f', cmap='YlOrRd', 
                   cbar_kws={'label': 'Number of Events'},
                   ax=ax)
        
        ax.set_title(f'Weekly Schedule Heatmap - {start_date.strftime("%Y-%m-%d")} to {(start_date + timedelta(days=6)).strftime("%Y-%m-%d")}',
                    fontsize=14, weight='bold')
        ax.set_xlabel('Hour of Day', fontsize=12)
        ax.set_ylabel('Day of Week', fontsize=12)
        
        plt.tight_layout()
        return fig
    
    def plot_gantt_chart(self, tasks: List[Dict[str, Any]], 
                        figsize: Tuple[int, int] = (14, 10),
                        interactive: bool = False):
        """Create a Gantt chart visualization of tasks.
        
        Args:
            tasks: List of task dictionaries with start/end times and dependencies
            figsize: Figure size tuple
            interactive: Whether to create interactive plotly chart
            
        Returns:
            matplotlib Figure or plotly Figure object
        """
        if interactive:
            return self._plot_gantt_plotly(tasks)
        else:
            return self._plot_gantt_matplotlib(tasks, figsize)
    
    def _plot_gantt_matplotlib(self, tasks: List[Dict[str, Any]], 
                              figsize: Tuple[int, int]) -> plt.Figure:
        """Create Gantt chart using matplotlib."""
        fig, ax = plt.subplots(figsize=figsize)
        
        task_names = []
        y_positions = []
        
        for i, task in enumerate(tasks):
            task_name = task.get('name', f'Task {i+1}')
            start_time = datetime.fromisoformat(task['start']) if isinstance(task['start'], str) else task['start']
            end_time = datetime.fromisoformat(task['end']) if isinstance(task['end'], str) else task['end']
            
            task_names.append(task_name)
            y_positions.append(i)
            
            duration = (end_time - start_time).days
            color = self.colors[i % len(self.colors)]
            
            ax.barh(i, duration, left=start_time, height=0.6, 
                   color=color, alpha=0.7, edgecolor='black')
            
            # Add task name on the bar
            ax.text(start_time + timedelta(days=duration/2), i, 
                   task_name, ha='center', va='center', fontsize=9, weight='bold')
            
            # Draw dependencies
            dependencies = task.get('dependencies', [])
            for dep_idx in dependencies:
                if dep_idx < len(tasks):
                    dep_end = datetime.fromisoformat(tasks[dep_idx]['end']) if isinstance(tasks[dep_idx]['end'], str) else tasks[dep_idx]['end']
                    ax.annotate('', xy=(start_time, i), xytext=(dep_end, dep_idx),
                               arrowprops=dict(arrowstyle='->', color='red', lw=2))
        
        ax.set_yticks(y_positions)
        ax.set_yticklabels(task_names)
        ax.set_xlabel('Timeline', fontsize=12)
        ax.set_ylabel('Tasks', fontsize=12)
        ax.set_title('Gantt Chart', fontsize=14, weight='bold')
        ax.grid(True, alpha=0.3)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        return fig
    
    def _plot_gantt_plotly(self, tasks: List[Dict[str, Any]]):
        """Create interactive Gantt chart using plotly."""
        gantt_data = []
        
        for task in tasks:
            gantt_data.append(dict(
                Task=task.get('name', 'Unnamed Task'),
                Start=task['start'] if isinstance(task['start'], str) else task['start'].isoformat(),
                Finish=task['end'] if isinstance(task['end'], str) else task['end'].isoformat(),
                Resource=task.get('resource', 'Default')
            ))
        
        fig = ff.create_gantt(gantt_data, 
                             colors=self.colors[:len(tasks)],
                             index_col='Resource',
                             show_colorbar=True,
                             group_tasks=True)
        
        fig.update_layout(
            title='Interactive Gantt Chart',
            xaxis_title='Timeline',
            yaxis_title='Tasks',
            font=dict(size=12)
        )
        
        return fig
    
    def plot_schedule_optimization(self, original_events: List[Dict[str, Any]], 
                                 optimized_events: List[Dict[str, Any]],
                                 date: datetime,
                                 figsize: Tuple[int, int] = (15, 10)) -> plt.Figure:
        """Compare original and optimized schedules side by side.
        
        Args:
            original_events: Original schedule events
            optimized_events: Optimized schedule events
            date: Date to compare
            figsize: Figure size tuple
            
        Returns:
            matplotlib Figure object
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
        
        # Plot original schedule
        self._plot_schedule_on_axis(ax1, original_events, date, 'Original Schedule')
        
        # Plot optimized schedule  
        self._plot_schedule_on_axis(ax2, optimized_events, date, 'Optimized Schedule')
        
        plt.tight_layout()
        return fig
    
    def _plot_schedule_on_axis(self, ax, events: List[Dict[str, Any]], 
                              date: datetime, title: str):
        """Helper method to plot schedule on a specific axis."""
        day_events = self._filter_events_by_date(events, date)
        
        if not day_events:
            ax.text(0.5, 0.5, 'No events scheduled', 
                   ha='center', va='center', transform=ax.transAxes, 
                   fontsize=12, alpha=0.5)
        else:
            for i, event in enumerate(day_events):
                start_time, end_time = self._parse_event_times(event)
                duration = (end_time - start_time).total_seconds() / 3600
                
                y_pos = i * 0.8
                color = self.colors[i % len(self.colors)]
                
                rect = Rectangle((start_time.hour + start_time.minute/60, y_pos), 
                               duration, 0.6, 
                               facecolor=color, alpha=0.7, edgecolor='black')
                ax.add_patch(rect)
                
                ax.text(start_time.hour + start_time.minute/60 + duration/2, 
                       y_pos + 0.3,
                       event.get('summary', 'Untitled'), 
                       ha='center', va='center', fontsize=9, weight='bold')
        
        ax.set_xlim(0, 24)
        ax.set_ylim(-0.5, max(len(day_events) * 0.8, 1))
        ax.set_xlabel('Hour of Day', fontsize=10)
        ax.set_ylabel('Events', fontsize=10)
        ax.set_xticks(range(0, 25, 4))
        ax.set_xticklabels([f'{h:02d}:00' for h in range(0, 25, 4)])
        ax.grid(True, alpha=0.3)
        ax.set_title(title, fontsize=12, weight='bold')
    
    def _filter_events_by_date(self, events: List[Dict[str, Any]], 
                              target_date: datetime) -> List[Dict[str, Any]]:
        """Filter events by specific date."""
        filtered_events = []
        for event in events:
            start_time, _ = self._parse_event_times(event)
            if start_time.date() == target_date.date():
                filtered_events.append(event)
        return filtered_events
    
    def _parse_event_times(self, event: Dict[str, Any]) -> Tuple[datetime, datetime]:
        """Parse event start and end times from various formats."""
        start = event.get('start', {})
        end = event.get('end', {})
        
        if isinstance(start, dict):
            if 'dateTime' in start:
                start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
            else:
                start_time = datetime.fromisoformat(start.get('date', ''))
        else:
            start_time = start if isinstance(start, datetime) else datetime.fromisoformat(str(start))
        
        if isinstance(end, dict):
            if 'dateTime' in end:
                end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
            else:
                end_time = datetime.fromisoformat(end.get('date', ''))
        else:
            end_time = end if isinstance(end, datetime) else datetime.fromisoformat(str(end))
        
        return start_time, end_time
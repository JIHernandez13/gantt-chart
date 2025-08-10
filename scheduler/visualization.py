"""Schedule visualization module using matplotlib, seaborn, and plotly."""

import colorsys
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import plotly.figure_factory as ff
import seaborn as sns
from matplotlib.patches import Rectangle


class ScheduleVisualizer:
    """Visualizes schedules and Gantt charts with various styling options."""

    def __init__(self, style: str = "seaborn-v0_8") -> None:
        """Initialize the visualizer.
        Args:
            style: Matplotlib style to use
        """
        plt.style.use(style)
        self.colors: List[str] = self._generate_colors()

    def _generate_colors(self, n_colors: int = 20) -> List[str]:
        """Generate visually distinct colors for events/tasks.
        Args:
            n_colors: Number of colors to generate
        Returns:
            List of hex color codes
        """
        colors: List[str] = []
        for i in range(n_colors):
            hue: float = i / n_colors
            saturation: float = 0.7 + (i % 3) * 0.1
            lightness: float = 0.5 + (i % 2) * 0.2
            rgb = colorsys.hls_to_rgb(hue, lightness, saturation)
            hex_color: str = "#{:02x}{:02x}{:02x}".format(
                int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255)
            )
            colors.append(hex_color)
        return colors

    def plot_daily_schedule(
        self,
        events: List[Dict[str, Any]],
        date: datetime,
        figsize: Tuple[int, int] = (12, 8),
        title: Optional[str] = None,
    ) -> plt.Figure:
        """
        Create a timeline visualization of daily schedule.

        Returns:
            matplotlib Figure object. The caller should display it with plt.show() or save it with fig.savefig().
        """
        fig, ax = plt.subplots(figsize=figsize)
        fig, ax = plt.subplots(figsize=figsize)
        fig, ax = plt.subplots(figsize=figsize)
        day_events: List[Dict[str, Any]] = self._filter_events_by_date(events, date)
        tick_interval = 2  # Set default tick interval (in hours)
        if not day_events:
            ax.text(
                0.5,
                0.5,
                "No events scheduled",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=16,
                alpha=0.5,
            )
            ax.set_xlim(0, 24)
            ax.set_ylim(-1, 1)
        else:
            min_hour = 24
            max_hour = 0
            for i, event in enumerate(day_events):
                start_time, end_time = self._parse_event_times(event)
                duration: float = (end_time - start_time).total_seconds() / 3600
                y_pos: float = i * 0.8
                color: str = self.colors[i % len(self.colors)]
                start_hour = (
                    start_time.hour
                    + start_time.minute / 60
                    + start_time.second / 3600
                    + start_time.microsecond / 3_600_000_000
                )
                min_hour = min(min_hour, start_hour)
                max_hour = max(max_hour, start_hour + duration)
                rect = Rectangle(
                    (start_hour, y_pos),
                    duration,
                    0.6,
                    facecolor=color,
                    alpha=0.7,
                    edgecolor="black",
                )
                # Only show label inside the bar if duration is long enough, otherwise place it outside
                label = event.get("summary", "Untitled")
                if duration > 0.5:
                    ax.text(
                        start_hour + duration / 2,
                        y_pos + 0.3,
                        label,
                        ha="center",
                        va="center",
                        fontsize=10,
                        weight="bold",
                    )
                else:
                    # Place label to the right of the bar for short events
                    ax.text(
                        start_hour + duration + 0.1,
                        y_pos + 0.3,
                        label,
                        ha="left",
                        va="center",
                        fontsize=10,
                        weight="bold",
                    )
                ax.add_patch(rect)
            # Add a small margin to the limits
            margin = 0.5
            ax.set_xlim(max(0, min_hour - margin), min(24, max_hour + margin))
        ax.set_ylim(-0.5, len(day_events) * 0.8)
        ax.set_xlabel("Hour of Day", fontsize=12)
        ax.set_ylabel("Events", fontsize=12)
        # Use the tick_interval parameter for x-ticks
        ax.set_xticks(np.arange(0, 24 + tick_interval, tick_interval))
        ax.set_xticklabels(
            [f"{int(h):02d}:00" for h in np.arange(0, 24 + tick_interval, tick_interval)]
        )
        ax.grid(True, alpha=0.3)
        if title:
            ax.set_title(title, fontsize=14, weight="bold")
        else:
            ax.set_title(
                f'Daily Schedule - {date.strftime("%Y-%m-%d")}', fontsize=14, weight="bold"
            )
        plt.tight_layout()
        return fig

    def plot_weekly_heatmap(
        self,
        events: List[Dict[str, Any]],
        week_start: Union[datetime, datetime.date],
        figsize: tuple = (10, 4),
    ) -> plt.Figure:
        """
        Plot a weekly heatmap of events.

        Args:
            events: List of event dicts with at least 'start' and 'end' keys.
            week_start: The start date of the week (datetime or date).
            figsize: Size of the matplotlib figure.

        Returns:
            Matplotlib Figure object.
        """
        fig, ax = plt.subplots(figsize=figsize)
        # Example: 7 days, 24 hours
        heatmap = [[0 for _ in range(24)] for _ in range(7)]

        for event in events:
            start_time = event["start"]
            end_time = event["end"]

            # Convert to date/datetime as needed
            if hasattr(start_time, "date"):
                event_date = start_time.date()
            else:
                event_date = datetime.strptime(start_time["dateTime"], "%Y-%m-%dT%H:%M:%S").date()
            if hasattr(week_start, "date"):
                start_date = week_start.date()
            else:
                start_date = week_start

            # breakpoint()
            day_idx = (event_date - start_date).days
            if 0 <= day_idx < 7:
                # Mark hours as busy
                start_hour = start_time.hour if hasattr(start_time, "hour") else 0
                end_hour = end_time.hour if hasattr(end_time, "hour") else 0
                for hour in range(start_hour, min(end_hour + 1, 24)):
                    heatmap[day_idx][hour] += 1

        cax = ax.imshow(heatmap, aspect="auto", cmap="YlOrRd")
        ax.set_xlabel("Hour of Day")
        ax.set_ylabel("Day of Week")
        ax.set_title("Weekly Event Heatmap")
        ax.set_yticks(range(7))
        ax.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        fig.colorbar(cax, ax=ax, label="Event Count")
        plt.tight_layout()
        return fig

    def plot_gantt_chart(
        self,
        tasks: List[Dict[str, Any]],
        figsize: Tuple[int, int] = (14, 10),
        interactive: bool = False,
    ):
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

    def _plot_gantt_matplotlib(self, tasks, figsize=(12, 6)):
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=figsize)
        yticks = []
        yticklabels = []

        # Build mapping from task id/name to row index
        task_id_to_idx = {}
        for idx, task in enumerate(tasks):
            task_id = (
                getattr(task, "id", None)
                or task.get("id")
                or getattr(task, "name", None)
                or task.get("name")
            )
            task_id_to_idx[task_id] = idx

        for idx, task in enumerate(tasks):
            start = getattr(task, "start", None) or task.get("start")
            end = getattr(task, "end", None) or task.get("end")
            label = getattr(task, "name", None) or task.get("name", f"Task {idx+1}")
            yticks.append(idx)
            yticklabels.append(label)
            ax.barh(
                idx, (end - start).total_seconds() / 3600, left=start, height=0.4, align="center"
            )

        # Draw dependencies as arrows
        for idx, task in enumerate(tasks):
            dependencies = getattr(task, "dependencies", None) or task.get("dependencies", [])
            for dep_id in dependencies:
                dep_idx = task_id_to_idx.get(dep_id)
                if dep_idx is not None and dep_idx < len(tasks):
                    # Draw arrow from dep_idx to idx
                    ax.annotate(
                        "",
                        xy=(tasks[idx]["start"], idx),
                        xytext=(tasks[dep_idx]["end"], dep_idx),
                        arrowprops=dict(arrowstyle="->", color="gray", lw=1),
                        va="center",
                    )

        ax.set_yticks(yticks)
        ax.set_yticklabels(yticklabels)
        ax.set_xlabel("Time")
        ax.set_title("Gantt Chart")
        plt.tight_layout()
        return fig

    def _plot_gantt_plotly(self, tasks: List[Dict[str, Any]]):
        """Create interactive Gantt chart using plotly."""
        gantt_data = []

        for task in tasks:
            gantt_data.append(
                dict(
                    Task=task.get("name", "Unnamed Task"),
                    Start=task["start"]
                    if isinstance(task["start"], str)
                    else task["start"].isoformat(),
                    Finish=task["end"] if isinstance(task["end"], str) else task["end"].isoformat(),
                    Resource=task.get("resource", "Default"),
                )
            )

        fig = ff.create_gantt(
            gantt_data,
            colors=self.colors[: len(tasks)],
            index_col="Resource",
            show_colorbar=True,
            group_tasks=True,
        )

        fig.update_layout(
            title="Interactive Gantt Chart",
            xaxis_title="Timeline",
            yaxis_title="Tasks",
            font=dict(size=12),
        )

        return fig

    def plot_schedule_optimization(
        self,
        original_events: List[Dict[str, Any]],
        optimized_events: List[Dict[str, Any]],
        date: datetime,
        figsize: Tuple[int, int] = (15, 10),
    ) -> plt.Figure:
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
        self._plot_schedule_on_axis(ax1, original_events, date, "Original Schedule")

        # Plot optimized schedule
        self._plot_schedule_on_axis(ax2, optimized_events, date, "Optimized Schedule")

        plt.tight_layout()
        return fig

    def _plot_schedule_on_axis(self, ax, events: List[Dict[str, Any]], date: datetime, title: str):
        """Helper method to plot schedule on a specific axis."""
        day_events = self._filter_events_by_date(events, date)

        if not day_events:
            ax.text(
                0.5,
                0.5,
                "No events scheduled",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=12,
                alpha=0.5,
            )
        else:
            for i, event in enumerate(day_events):
                start_time, end_time = self._parse_event_times(event)
                duration = (end_time - start_time).total_seconds() / 3600

                event_y = i * 0.8  # vertical position for this event
                color = self.colors[i % len(self.colors)]

                rect = Rectangle(
                    (start_time.hour + start_time.minute / 60, event_y),
                    duration,
                    0.6,
                    facecolor=color,
                    alpha=0.7,
                    edgecolor="black",
                )
                ax.add_patch(rect)

                ax.text(
                    start_time.hour + start_time.minute / 60 + duration / 2,
                    event_y + 0.3,
                    event.get("summary", "Untitled"),
                    ha="center",
                    va="center",
                    fontsize=9,
                    weight="bold",
                )

        ax.set_xlim(0, 24)
        ax.set_ylim(-0.5, max(len(day_events) * 0.8, 1))
        ax.set_xlabel("Hour of Day", fontsize=10)
        ax.set_ylabel("Events", fontsize=10)
        ax.set_xticks(range(0, 25, 4))
        ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 25, 4)])
        ax.grid(True, alpha=0.3)
        ax.set_title(title, fontsize=12, weight="bold")

    def _filter_events_by_date(
        self, events: List[Dict[str, Any]], target_date: datetime
    ) -> List[Dict[str, Any]]:
        """Filter events by specific date."""
        filtered_events = []
        for event in events:
            start_time, _ = self._parse_event_times(event)
            if start_time.date() == target_date.date():
                filtered_events.append(event)
        return filtered_events

    def _parse_event_times(self, event: Dict[str, Any]) -> Tuple[datetime, datetime]:
        """Parse event start and end times from various formats."""
        start = event.get("start", {})
        end = event.get("end", {})

        if isinstance(start, dict):
            if "dateTime" in start:
                start_time = datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00"))
            else:
                start_time = datetime.fromisoformat(start.get("date", ""))
        else:
            start_time = (
                start if isinstance(start, datetime) else datetime.fromisoformat(str(start))
            )

        if isinstance(end, dict):
            if "dateTime" in end:
                end_time = datetime.fromisoformat(end["dateTime"].replace("Z", "+00:00"))
            else:
                end_time = datetime.fromisoformat(end.get("date", ""))
        else:
            end_time = end if isinstance(end, datetime) else datetime.fromisoformat(str(end))

        return start_time, end_time

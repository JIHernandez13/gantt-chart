"""
Comprehensive unit tests for ScheduleOptimizer module.

Tests cover:
- Event optimization algorithms
- Energy curve calculations
- Schedule scoring and validation
- Suggestion generation
- Edge cases and error handling
"""

from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import numpy as np
import pytest

from scheduler.schedule_optimizer import EventType, Priority, ScheduleOptimizer, TimeBlock


class TestScheduleOptimizer:
    """Test suite for ScheduleOptimizer functionality."""

    def test_initialization(self, schedule_optimizer):
        """Test scheduler initialization with default parameters."""
        assert isinstance(schedule_optimizer, ScheduleOptimizer)
        assert schedule_optimizer.work_start.hour == 9
        assert schedule_optimizer.work_end.hour == 17
        assert schedule_optimizer.break_duration == 15
        assert schedule_optimizer.lunch_duration == 60
        assert len(schedule_optimizer.productivity_curve) > 0

    def test_custom_initialization(self):
        """Test scheduler initialization with custom parameters."""
        from datetime import time

        optimizer = ScheduleOptimizer(
            work_start=time(8, 0), work_end=time(18, 0), break_duration=20, lunch_duration=90
        )

        assert optimizer.work_start.hour == 8
        assert optimizer.work_end.hour == 18
        assert optimizer.break_duration == 20
        assert optimizer.lunch_duration == 90

    def test_productivity_curve_values(self, schedule_optimizer):
        """Test productivity curve contains valid values."""
        for hour, productivity in schedule_optimizer.productivity_curve.items():
            assert isinstance(hour, int)
            assert 6 <= hour <= 22  # Reasonable hour range
            assert 0.0 <= productivity <= 1.0  # Valid productivity range

    def test_optimize_empty_schedule(self, schedule_optimizer):
        """Test optimization with empty event list."""
        target_date = datetime(2024, 1, 15)
        result = schedule_optimizer.optimize_daily_schedule([], target_date)

        assert isinstance(result, list)
        assert len(result) == 0

    def test_optimize_daily_schedule_basic(self, schedule_optimizer, sample_events):
        """Test basic schedule optimization functionality."""
        target_date = datetime(2024, 1, 15)

        # Add flexibility flags to events
        for event in sample_events:
            if event["id"] == "2":  # Deep Work Block
                event["is_flexible"] = True
            else:
                event["is_flexible"] = False

        optimized = schedule_optimizer.optimize_daily_schedule(sample_events, target_date)

        assert len(optimized) == len(sample_events)
        assert all("start" in event and "end" in event for event in optimized)

    def test_flexible_event_optimization(self, schedule_optimizer):
        """Test that flexible events are moved to optimal time slots."""
        target_date = datetime(2024, 1, 15, 9, 0, 0)

        # Create event during low-energy time (afternoon)
        events = [
            {
                "id": "1",
                "summary": "High Priority Task",
                "start": {"dateTime": datetime(2024, 1, 15, 15, 0, 0).isoformat()},
                "end": {"dateTime": datetime(2024, 1, 15, 17, 0, 0).isoformat()},
                "event_type": "task",
                "priority": 4,
                "is_flexible": True,
            }
        ]

        optimized = schedule_optimizer.optimize_daily_schedule(events, target_date)

        # Check if flexible high-priority task was moved to better time
        optimized_start = datetime.fromisoformat(optimized[0]["start"]["dateTime"])
        original_start = datetime.fromisoformat(events[0]["start"]["dateTime"])

        # Task should be moved to a more optimal time slot
        assert optimized_start.hour != original_start.hour or optimized_start != original_start

    def test_fixed_events_unchanged(self, schedule_optimizer):
        """Test that fixed events remain unchanged during optimization."""
        target_date = datetime(2024, 1, 15)

        events = [
            {
                "id": "1",
                "summary": "Fixed Meeting",
                "start": {"dateTime": datetime(2024, 1, 15, 13, 0, 0).isoformat()},
                "end": {"dateTime": datetime(2024, 1, 15, 14, 0, 0).isoformat()},
                "event_type": "meeting",
                "priority": 3,
                "is_flexible": False,
            }
        ]

        optimized = schedule_optimizer.optimize_daily_schedule(events, target_date)

        assert optimized[0]["start"]["dateTime"] == events[0]["start"]["dateTime"]
        assert optimized[0]["end"]["dateTime"] == events[0]["end"]["dateTime"]

    def test_suggest_schedule_improvements(self, schedule_optimizer, sample_events):
        """Test schedule improvement suggestions generation."""
        target_date = datetime(2024, 1, 15)
        suggestions = schedule_optimizer.suggest_schedule_improvements(sample_events, target_date)

        assert isinstance(suggestions, list)
        for suggestion in suggestions:
            assert "type" in suggestion
            assert "message" in suggestion
            assert "severity" in suggestion
            assert suggestion["severity"] in ["low", "medium", "high"]

    def test_overloaded_schedule_suggestions(self, schedule_optimizer):
        """Test suggestions for overloaded schedules."""
        target_date = datetime(2024, 1, 15)

        # Create overloaded schedule (>8 hours work)
        base_time = datetime(2024, 1, 15, 9, 0, 0)
        events = []

        for i in range(6):  # Create 6 x 2-hour work blocks = 12 hours
            events.append(
                {
                    "id": str(i),
                    "summary": f"Work Block {i}",
                    "start": {"dateTime": (base_time + timedelta(hours=i * 2)).isoformat()},
                    "end": {"dateTime": (base_time + timedelta(hours=i * 2 + 2)).isoformat()},
                    "event_type": "task",
                    "priority": 3,
                    "is_flexible": True,
                }
            )

        suggestions = schedule_optimizer.suggest_schedule_improvements(events, target_date)

        # Should suggest schedule is overloaded
        overload_suggestions = [s for s in suggestions if s["type"] == "overload"]
        assert len(overload_suggestions) > 0
        assert overload_suggestions[0]["severity"] == "high"

    def test_missing_breaks_suggestions(self, schedule_optimizer):
        """Test suggestions for missing breaks."""
        target_date = datetime(2024, 1, 15)

        # Create schedule with many work blocks but no breaks
        base_time = datetime(2024, 1, 15, 9, 0, 0)
        events = []

        for i in range(5):  # 5 work blocks without breaks
            events.append(
                {
                    "id": str(i),
                    "summary": f"Work Block {i}",
                    "start": {"dateTime": (base_time + timedelta(hours=i * 1.5)).isoformat()},
                    "end": {"dateTime": (base_time + timedelta(hours=i * 1.5 + 1)).isoformat()},
                    "event_type": "task",
                    "priority": 3,
                    "is_flexible": True,
                }
            )

        suggestions = schedule_optimizer.suggest_schedule_improvements(events, target_date)

        # Should suggest adding breaks
        break_suggestions = [s for s in suggestions if s["type"] == "breaks"]
        assert len(break_suggestions) > 0

    def test_calculate_schedule_score_perfect(self, schedule_optimizer):
        """Test schedule scoring with optimal schedule."""
        target_date = datetime(2024, 1, 15)

        # Create optimal schedule - high priority tasks during high energy times
        events = [
            {
                "id": "1",
                "summary": "High Priority Task",
                "start": {"dateTime": datetime(2024, 1, 15, 10, 0, 0).isoformat()},  # Peak energy
                "end": {"dateTime": datetime(2024, 1, 15, 11, 0, 0).isoformat()},
                "event_type": "task",
                "priority": 4,
                "is_flexible": True,
            }
        ]

        score = schedule_optimizer.calculate_schedule_score(events, target_date)

        assert isinstance(score, float)
        assert 0 <= score <= 100
        assert score > 90  # Should be high score for optimal placement

    def test_calculate_schedule_score_poor(self, schedule_optimizer):
        """Test schedule scoring with suboptimal schedule."""
        target_date = datetime(2024, 1, 15)

        # Create poor schedule - high priority tasks during low energy times
        events = [
            {
                "id": "1",
                "summary": "High Priority Task",
                "start": {
                    "dateTime": datetime(2024, 1, 15, 13, 0, 0).isoformat()
                },  # Low energy (lunch)
                "end": {"dateTime": datetime(2024, 1, 15, 15, 0, 0).isoformat()},
                "event_type": "task",
                "priority": 4,
                "is_flexible": True,
            }
        ]

        score = schedule_optimizer.calculate_schedule_score(events, target_date)

        assert isinstance(score, float)
        assert 0 <= score <= 100
        assert score < 90  # Should be lower score for poor placement

    def test_find_optimal_meeting_time(self, schedule_optimizer):
        """Test optimal meeting time finding."""
        target_date = datetime(2024, 1, 15)

        # Create availability for multiple participants
        participants_availability = [
            [  # Participant 1
                (datetime(2024, 1, 15, 9, 0), datetime(2024, 1, 15, 12, 0)),
                (datetime(2024, 1, 15, 14, 0), datetime(2024, 1, 15, 17, 0)),
            ],
            [  # Participant 2
                (datetime(2024, 1, 15, 10, 0), datetime(2024, 1, 15, 11, 0)),
                (datetime(2024, 1, 15, 15, 0), datetime(2024, 1, 15, 16, 0)),
            ],
        ]

        optimal_time = schedule_optimizer.find_optimal_meeting_time(
            duration_minutes=60,
            participants_availability=participants_availability,
            date=target_date,
        )

        if optimal_time:  # May be None if no suitable time found
            assert isinstance(optimal_time, datetime)
            assert target_date.date() == optimal_time.date()

    def test_edge_case_empty_availability(self, schedule_optimizer):
        """Test meeting scheduling with empty availability."""
        target_date = datetime(2024, 1, 15)

        result = schedule_optimizer.find_optimal_meeting_time(
            duration_minutes=60, participants_availability=[], date=target_date
        )

        assert result is None

    def test_edge_case_no_common_availability(self, schedule_optimizer):
        """Test meeting scheduling with no common availability."""
        target_date = datetime(2024, 1, 15)

        participants_availability = [
            [(datetime(2024, 1, 15, 9, 0), datetime(2024, 1, 15, 10, 0))],
            [(datetime(2024, 1, 15, 11, 0), datetime(2024, 1, 15, 12, 0))],
        ]

        result = schedule_optimizer.find_optimal_meeting_time(
            duration_minutes=60,
            participants_availability=participants_availability,
            date=target_date,
        )

        assert result is None

    def test_time_block_creation(self):
        """Test TimeBlock data structure creation and properties."""
        start_time = datetime(2024, 1, 15, 9, 0)
        end_time = datetime(2024, 1, 15, 10, 30)

        block = TimeBlock(
            start=start_time,
            end=end_time,
            event_id="test-event",
            event_type=EventType.MEETING,
            priority=Priority.HIGH,
            is_flexible=False,
        )

        assert block.start == start_time
        assert block.end == end_time
        assert block.duration_minutes == 90
        assert block.event_id == "test-event"
        assert block.event_type == EventType.MEETING
        assert block.priority == Priority.HIGH
        assert not block.is_flexible

    def test_time_block_overlap_detection(self):
        """Test TimeBlock overlap detection."""
        block1 = TimeBlock(
            start=datetime(2024, 1, 15, 9, 0),
            end=datetime(2024, 1, 15, 10, 0),
            event_type=EventType.MEETING,
        )

        # Overlapping block
        block2 = TimeBlock(
            start=datetime(2024, 1, 15, 9, 30),
            end=datetime(2024, 1, 15, 10, 30),
            event_type=EventType.TASK,
        )

        # Non-overlapping block
        block3 = TimeBlock(
            start=datetime(2024, 1, 15, 10, 30),
            end=datetime(2024, 1, 15, 11, 30),
            event_type=EventType.TASK,
        )

        assert block1.overlaps_with(block2)
        assert block2.overlaps_with(block1)
        assert not block1.overlaps_with(block3)
        assert not block3.overlaps_with(block1)

    def test_productivity_curve_customization(self):
        """Test custom productivity curve application."""
        optimizer = ScheduleOptimizer()

        # Set custom productivity curve
        custom_curve = {8: 0.5, 9: 0.8, 10: 1.0, 11: 0.9, 12: 0.3}
        optimizer.productivity_curve = custom_curve

        assert optimizer.productivity_curve == custom_curve

        # Test that custom curve is used in optimization
        target_date = datetime(2024, 1, 15)
        events = [
            {
                "id": "1",
                "summary": "Task",
                "start": {"dateTime": datetime(2024, 1, 15, 8, 0, 0).isoformat()},
                "end": {"dateTime": datetime(2024, 1, 15, 9, 0, 0).isoformat()},
                "event_type": "task",
                "priority": 4,
                "is_flexible": True,
            }
        ]

        optimized = optimizer.optimize_daily_schedule(events, target_date)
        # Should move task from 8am (0.5 energy) to 10am (1.0 energy)
        optimized_hour = datetime.fromisoformat(optimized[0]["start"]["dateTime"]).hour
        assert optimized_hour == 10

    @pytest.mark.performance
    def test_optimization_performance(self, schedule_optimizer, benchmark):
        """Test schedule optimization performance with large datasets."""
        target_date = datetime(2024, 1, 15)

        # Create large event set
        large_event_set = []
        base_time = datetime(2024, 1, 15, 9, 0, 0)

        for i in range(100):  # 100 events
            large_event_set.append(
                {
                    "id": str(i),
                    "summary": f"Event {i}",
                    "start": {"dateTime": (base_time + timedelta(minutes=i * 10)).isoformat()},
                    "end": {"dateTime": (base_time + timedelta(minutes=i * 10 + 30)).isoformat()},
                    "event_type": "task",
                    "priority": (i % 4) + 1,
                    "is_flexible": i % 2 == 0,  # Half flexible
                }
            )

        # Benchmark the optimization
        result = benchmark(schedule_optimizer.optimize_daily_schedule, large_event_set, target_date)

        assert len(result) == len(large_event_set)
        assert all("start" in event and "end" in event for event in result)

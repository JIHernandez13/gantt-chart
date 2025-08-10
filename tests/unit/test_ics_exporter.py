"""
Comprehensive unit tests for ICSExporter module.

Tests cover:
- ICS file generation and format compliance
- Event and task export functionality
- Calendar subscription creation
- Date/time handling and timezone support
- Error handling and edge cases
"""

import os
import tempfile
from datetime import date, datetime, timedelta
from unittest.mock import mock_open, patch

import pytest
import pytz

from scheduler.ics_exporter import ICSExporter


class TestICSExporter:
    """Test suite for ICSExporter functionality."""

    def test_initialization_default(self):
        """Test exporter initialization with default timezone."""
        exporter = ICSExporter()

        assert exporter.timezone.zone == "UTC"
        assert exporter.prodid == "-//Gantt Chart Scheduler//EN"

    def test_initialization_custom_timezone(self):
        """Test exporter initialization with custom timezone."""
        exporter = ICSExporter(timezone="America/New_York")

        assert exporter.timezone.zone == "America/New_York"

    def test_export_schedule_to_ics_basic(self, ics_exporter, sample_events, temp_directory):
        """Test basic schedule export to ICS format."""
        output_file = os.path.join(temp_directory, "test_schedule.ics")

        result_file = ics_exporter.export_schedule_to_ics(
            sample_events, output_file, "Test Schedule"
        )

        assert result_file == output_file
        assert os.path.exists(output_file)

        # Verify file contents
        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "BEGIN:VCALENDAR" in content
        assert "END:VCALENDAR" in content
        assert "VERSION:2.0" in content
        assert "PRODID:-//Gantt Chart Scheduler//EN" in content
        assert "X-WR-CALNAME:Test Schedule" in content

    def test_export_schedule_events_included(self, ics_exporter, sample_events, temp_directory):
        """Test that all events are included in ICS export."""
        output_file = os.path.join(temp_directory, "events_test.ics")

        ics_exporter.export_schedule_to_ics(sample_events, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have one VEVENT per sample event
        event_count = content.count("BEGIN:VEVENT")
        assert event_count == len(sample_events)

        # Check for event summaries
        for event in sample_events:
            assert event["summary"] in content

    def test_export_gantt_to_ics_basic(self, ics_exporter, temp_directory):
        """Test basic Gantt chart export to ICS format."""
        output_file = os.path.join(temp_directory, "test_gantt.ics")

        # Sample task data
        tasks = [
            {
                "id": "task1",
                "name": "Requirements Analysis",
                "start_date": date(2024, 1, 15),
                "end_date": date(2024, 1, 18),
                "status": "not_started",
                "priority": 9,
                "dependencies": [],
            },
            {
                "id": "task2",
                "name": "System Design",
                "start_date": date(2024, 1, 19),
                "end_date": date(2024, 1, 24),
                "status": "in_progress",
                "priority": 8,
                "dependencies": ["task1"],
                "is_critical": True,
            },
        ]

        result_file = ics_exporter.export_gantt_to_ics(tasks, output_file, "Test Project")

        assert result_file == output_file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "X-WR-CALNAME:Test Project - Gantt Chart" in content
        assert "BEGIN:VTODO" in content  # Should have TODO items
        assert "BEGIN:VEVENT" in content  # Should have visual events

    def test_export_gantt_task_properties(self, ics_exporter, temp_directory):
        """Test that task properties are correctly exported."""
        output_file = os.path.join(temp_directory, "task_props.ics")

        tasks = [
            {
                "id": "complex-task",
                "name": "Complex Task with Properties",
                "start_date": date(2024, 1, 15),
                "end_date": date(2024, 1, 20),
                "status": "in_progress",
                "priority": 7,
                "progress": 0.3,
                "dependencies": ["prereq1", "prereq2"],
                "required_resources": {"Alice": 1.0, "Bob": 0.5},
                "duration_days": 5,
                "is_critical": True,
                "is_milestone": False,
                "description": "A complex task with many properties",
            }
        ]

        ics_exporter.export_gantt_to_ics(tasks, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Check task properties in description
        assert "Dependencies: prereq1, prereq2" in content
        assert "Required Resources: Alice: 1.0, Bob: 0.5" in content
        assert "Duration: 5 days" in content
        assert "PRIORITY:7" in content
        assert "STATUS:IN-PROCESS" in content
        assert "PERCENT-COMPLETE:30" in content
        assert "CATEGORIES:Critical Path" in content

    def test_export_mixed_calendar(self, ics_exporter, sample_events, temp_directory):
        """Test mixed calendar export (events + tasks)."""
        output_file = os.path.join(temp_directory, "mixed_calendar.ics")

        tasks = [
            {
                "id": "task1",
                "name": "Project Task",
                "start_date": date(2024, 1, 20),
                "end_date": date(2024, 1, 25),
                "status": "not_started",
                "priority": 8,
            }
        ]

        result_file = ics_exporter.export_mixed_calendar(
            sample_events, tasks, output_file, "Mixed Schedule"
        )

        assert result_file == output_file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should contain both events and tasks
        assert "BEGIN:VEVENT" in content
        assert "BEGIN:VTODO" in content
        assert "X-WR-CALNAME:Mixed Schedule" in content

        # Check for both event and task content
        assert sample_events[0]["summary"] in content
        assert "Project Task" in content

    def test_create_calendar_subscription(self, ics_exporter, sample_events, temp_directory):
        """Test calendar subscription creation."""
        output_file = os.path.join(temp_directory, "subscription.ics")

        result_file = ics_exporter.create_calendar_subscription(
            sample_events, output_file, refresh_interval_hours=2
        )

        assert result_file == output_file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "METHOD:PUBLISH" in content
        assert "X-PUBLISHED-TTL:PT2H" in content  # 2-hour refresh

    def test_parse_event_times_datetime(self, ics_exporter):
        """Test parsing event times in datetime format."""
        event = {
            "start": {"dateTime": "2024-01-15T10:00:00Z"},
            "end": {"dateTime": "2024-01-15T11:00:00Z"},
        }

        start_time, end_time = ics_exporter._parse_event_times(event)

        assert isinstance(start_time, datetime)
        assert isinstance(end_time, datetime)
        assert start_time.hour == 10
        assert end_time.hour == 11

    def test_parse_event_times_date(self, ics_exporter):
        """Test parsing event times in date format (all-day events)."""
        event = {"start": {"date": "2024-01-15"}, "end": {"date": "2024-01-16"}}

        start_time, end_time = ics_exporter._parse_event_times(event)

        assert isinstance(start_time, date)
        assert isinstance(end_time, date)
        assert start_time == date(2024, 1, 15)
        assert end_time == date(2024, 1, 16)

    def test_parse_event_times_direct_objects(self, ics_exporter):
        """Test parsing when start/end are direct datetime objects."""
        start_dt = datetime(2024, 1, 15, 14, 30)
        end_dt = datetime(2024, 1, 15, 16, 0)

        event = {"start": start_dt, "end": end_dt}

        start_time, end_time = ics_exporter._parse_event_times(event)

        assert start_time == start_dt
        assert end_time == end_dt

    def test_parse_date_various_formats(self, ics_exporter):
        """Test parsing dates in various formats."""
        # Test datetime object
        dt = datetime(2024, 1, 15, 10, 30)
        result = ics_exporter._parse_date(dt)
        assert result == dt

        # Test date object
        d = date(2024, 1, 15)
        result = ics_exporter._parse_date(d)
        assert result == d

        # Test ISO string with timezone
        iso_str = "2024-01-15T10:30:00+00:00"
        result = ics_exporter._parse_date(iso_str)
        assert isinstance(result, datetime)
        assert result.hour == 10
        assert result.minute == 30

        # Test date string
        date_str = "2024-01-15"
        result = ics_exporter._parse_date(date_str)
        assert isinstance(result, date)
        assert result == date(2024, 1, 15)

    def test_parse_date_invalid_format(self, ics_exporter):
        """Test parsing invalid date format."""
        with pytest.raises(ValueError, match="Unable to parse date"):
            ics_exporter._parse_date("invalid-date-format")

    def test_add_reminders(self, ics_exporter, temp_directory):
        """Test adding reminders/alarms to events."""
        output_file = os.path.join(temp_directory, "reminders.ics")

        events = [
            {
                "id": "1",
                "summary": "Important Meeting",
                "start": {"dateTime": "2024-01-15T10:00:00Z"},
                "end": {"dateTime": "2024-01-15T11:00:00Z"},
                "reminders": [{"minutes_before": 15}, {"hours_before": 1}],
            }
        ]

        ics_exporter.export_schedule_to_ics(events, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have alarm components
        assert "BEGIN:VALARM" in content
        assert "ACTION:DISPLAY" in content
        assert "TRIGGER:-PT15M" in content  # 15 minutes before
        assert "TRIGGER:-PT1H" in content  # 1 hour before

    def test_event_categories_and_properties(self, ics_exporter, temp_directory):
        """Test event categories and additional properties."""
        output_file = os.path.join(temp_directory, "properties.ics")

        events = [
            {
                "id": "1",
                "summary": "Categorized Event",
                "start": {"dateTime": "2024-01-15T10:00:00Z"},
                "end": {"dateTime": "2024-01-15T11:00:00Z"},
                "description": "Event with properties",
                "location": "Conference Room A",
                "categories": ["Meeting", "Important"],
                "priority": 3,
                "status": "confirmed",
                "blocks_time": False,  # Should be TRANSPARENT
            }
        ]

        ics_exporter.export_schedule_to_ics(events, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "DESCRIPTION:Event with properties" in content
        assert "LOCATION:Conference Room A" in content
        assert "CATEGORIES:Meeting,Important" in content
        assert "PRIORITY:3" in content
        assert "STATUS:CONFIRMED" in content
        assert "TRANSP:TRANSPARENT" in content

    def test_timezone_handling(self, temp_directory):
        """Test timezone handling in ICS export."""
        # Create exporter with specific timezone
        exporter = ICSExporter(timezone="America/New_York")
        output_file = os.path.join(temp_directory, "timezone.ics")

        events = [
            {
                "id": "1",
                "summary": "Timezone Test",
                "start": {"dateTime": "2024-01-15T10:00:00-05:00"},  # EST
                "end": {"dateTime": "2024-01-15T11:00:00-05:00"},
            }
        ]

        exporter.export_schedule_to_ics(events, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "X-WR-TIMEZONE:America/New_York" in content

    def test_has_valid_dates(self, ics_exporter):
        """Test validation of task dates."""
        # Valid task with both dates
        valid_task = {"start_date": date(2024, 1, 15), "end_date": date(2024, 1, 20)}
        assert ics_exporter._has_valid_dates(valid_task)

        # Valid task with datetime strings
        valid_task2 = {"start": "2024-01-15T10:00:00Z", "end": "2024-01-15T11:00:00Z"}
        assert ics_exporter._has_valid_dates(valid_task2)

        # Invalid task missing end date
        invalid_task = {"start_date": date(2024, 1, 15)}
        assert not ics_exporter._has_valid_dates(invalid_task)

        # Invalid task with no dates
        empty_task = {}
        assert not ics_exporter._has_valid_dates(empty_task)

    def test_empty_events_list(self, ics_exporter, temp_directory):
        """Test export with empty events list."""
        output_file = os.path.join(temp_directory, "empty.ics")

        result_file = ics_exporter.export_schedule_to_ics([], output_file)

        assert result_file == output_file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should still have valid calendar structure
        assert "BEGIN:VCALENDAR" in content
        assert "END:VCALENDAR" in content
        assert "VERSION:2.0" in content
        # Should not have any events
        assert "BEGIN:VEVENT" not in content

    def test_special_characters_in_content(self, ics_exporter, temp_directory):
        """Test handling of special characters in event content."""
        output_file = os.path.join(temp_directory, "special_chars.ics")

        events = [
            {
                "id": "1",
                "summary": 'Event with "quotes" & special chars: àéîöü',
                "start": {"dateTime": "2024-01-15T10:00:00Z"},
                "end": {"dateTime": "2024-01-15T11:00:00Z"},
                "description": "Line 1\\nLine 2\nComma, semicolon; colon: test",
                "location": "Room #123 @ Building A/B",
            }
        ]

        ics_exporter.export_schedule_to_ics(events, output_file)

        # Should not raise exceptions and create valid file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # File should contain the special characters (possibly escaped)
        assert "quotes" in content
        assert "special chars" in content

    def test_large_event_set_export(self, ics_exporter, temp_directory):
        """Test export performance and correctness with large event sets."""
        output_file = os.path.join(temp_directory, "large_set.ics")

        # Generate large event set
        events = []
        base_time = datetime(2024, 1, 1, 9, 0, 0)

        for i in range(500):  # 500 events
            events.append(
                {
                    "id": f"event-{i}",
                    "summary": f"Event {i}",
                    "start": {"dateTime": (base_time + timedelta(hours=i)).isoformat()},
                    "end": {"dateTime": (base_time + timedelta(hours=i, minutes=30)).isoformat()},
                    "priority": (i % 9) + 1,
                }
            )

        result_file = ics_exporter.export_schedule_to_ics(events, output_file)

        assert result_file == output_file
        assert os.path.exists(output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have all events
        event_count = content.count("BEGIN:VEVENT")
        assert event_count == 500

        # File should be properly formatted
        assert content.count("BEGIN:VEVENT") == content.count("END:VEVENT")

    def test_file_write_permissions(self, ics_exporter):
        """Test handling of file write permission errors."""
        # Try to write to invalid/protected path
        invalid_path = "/root/protected/file.ics"  # Likely to be protected

        events = [
            {
                "id": "1",
                "summary": "Test Event",
                "start": {"dateTime": "2024-01-15T10:00:00Z"},
                "end": {"dateTime": "2024-01-15T11:00:00Z"},
            }
        ]

        # Should handle permission errors gracefully
        try:
            ics_exporter.export_schedule_to_ics(events, invalid_path)
        except (PermissionError, OSError, FileNotFoundError):
            # Expected - permission denied or path doesn't exist
            pass

    @pytest.mark.performance
    def test_export_performance(self, ics_exporter, benchmark, temp_directory):
        """Test ICS export performance with realistic dataset."""
        output_file = os.path.join(temp_directory, "performance_test.ics")

        # Create realistic event dataset
        events = []
        base_time = datetime(2024, 1, 1, 9, 0, 0)

        for i in range(100):
            events.append(
                {
                    "id": f"event-{i}",
                    "summary": f"Meeting {i}",
                    "start": {
                        "dateTime": (base_time + timedelta(days=i // 5, hours=i % 8)).isoformat()
                    },
                    "end": {
                        "dateTime": (
                            base_time + timedelta(days=i // 5, hours=i % 8 + 1)
                        ).isoformat()
                    },
                    "description": f"Description for event {i}",
                    "location": f"Room {i % 10}",
                    "priority": (i % 9) + 1,
                    "categories": ["Work", "Meeting"] if i % 2 == 0 else ["Personal"],
                }
            )

        # Benchmark the export operation
        result = benchmark(
            ics_exporter.export_schedule_to_ics, events, output_file, "Performance Test Calendar"
        )

        assert result == output_file
        assert os.path.exists(output_file)

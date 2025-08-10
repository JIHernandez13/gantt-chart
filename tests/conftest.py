"""
Pytest configuration and shared fixtures for comprehensive test automation.

This module provides:
- Global test configuration and settings
- Shared fixtures for all test modules
- Test data management and cleanup
- Mock services and dependency injection
"""

import json
import os
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

# Add project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scheduler import (
    GanttPlanner,
    GoogleCalendarManager,
    ICSExporter,
    ScheduleOptimizer,
    ScheduleVisualizer,
)
from scheduler.gantt_planner import Resource, Task, TaskStatus
from scheduler.schedule_optimizer import EventType, Priority

# Test Configuration
pytest_plugins = []

# pytest_plugins = []
@pytest.fixture(scope="session")
def test_session_id():
    """Unique session identifier for test isolation."""
    return f"test-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


@pytest.fixture(scope="session")
def temp_directory():
    """Temporary directory for test artifacts."""
    temp_dir = tempfile.mkdtemp(prefix="gantt_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_credentials_path(temp_directory):
    """Mock Google Calendar credentials file."""
    creds_path = os.path.join(temp_directory, "test_credentials.json")
    mock_creds = {
        "installed": {
            "client_id": "test-client-id",
            "client_secret": "test-client-secret",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://accounts.google.com/o/oauth2/token",
        }
    }
    with open(creds_path, "w") as f:
        json.dump(mock_creds, f)
    return creds_path


# Sample Test Data Fixtures
@pytest.fixture
def sample_events():
    """Sample calendar events for testing."""
    base_time = datetime(2024, 1, 15, 9, 0, 0)
    return [
        {
            "id": "1",
            "summary": "Team Meeting",
            "start": {"dateTime": base_time.isoformat()},
            "end": {"dateTime": (base_time + timedelta(hours=1)).isoformat()},
            "event_type": "meeting",
            "priority": 3,
            "is_flexible": False,
        },
        {
            "id": "2",
            "summary": "Deep Work Block",
            "start": {"dateTime": (base_time + timedelta(hours=2)).isoformat()},
            "end": {"dateTime": (base_time + timedelta(hours=4)).isoformat()},
            "event_type": "task",
            "priority": 4,
            "is_flexible": True,
        },
        {
            "id": "3",
            "summary": "Client Call",
            "start": {"dateTime": (base_time + timedelta(hours=5)).isoformat()},
            "end": {"dateTime": (base_time + timedelta(hours=6)).isoformat()},
            "event_type": "meeting",
            "priority": 4,
            "is_flexible": False,
        },
    ]


@pytest.fixture
def sample_tasks():
    """Sample Gantt chart tasks for testing."""
    return [
        Task("req", "Requirements Analysis", 3, [], 9),
        Task("design", "System Design", 5, ["req"], 8),
        Task("dev", "Development", 8, ["design"], 9),
        Task("test", "Testing", 4, ["dev"], 7),
    ]


@pytest.fixture
def sample_resources():
    """Sample project resources for testing."""
    return [
        Resource("Alice", capacity=1.0, skills={"analysis", "design"}),
        Resource("Bob", capacity=1.0, skills={"development"}),
        Resource("Carol", capacity=0.5, skills={"testing", "qa"}),
    ]


# Component Fixtures
@pytest.fixture
def schedule_optimizer():
    """Pre-configured schedule optimizer instance."""
    optimizer = ScheduleOptimizer()
    # Custom productivity curve for testing
    optimizer.productivity_curve = {
        9: 0.8,
        10: 1.0,
        11: 0.9,
        12: 0.6,
        13: 0.5,
        14: 0.7,
        15: 0.9,
        16: 0.8,
    }
    return optimizer


@pytest.fixture
def gantt_planner():
    """Pre-configured Gantt planner instance."""
    return GanttPlanner(project_start=date(2024, 1, 15))


@pytest.fixture
def schedule_visualizer():
    """Pre-configured schedule visualizer instance."""
    return ScheduleVisualizer()


@pytest.fixture
def ics_exporter():
    """Pre-configured ICS exporter instance."""
    return ICSExporter(timezone="UTC")


# Mock Services
@pytest.fixture
def mock_google_calendar_service():
    """Mock Google Calendar API service."""
    mock_service = Mock()

    # Mock calendar list
    mock_service.calendarList.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "primary", "summary": "Test Calendar", "primary": True}]
    }

    # Mock events
    mock_service.events.return_value.list.return_value.execute.return_value = {"items": []}

    # Mock event creation
    mock_service.events.return_value.insert.return_value.execute.return_value = {
        "id": "test-event-id",
        "summary": "Test Event",
        "start": {"dateTime": "2024-01-15T10:00:00Z"},
        "end": {"dateTime": "2024-01-15T11:00:00Z"},
    }

    return mock_service


@pytest.fixture
def mock_matplotlib():
    """Mock matplotlib to prevent GUI windows in tests."""
    with patch("matplotlib.pyplot.show"):
        with patch("matplotlib.pyplot.savefig") as mock_save:
            yield mock_save


# Test Data Validation
def validate_event_structure(event):
    """Validate event data structure."""
    required_fields = ["id", "summary", "start", "end"]
    return all(field in event for field in required_fields)


def validate_task_structure(task):
    """Validate task data structure."""
    required_attrs = ["id", "name", "duration_days"]
    return all(hasattr(task, attr) for attr in required_attrs)


# Performance Test Helpers
@pytest.fixture
def benchmark_config():
    """Configuration for performance benchmarks."""
    return {
        "max_time": 5.0,  # Maximum execution time in seconds
        "min_rounds": 5,  # Minimum benchmark rounds
        "max_rounds": 50,  # Maximum benchmark rounds
    }


# Test Markers
pytest.mark.slow = pytest.mark.mark("slow", "Slow tests that may take longer to execute")

pytest.mark.integration = pytest.mark.mark(
    "integration", "Integration tests that require external services"
)

pytest.mark.performance = pytest.mark.mark("performance", "Performance and benchmark tests")

pytest.mark.visual = pytest.mark.mark("visual", "Visual output and chart generation tests")

# Cleanup Hooks
def pytest_runtest_teardown(item, nextitem):
    """Cleanup after each test."""
    # Clear any matplotlib figures
    try:
        import matplotlib.pyplot as plt

        plt.close("all")
    except ImportError:
        pass

    # Clear any temp files created during test
    # temp_pattern = f"/tmp/test-{item.session.sessionid}*"  # Removed: sessionid not available
    # Temp file cleanup skipped: temp_pattern and sessionid not available

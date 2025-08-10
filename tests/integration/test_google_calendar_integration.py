"""
Integration tests for Google Calendar API integration.

These tests verify:
- Authentication flow and credential handling
- Calendar API operations (CRUD)
- Data format validation and transformation
- Error handling and rate limiting
- ICS import/export integration

Note: These tests can run with mocked services or real API (if credentials provided)
"""

import json
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import pytest
import responses

from scheduler.calendar_integration import GoogleCalendarManager


@pytest.mark.integration
class TestGoogleCalendarManager:
    """Integration test suite for Google Calendar API operations."""

    def test_initialization_without_credentials(self):
        """Test initialization when credentials file doesn't exist."""
        with pytest.raises(FileNotFoundError, match="Credentials file not found"):
            GoogleCalendarManager(credentials_path="nonexistent.json")

    def test_initialization_with_mock_credentials(self, mock_credentials_path):
        """Test initialization with mock credentials file."""
        with patch("scheduler.calendar_integration.build") as mock_build, patch(
            "scheduler.calendar_integration.InstalledAppFlow"
        ) as mock_flow:

            # Mock the OAuth flow
            mock_creds = Mock()
            mock_creds.valid = True
            mock_flow.from_client_secrets_file.return_value.run_local_server.return_value = (
                mock_creds
            )

            # Mock the service build
            mock_service = Mock()
            mock_build.return_value = mock_service

            manager = GoogleCalendarManager(credentials_path=mock_credentials_path)

            assert manager.service == mock_service
            assert manager.credentials_path == mock_credentials_path

    @patch("scheduler.calendar_integration.build")
    @patch("scheduler.calendar_integration.InstalledAppFlow")
    def test_authentication_flow(self, mock_flow, mock_build, mock_credentials_path):
        """Test complete OAuth authentication flow."""
        # Mock credentials
        mock_creds = Mock()
        mock_creds.valid = True
        mock_creds.expired = False
        mock_creds.refresh_token = None

        # Mock flow
        mock_flow_instance = Mock()
        mock_flow_instance.run_local_server.return_value = mock_creds
        mock_flow.from_client_secrets_file.return_value = mock_flow_instance

        # Mock service
        mock_service = Mock()
        mock_build.return_value = mock_service

        with patch("builtins.open", mock_open()):
            with patch("pickle.dump"):
                manager = GoogleCalendarManager(credentials_path=mock_credentials_path)

        # Verify authentication flow was called
        mock_flow.from_client_secrets_file.assert_called_once_with(
            mock_credentials_path, GoogleCalendarManager.SCOPES
        )
        mock_flow_instance.run_local_server.assert_called_once_with(port=0)
        mock_build.assert_called_once_with("calendar", "v3", credentials=mock_creds)

    @patch("scheduler.calendar_integration.build")
    def test_token_refresh_flow(self, mock_build, mock_credentials_path, temp_directory):
        """Test token refresh when credentials are expired."""
        # Create expired token file
        token_path = os.path.join(temp_directory, "token.pickle")

        mock_expired_creds = Mock()
        mock_expired_creds.valid = False
        mock_expired_creds.expired = True
        mock_expired_creds.refresh_token = "refresh_token"

        mock_service = Mock()
        mock_build.return_value = mock_service

        with patch("pickle.load", return_value=mock_expired_creds), patch("pickle.dump"), patch(
            "builtins.open", mock_open()
        ), patch("os.path.exists", return_value=True):

            manager = GoogleCalendarManager(
                credentials_path=mock_credentials_path, token_path=token_path
            )

        # Should have attempted to refresh
        mock_expired_creds.refresh.assert_called_once()
        mock_build.assert_called_once_with("calendar", "v3", credentials=mock_expired_creds)

    def test_get_calendars(self, mock_google_calendar_service):
        """Test retrieving calendar list."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")
            calendars = manager.get_calendars()

        assert isinstance(calendars, list)
        assert len(calendars) == 1
        assert calendars[0]["id"] == "primary"
        assert calendars[0]["summary"] == "Test Calendar"

        # Verify API was called
        mock_google_calendar_service.calendarList.assert_called_once()
        mock_google_calendar_service.calendarList.return_value.list.assert_called_once()

    def test_get_events_default_parameters(self, mock_google_calendar_service):
        """Test getting events with default parameters."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")
            events = manager.get_events()

        assert isinstance(events, list)

        # Verify API call with default parameters
        mock_google_calendar_service.events.assert_called_once()
        events_mock = mock_google_calendar_service.events.return_value
        events_mock.list.assert_called_once()

        call_kwargs = events_mock.list.call_args[1]
        assert call_kwargs["calendarId"] == "primary"
        assert call_kwargs["maxResults"] == 100
        assert call_kwargs["singleEvents"] == True
        assert call_kwargs["orderBy"] == "startTime"

    def test_get_events_custom_parameters(self, mock_google_calendar_service):
        """Test getting events with custom parameters."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            time_min = datetime(2024, 1, 1, 0, 0, 0)
            time_max = datetime(2024, 1, 31, 23, 59, 59)

            events = manager.get_events(
                calendar_id="custom-cal", time_min=time_min, time_max=time_max, max_results=50
            )

        # Verify API call with custom parameters
        events_mock = mock_google_calendar_service.events.return_value
        call_kwargs = events_mock.list.call_args[1]

        assert call_kwargs["calendarId"] == "custom-cal"
        assert call_kwargs["maxResults"] == 50
        assert time_min.isoformat() + "Z" in call_kwargs["timeMin"]
        assert time_max.isoformat() + "Z" in call_kwargs["timeMax"]

    def test_create_event_success(self, mock_google_calendar_service):
        """Test successful event creation."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            event_data = {
                "summary": "Test Meeting",
                "start": {"dateTime": "2024-01-15T10:00:00-08:00"},
                "end": {"dateTime": "2024-01-15T11:00:00-08:00"},
                "description": "Test event description",
            }

            created_event = manager.create_event(**event_data)

        assert created_event["id"] == "test-event-id"
        assert created_event["summary"] == "Test Event"

        # Verify API call
        events_mock = mock_google_calendar_service.events.return_value
        events_mock.insert.assert_called_once()
        call_kwargs = events_mock.insert.call_args[1]

        assert call_kwargs["calendarId"] == "primary"
        assert "body" in call_kwargs

    def test_create_event_custom_calendar(self, mock_google_calendar_service):
        """Test creating event in custom calendar."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            event_data = {
                "summary": "Custom Calendar Event",
                "start": {"dateTime": "2024-01-15T14:00:00Z"},
                "end": {"dateTime": "2024-01-15T15:00:00Z"},
            }

            created_event = manager.create_event(calendar_id="work-calendar", **event_data)

        # Verify correct calendar was used
        events_mock = mock_google_calendar_service.events.return_value
        call_kwargs = events_mock.insert.call_args[1]
        assert call_kwargs["calendarId"] == "work-calendar"

    def test_update_event(self, mock_google_calendar_service):
        """Test updating existing event."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            update_data = {"summary": "Updated Meeting Title", "description": "Updated description"}

            updated_event = manager.update_event("primary", "event-123", **update_data)

        assert updated_event["id"] == "test-event-id"

        # Verify API call
        events_mock = mock_google_calendar_service.events.return_value
        events_mock.update.assert_called_once()
        call_kwargs = events_mock.update.call_args[1]

        assert call_kwargs["calendarId"] == "primary"
        assert call_kwargs["eventId"] == "event-123"
        assert "body" in call_kwargs

    def test_delete_event(self, mock_google_calendar_service):
        """Test deleting event."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            manager.delete_event("primary", "event-to-delete")

        # Verify API call
        events_mock = mock_google_calendar_service.events.return_value
        events_mock.delete.assert_called_once()
        call_kwargs = events_mock.delete.call_args[1]

        assert call_kwargs["calendarId"] == "primary"
        assert call_kwargs["eventId"] == "event-to-delete"

    def test_export_to_ics_integration(self, mock_google_calendar_service, temp_directory):
        """Test ICS export integration with calendar data."""
        # Mock events with comprehensive data
        mock_events = [
            {
                "id": "event1",
                "summary": "Team Meeting",
                "start": {"dateTime": "2024-01-15T10:00:00Z"},
                "end": {"dateTime": "2024-01-15T11:00:00Z"},
                "description": "Weekly team sync",
                "location": "Conference Room A",
            },
            {
                "id": "event2",
                "summary": "Project Review",
                "start": {"date": "2024-01-16"},
                "end": {"date": "2024-01-17"},
                "description": "All-day project review",
            },
        ]

        # Override the mock to return our test events
        mock_google_calendar_service.events.return_value.list.return_value.execute.return_value = {
            "items": mock_events
        }

        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")
            output_file = os.path.join(temp_directory, "export_test.ics")

            # Get events and export
            events = manager.get_events()
            manager.export_to_ics(events, output_file)

        # Verify file was created and contains expected content
        assert os.path.exists(output_file)

        with open(output_file, "r") as f:
            content = f.read()

        assert "BEGIN:VCALENDAR" in content
        assert "Team Meeting" in content
        assert "Project Review" in content
        assert "Conference Room A" in content

    def test_import_from_ics_integration(self, mock_google_calendar_service, temp_directory):
        """Test importing ICS file to Google Calendar."""
        # Create test ICS file
        ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
DTSTART:20240115T100000Z
DTEND:20240115T110000Z
SUMMARY:Imported Event
DESCRIPTION:Event imported from ICS
LOCATION:Test Location
UID:imported-event-1
END:VEVENT
END:VCALENDAR"""

        ics_file = os.path.join(temp_directory, "import_test.ics")
        with open(ics_file, "w") as f:
            f.write(ics_content)

        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")
            created_events = manager.import_from_ics(ics_file, "primary")

        assert len(created_events) == 1

        # Verify event was created via API
        events_mock = mock_google_calendar_service.events.return_value
        events_mock.insert.assert_called_once()

        call_kwargs = events_mock.insert.call_args[1]
        assert call_kwargs["calendarId"] == "primary"
        assert "summary" in call_kwargs["body"]

    @pytest.mark.slow
    def test_api_error_handling(self, mock_credentials_path):
        """Test handling of various API errors."""
        # Mock service that raises exceptions
        mock_service = Mock()

        # Test different HTTP errors
        from googleapiclient.errors import HttpError

        # Create mock HTTP error
        mock_error = HttpError(
            resp=Mock(status=403), content=b'{"error": {"code": 403, "message": "Forbidden"}}'
        )

        mock_service.events.return_value.list.return_value.execute.side_effect = mock_error

        with patch("scheduler.calendar_integration.build", return_value=mock_service), patch(
            "scheduler.calendar_integration.InstalledAppFlow"
        ), patch("builtins.open", mock_open()), patch("pickle.dump"):

            manager = GoogleCalendarManager(credentials_path=mock_credentials_path)

            # Should propagate the error
            with pytest.raises(HttpError):
                manager.get_events()

    @responses.activate
    def test_rate_limiting_behavior(self, mock_credentials_path):
        """Test behavior under API rate limiting."""
        # Mock rate limit response
        responses.add(
            responses.GET,
            "https://www.googleapis.com/calendar/v3/calendars/primary/events",
            json={"error": {"code": 429, "message": "Rate limit exceeded"}},
            status=429,
        )

        # This test would need more sophisticated mocking to test retry behavior
        # For now, we ensure the manager can be instantiated
        with patch("scheduler.calendar_integration.build"), patch(
            "scheduler.calendar_integration.InstalledAppFlow"
        ), patch("builtins.open", mock_open()), patch("pickle.dump"):

            manager = GoogleCalendarManager(credentials_path=mock_credentials_path)
            assert manager is not None

    def test_data_transformation_consistency(self, mock_google_calendar_service):
        """Test that data transformations are consistent between operations."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            # Test datetime handling consistency
            event_data = {
                "summary": "Datetime Test",
                "start": {"dateTime": "2024-01-15T10:00:00-08:00"},
                "end": {"dateTime": "2024-01-15T11:00:00-08:00"},
            }

            created_event = manager.create_event(**event_data)

            # The transformation should maintain datetime format consistency
            assert "dateTime" in created_event["start"]
            assert "dateTime" in created_event["end"]

    @pytest.mark.performance
    def test_bulk_operations_performance(self, mock_google_calendar_service, benchmark):
        """Test performance of bulk calendar operations."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            manager = GoogleCalendarManager(credentials_path="mock.json")

            # Mock multiple events for bulk processing
            events_data = []
            for i in range(50):
                events_data.append(
                    {
                        "summary": f"Bulk Event {i}",
                        "start": {"dateTime": f"2024-01-15T{10 + i % 8}:00:00Z"},
                        "end": {"dateTime": f"2024-01-15T{11 + i % 8}:00:00Z"},
                    }
                )

            # Benchmark bulk event creation
            def bulk_create_events():
                created_events = []
                for event_data in events_data:
                    created_event = manager.create_event(**event_data)
                    created_events.append(created_event)
                return created_events

            result = benchmark(bulk_create_events)
            assert len(result) == 50

    def test_calendar_service_integration(self, mock_google_calendar_service):
        """Test complete integration workflow: authenticate -> query -> modify -> export."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch(
            "builtins.open", mock_open()
        ), patch(
            "pickle.dump"
        ):

            # Step 1: Initialize manager (authentication)
            manager = GoogleCalendarManager(credentials_path="mock.json")

            # Step 2: Get calendars
            calendars = manager.get_calendars()
            assert len(calendars) > 0

            # Step 3: Get events
            events = manager.get_events()
            assert isinstance(events, list)

            # Step 4: Create new event
            new_event = manager.create_event(
                summary="Integration Test Event",
                start={"dateTime": "2024-01-20T15:00:00Z"},
                end={"dateTime": "2024-01-20T16:00:00Z"},
            )
            assert new_event["id"] is not None

            # Step 5: Update the event
            updated_event = manager.update_event(
                "primary", new_event["id"], summary="Updated Integration Test Event"
            )
            assert updated_event is not None

            # All operations should have been called
            assert mock_google_calendar_service.calendarList.called
            assert mock_google_calendar_service.events.called

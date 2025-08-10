"""
Visual regression tests for chart generation and visualization components.

Tests verify:
- Chart generation consistency and quality
- Visual output format validation
- Color scheme and styling accuracy
- Interactive chart functionality
- Export format integrity
"""

import hashlib
import os
import tempfile
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch

import matplotlib.pyplot as plt
import numpy as np
import pytest
from PIL import Image, ImageChops

from scheduler.visualization import ScheduleVisualizer


@pytest.mark.visual
class TestScheduleVisualizationRegression:
    """Visual regression test suite for schedule visualization."""

    def setup_method(self):
        """Set up test fixtures."""
        # Use consistent matplotlib backend for reproducible plots
        plt.switch_backend("Agg")  # Non-interactive backend

        # Set consistent random seed for reproducible colors
        np.random.seed(42)

    def teardown_method(self):
        """Clean up after tests."""
        plt.close("all")  # Close all figures to free memory

    def test_daily_schedule_chart_visual_consistency(
        self, schedule_visualizer, sample_events, temp_directory
    ):
        """Test daily schedule chart visual consistency."""
        target_date = datetime(2024, 1, 15)

        # Generate chart
        fig = schedule_visualizer.plot_daily_schedule(
            sample_events, target_date, figsize=(12, 8), title="Visual Regression Test"
        )

        # Save chart
        output_path = os.path.join(temp_directory, "daily_schedule_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        # Verify file exists and has expected properties
        assert os.path.exists(output_path)

        # Load and verify image properties
        with Image.open(output_path) as img:
            assert img.format == "PNG"
            assert img.size[0] > 1000  # Width should be reasonable
            assert img.size[1] > 600  # Height should be reasonable

            # Check that image isn't empty (has non-white pixels)
            extrema = img.convert("L").getextrema()
            assert extrema[0] < extrema[1], "Image appears to be empty or solid color"

    def test_weekly_heatmap_visual_consistency(
        self, schedule_visualizer, sample_events, temp_directory
    ):
        """Test weekly heatmap visual consistency."""
        week_start = date(2024, 1, 15)

        # Generate heatmap
        fig = schedule_visualizer.plot_weekly_heatmap(sample_events, week_start)

        # Save chart
        output_path = os.path.join(temp_directory, "weekly_heatmap_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Verify heatmap properties
        with Image.open(output_path) as img:
            assert img.format == "PNG"

            # Heatmaps should have distinct color variations
            colors = img.getcolors(maxcolors=1000000)
            assert len(colors) > 10, "Heatmap should have multiple colors"

    def test_gantt_chart_visual_layout(self, schedule_visualizer, temp_directory):
        """Test Gantt chart visual layout and structure."""
        # Create sample tasks for visualization
        tasks = [
            {
                "name": "Phase 1: Planning",
                "start": date(2024, 1, 15),
                "end": date(2024, 1, 20),
                "dependencies": [],
                "resource": "Team A",
            },
            {
                "name": "Phase 2: Development",
                "start": date(2024, 1, 21),
                "end": date(2024, 2, 5),
                "dependencies": ["Phase 1: Planning"],
                "resource": "Team B",
            },
            {
                "name": "Phase 3: Testing",
                "start": date(2024, 2, 6),
                "end": date(2024, 2, 15),
                "dependencies": ["Phase 2: Development"],
                "resource": "Team C",
            },
        ]

        # Generate Gantt chart
        fig = schedule_visualizer.plot_gantt_chart(tasks, figsize=(14, 8), interactive=False)

        # Save chart
        output_path = os.path.join(temp_directory, "gantt_chart_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Verify Gantt chart structure
        with Image.open(output_path) as img:
            # Gantt charts should be wider than tall typically
            assert img.size[0] > img.size[1], "Gantt chart should be landscape orientation"

            # Should have sufficient resolution
            assert img.size[0] >= 1200, "Gantt chart width should be adequate"
            assert img.size[1] >= 600, "Gantt chart height should be adequate"

    def test_schedule_comparison_visual_accuracy(
        self, schedule_visualizer, sample_events, temp_directory
    ):
        """Test schedule comparison visual accuracy."""
        target_date = datetime(2024, 1, 15)

        # Create optimized version (shift some events)
        optimized_events = []
        for event in sample_events:
            optimized_event = event.copy()
            # Shift flexible events by 1 hour
            if event.get("is_flexible", False):
                start_dt = datetime.fromisoformat(event["start"]["dateTime"])
                end_dt = datetime.fromisoformat(event["end"]["dateTime"])
                optimized_event["start"]["dateTime"] = (start_dt + timedelta(hours=1)).isoformat()
                optimized_event["end"]["dateTime"] = (end_dt + timedelta(hours=1)).isoformat()
            optimized_events.append(optimized_event)

        # Generate comparison chart
        fig = schedule_visualizer.plot_schedule_optimization(
            sample_events, optimized_events, target_date
        )

        # Save chart
        output_path = os.path.join(temp_directory, "schedule_comparison_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Verify comparison chart has two side-by-side plots
        with Image.open(output_path) as img:
            # Comparison charts should be wider (side-by-side)
            aspect_ratio = img.size[0] / img.size[1]
            assert aspect_ratio > 1.5, "Comparison chart should have wide aspect ratio"

    def test_color_scheme_consistency(self, schedule_visualizer, temp_directory):
        """Test color scheme consistency across multiple charts."""
        # Generate multiple charts with same events
        events = [
            {
                "id": "1",
                "summary": "Meeting A",
                "start": {"dateTime": "2024-01-15T09:00:00"},
                "end": {"dateTime": "2024-01-15T10:00:00"},
                "event_type": "meeting",
            },
            {
                "id": "2",
                "summary": "Task B",
                "start": {"dateTime": "2024-01-15T11:00:00"},
                "end": {"dateTime": "2024-01-15T12:00:00"},
                "event_type": "task",
            },
        ]

        target_date = datetime(2024, 1, 15)

        # Generate first chart
        fig1 = schedule_visualizer.plot_daily_schedule(events, target_date, title="Chart 1")
        path1 = os.path.join(temp_directory, "color_test_1.png")
        fig1.savefig(path1, dpi=100, bbox_inches="tight")

        # Generate second chart with same events
        fig2 = schedule_visualizer.plot_daily_schedule(events, target_date, title="Chart 2")
        path2 = os.path.join(temp_directory, "color_test_2.png")
        fig2.savefig(path2, dpi=100, bbox_inches="tight")

        # Compare color consistency (should be very similar)
        with Image.open(path1) as img1, Image.open(path2) as img2:
            # Resize to same size if needed
            if img1.size != img2.size:
                img2 = img2.resize(img1.size)

            # Calculate difference
            diff = ImageChops.difference(img1, img2)

            # Most pixels should be the same (only title different)
            extrema = diff.convert("L").getextrema()
            # Allow for small differences due to title change
            assert extrema[1] < 100, "Charts should have consistent coloring"

    def test_chart_export_formats(self, schedule_visualizer, sample_events, temp_directory):
        """Test various chart export formats."""
        target_date = datetime(2024, 1, 15)
        fig = schedule_visualizer.plot_daily_schedule(sample_events, target_date)

        # Test different export formats
        formats_to_test = [("png", "PNG"), ("pdf", "PDF"), ("svg", "SVG")]

        for ext, expected_format in formats_to_test:
            output_path = os.path.join(temp_directory, f"export_test.{ext}")

            try:
                fig.savefig(output_path, format=ext, dpi=100, bbox_inches="tight")
                assert os.path.exists(output_path)

                # Verify file is not empty
                file_size = os.path.getsize(output_path)
                assert file_size > 1000, f"{ext} file should not be empty"

                # For PNG, verify it can be opened
                if ext == "png":
                    with Image.open(output_path) as img:
                        assert img.format == expected_format

            except Exception as e:
                pytest.fail(f"Failed to export {ext} format: {e}")

    def test_interactive_chart_generation(self, schedule_visualizer, temp_directory):
        """Test interactive chart generation (Plotly)."""
        tasks = [
            {
                "name": "Interactive Task 1",
                "start": date(2024, 1, 15),
                "end": date(2024, 1, 20),
                "resource": "Developer",
            },
            {
                "name": "Interactive Task 2",
                "start": date(2024, 1, 18),
                "end": date(2024, 1, 25),
                "resource": "Designer",
            },
        ]

        try:
            # Generate interactive Gantt chart
            plotly_fig = schedule_visualizer.plot_gantt_chart(tasks, interactive=True)

            # Export to HTML
            output_path = os.path.join(temp_directory, "interactive_gantt.html")
            plotly_fig.write_html(output_path)

            assert os.path.exists(output_path)

            # Verify HTML content
            with open(output_path, "r", encoding="utf-8") as f:
                html_content = f.read()

            assert "<html>" in html_content
            assert "plotly" in html_content.lower()
            assert "Interactive Task 1" in html_content
            assert "Interactive Task 2" in html_content

            # File should be reasonably sized
            file_size = os.path.getsize(output_path)
            assert file_size > 10000, "Interactive chart HTML should be substantial"

        except ImportError:
            pytest.skip("Plotly not available for interactive chart testing")

    def test_chart_scaling_and_resolution(self, schedule_visualizer, sample_events, temp_directory):
        """Test chart scaling at different resolutions."""
        target_date = datetime(2024, 1, 15)

        # Test different DPI settings
        dpi_settings = [72, 100, 150, 300]

        for dpi in dpi_settings:
            fig = schedule_visualizer.plot_daily_schedule(sample_events, target_date)
            output_path = os.path.join(temp_directory, f"resolution_test_{dpi}dpi.png")

            fig.savefig(output_path, dpi=dpi, bbox_inches="tight")

            assert os.path.exists(output_path)

            # Verify resolution scaling
            with Image.open(output_path) as img:
                # Higher DPI should result in larger images
                expected_min_width = 800 * (dpi / 100)
                assert img.size[0] >= expected_min_width * 0.8  # Allow some tolerance

            plt.close(fig)

    def test_empty_data_visualization(self, schedule_visualizer, temp_directory):
        """Test visualization behavior with empty datasets."""
        target_date = datetime(2024, 1, 15)

        # Test with empty events
        fig = schedule_visualizer.plot_daily_schedule([], target_date)
        output_path = os.path.join(temp_directory, "empty_schedule_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Should generate valid chart even with no data
        with Image.open(output_path) as img:
            assert img.format == "PNG"
            # Should have some content (axes, labels, "No events" message)
            assert img.size[0] > 100
            assert img.size[1] > 100

    def test_large_dataset_visualization(self, schedule_visualizer, temp_directory):
        """Test visualization performance and quality with large datasets."""
        # Generate large event dataset
        large_events = []
        base_time = datetime(2024, 1, 15, 8, 0, 0)

        for i in range(100):  # 100 events in one day
            start_time = base_time + timedelta(minutes=i * 8)  # Every 8 minutes
            end_time = start_time + timedelta(minutes=15)  # 15-minute events

            large_events.append(
                {
                    "id": str(i),
                    "summary": f"Event {i}",
                    "start": {"dateTime": start_time.isoformat()},
                    "end": {"dateTime": end_time.isoformat()},
                    "event_type": "task",
                }
            )

        target_date = datetime(2024, 1, 15)

        # Generate chart with large dataset
        fig = schedule_visualizer.plot_daily_schedule(
            large_events, target_date, figsize=(16, 20)  # Larger figure for many events
        )

        output_path = os.path.join(temp_directory, "large_dataset_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Should handle large datasets without errors
        with Image.open(output_path) as img:
            assert img.format == "PNG"
            # Large dataset should result in tall chart
            assert img.size[1] > 1500, "Chart should be tall to accommodate many events"

    def test_chart_accessibility_features(self, schedule_visualizer, sample_events, temp_directory):
        """Test chart accessibility features like color contrast."""
        target_date = datetime(2024, 1, 15)

        # Generate chart
        fig = schedule_visualizer.plot_daily_schedule(sample_events, target_date)
        output_path = os.path.join(temp_directory, "accessibility_test.png")
        fig.savefig(output_path, dpi=100, bbox_inches="tight")

        assert os.path.exists(output_path)

        # Test color accessibility (convert to grayscale and check contrast)
        with Image.open(output_path) as img:
            grayscale = img.convert("L")

            # Should have good contrast range in grayscale
            extrema = grayscale.getextrema()
            contrast_range = extrema[1] - extrema[0]

            # Good contrast should have wide range
            assert contrast_range > 100, "Chart should have good contrast for accessibility"

    def test_visual_regression_baseline_creation(
        self, schedule_visualizer, sample_events, temp_directory
    ):
        """Create baseline images for visual regression testing."""
        target_date = datetime(2024, 1, 15)

        # Create standard charts for baseline comparison
        test_cases = [
            (
                "daily_schedule_baseline",
                lambda: schedule_visualizer.plot_daily_schedule(sample_events, target_date),
            ),
            (
                "weekly_heatmap_baseline",
                lambda: schedule_visualizer.plot_weekly_heatmap(sample_events, target_date.date()),
            ),
        ]

        baselines = {}

        for test_name, chart_generator in test_cases:
            fig = chart_generator()
            output_path = os.path.join(temp_directory, f"{test_name}.png")
            fig.savefig(output_path, dpi=100, bbox_inches="tight")

            # Calculate hash for future comparison
            with open(output_path, "rb") as f:
                file_hash = hashlib.md5(f.read()).hexdigest()
                baselines[test_name] = file_hash

            plt.close(fig)

        # Store baseline information for future regression tests
        baseline_file = os.path.join(temp_directory, "visual_baselines.json")
        import json

        with open(baseline_file, "w") as f:
            json.dump(baselines, f, indent=2)

        assert os.path.exists(baseline_file)
        assert len(baselines) == len(test_cases)

    @pytest.mark.slow
    def test_animation_frame_consistency(self, schedule_visualizer, temp_directory):
        """Test consistency across animation frames (if supported)."""
        # Create events that change over time
        time_series_events = []
        base_date = datetime(2024, 1, 15)

        for day_offset in range(7):  # Week of events
            current_date = base_date + timedelta(days=day_offset)
            daily_events = [
                {
                    "id": f"daily-{day_offset}",
                    "summary": f"Daily Task {day_offset}",
                    "start": {"dateTime": current_date.replace(hour=9).isoformat()},
                    "end": {"dateTime": current_date.replace(hour=10).isoformat()},
                    "event_type": "task",
                }
            ]
            time_series_events.append((current_date, daily_events))

        # Generate frame for each day
        frame_paths = []
        for i, (date, events) in enumerate(time_series_events):
            fig = schedule_visualizer.plot_daily_schedule(events, date, title=f"Day {i+1}")
            frame_path = os.path.join(temp_directory, f"animation_frame_{i:02d}.png")
            fig.savefig(frame_path, dpi=100, bbox_inches="tight")
            frame_paths.append(frame_path)
            plt.close(fig)

        # Verify all frames were created
        assert len(frame_paths) == 7

        # Verify frame consistency (similar sizes and structure)
        frame_sizes = []
        for frame_path in frame_paths:
            with Image.open(frame_path) as img:
                frame_sizes.append(img.size)

        # All frames should have similar dimensions
        reference_size = frame_sizes[0]
        for size in frame_sizes[1:]:
            width_diff = abs(size[0] - reference_size[0])
            height_diff = abs(size[1] - reference_size[1])

            # Allow small differences due to text rendering
            assert width_diff < 50, "Animation frames should have consistent width"
            assert height_diff < 50, "Animation frames should have consistent height"

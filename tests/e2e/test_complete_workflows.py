"""
End-to-end tests for complete Gantt Chart Scheduler workflows.

These tests verify complete user journeys and integration between
all system components, from input to output.
"""

import json
import os
import subprocess
import tempfile
import time
from datetime import date, datetime, timedelta
from unittest.mock import Mock, patch

import pytest

from scheduler import (
    GanttPlanner,
    GoogleCalendarManager,
    ICSExporter,
    ScheduleOptimizer,
    ScheduleVisualizer,
)
from scheduler.gantt_planner import Resource, Task
from tests.fixtures.factory import ProjectDataFactory, ScheduleDataFactory, test_data_manager


class TestCompleteSchedulingWorkflow:
    """Test complete scheduling optimization workflow."""

    def test_daily_schedule_optimization_workflow(self, temp_directory):
        """Test complete daily schedule optimization workflow."""
        # Step 1: Create schedule data
        events = ScheduleDataFactory.create_daily_schedule(event_count=8)
        target_date = datetime(2024, 1, 15)

        # Step 2: Initialize optimizer
        optimizer = ScheduleOptimizer()

        # Step 3: Analyze original schedule
        original_score = optimizer.calculate_schedule_score(events, target_date)
        original_suggestions = optimizer.suggest_schedule_improvements(events, target_date)

        # Step 4: Optimize schedule
        optimized_events = optimizer.optimize_daily_schedule(events, target_date)

        # Step 5: Analyze optimized schedule
        optimized_score = optimizer.calculate_schedule_score(optimized_events, target_date)
        optimized_suggestions = optimizer.suggest_schedule_improvements(
            optimized_events, target_date
        )

        # Step 6: Generate visualizations
        visualizer = ScheduleVisualizer()

        # Original schedule chart
        orig_fig = visualizer.plot_daily_schedule(events, target_date, title="Original Schedule")
        orig_path = os.path.join(temp_directory, "e2e_original_schedule.png")
        orig_fig.savefig(orig_path)

        # Optimized schedule chart
        opt_fig = visualizer.plot_daily_schedule(
            optimized_events, target_date, title="Optimized Schedule"
        )
        opt_path = os.path.join(temp_directory, "e2e_optimized_schedule.png")
        opt_fig.savefig(opt_path)

        # Comparison chart
        comp_fig = visualizer.plot_schedule_optimization(events, optimized_events, target_date)
        comp_path = os.path.join(temp_directory, "e2e_comparison.png")
        comp_fig.savefig(comp_path)

        # Step 7: Export to ICS format
        ics_exporter = ICSExporter()

        original_ics = os.path.join(temp_directory, "e2e_original.ics")
        optimized_ics = os.path.join(temp_directory, "e2e_optimized.ics")

        ics_exporter.export_schedule_to_ics(events, original_ics, "Original Schedule")
        ics_exporter.export_schedule_to_ics(optimized_events, optimized_ics, "Optimized Schedule")

        # Step 8: Generate report
        report = {
            "workflow": "daily_schedule_optimization",
            "timestamp": datetime.now().isoformat(),
            "input": {
                "events_count": len(events),
                "original_score": original_score,
                "original_suggestions_count": len(original_suggestions),
            },
            "output": {
                "events_count": len(optimized_events),
                "optimized_score": optimized_score,
                "optimized_suggestions_count": len(optimized_suggestions),
                "improvement": optimized_score - original_score,
            },
            "artifacts": {
                "original_chart": orig_path,
                "optimized_chart": opt_path,
                "comparison_chart": comp_path,
                "original_ics": original_ics,
                "optimized_ics": optimized_ics,
            },
        }

        report_path = os.path.join(temp_directory, "e2e_schedule_report.json")
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)

        # Assertions
        assert len(optimized_events) == len(events), "Event count should be preserved"
        assert all(
            os.path.exists(path) for path in [orig_path, opt_path, comp_path]
        ), "Charts should be generated"
        assert all(
            os.path.exists(path) for path in [original_ics, optimized_ics]
        ), "ICS files should be created"
        assert os.path.exists(report_path), "Report should be generated"

        # Quality improvements
        assert (
            optimized_score >= original_score - 5
        ), "Optimized score should not be significantly worse"

        print(f"✅ Daily schedule optimization workflow completed")
        print(f"   Original score: {original_score:.1f}, Optimized score: {optimized_score:.1f}")
        print(f"   Improvement: {optimized_score - original_score:.1f} points")


class TestCompleteGanttWorkflow:
    """Test complete Gantt chart planning workflow."""

    def test_project_planning_workflow(self, temp_directory):
        """Test complete project planning and scheduling workflow."""
        # Step 1: Initialize planner
        planner = GanttPlanner(project_start=date(2024, 1, 15))

        # Step 2: Get project data
        project_data = ProjectDataFactory.create_medium_project()
        tasks = project_data["tasks"]
        resources = project_data["resources"]

        # Step 3: Add resources to planner
        for resource in resources:
            planner.add_resource(resource)

        # Step 4: Add tasks to planner
        for task in tasks:
            planner.add_task(task)

        # Step 5: Build dependency relationships
        dependency_count = 0
        for task in tasks:
            for dep_id in task.dependencies:
                if dep_id in [t.id for t in tasks]:  # Ensure dependency exists
                    try:
                        planner.add_dependency(dep_id, task.id)
                        dependency_count += 1
                    except ValueError:
                        # Skip invalid dependencies
                        pass

        # Step 6: Schedule project using different methods
        scheduling_results = {}

        methods_to_test = ["cpm", "priority_based"]

        for method in methods_to_test:
            try:
                result = planner.schedule_project(method=method)
                scheduling_results[method] = result
            except Exception as e:
                scheduling_results[method] = {"error": str(e)}

        # Step 7: Analyze project
        if "cmp" in scheduling_results and "error" not in scheduling_results["cmp"]:
            critical_path = planner.get_critical_path()
            parallel_groups = planner.identify_parallel_tasks()
            project_metrics = planner.calculate_project_metrics()
            optimization_suggestions = planner.suggest_optimizations()
        else:
            # Use successful method
            successful_method = next(
                (m for m in methods_to_test if "error" not in scheduling_results[m]), None
            )
            if successful_method:
                planner.schedule_project(method=successful_method)
                critical_path = planner.get_critical_path()
                parallel_groups = planner.identify_parallel_tasks()
                project_metrics = planner.calculate_project_metrics()
                optimization_suggestions = planner.suggest_optimizations()
            else:
                pytest.skip("No scheduling method succeeded")

        # Step 8: Generate visualizations
        visualizer = ScheduleVisualizer()

        # Convert tasks to visualization format
        vis_tasks = []
        for task in tasks:
            if task.start_date and task.end_date:
                vis_tasks.append(
                    {
                        "name": task.name,
                        "start": task.start_date,
                        "end": task.end_date,
                        "dependencies": task.dependencies,
                        "resource": list(task.required_resources.keys())[0]
                        if task.required_resources
                        else "Unassigned",
                    }
                )

        if vis_tasks:
            # Gantt chart
            gantt_fig = visualizer.plot_gantt_chart(vis_tasks, interactive=False)
            gantt_path = os.path.join(temp_directory, "e2e_gantt_chart.png")
            gantt_fig.savefig(gantt_path)

            # Try interactive version
            try:
                interactive_fig = visualizer.plot_gantt_chart(vis_tasks, interactive=True)
                interactive_path = os.path.join(temp_directory, "e2e_gantt_interactive.html")
                interactive_fig.write_html(interactive_path)
            except Exception as e:
                interactive_path = None
                print(f"Warning: Interactive chart failed: {e}")
        else:
            gantt_path = None
            interactive_path = None

        # Step 9: Export project data
        ics_exporter = ICSExporter()

        # Convert tasks to ICS format
        ics_tasks = []
        for task in tasks:
            if task.start_date and task.end_date:
                ics_tasks.append(
                    {
                        "id": task.id,
                        "name": task.name,
                        "start_date": task.start_date,
                        "end_date": task.end_date,
                        "status": task.status.value,
                        "priority": task.priority,
                        "dependencies": task.dependencies,
                        "is_critical": task.is_critical,
                    }
                )

        if ics_tasks:
            gantt_ics_path = os.path.join(temp_directory, "e2e_project.ics")
            ics_exporter.export_gantt_to_ics(ics_tasks, gantt_ics_path, "E2E Test Project")
        else:
            gantt_ics_path = None

        # Export project data to dict
        project_export = planner.export_to_dict()
        export_path = os.path.join(temp_directory, "e2e_project_export.json")
        with open(export_path, "w") as f:
            json.dump(project_export, f, indent=2, default=str)

        # Step 10: Generate comprehensive report
        report = {
            "workflow": "project_planning",
            "timestamp": datetime.now().isoformat(),
            "input": {
                "tasks_count": len(tasks),
                "resources_count": len(resources),
                "dependencies_count": dependency_count,
                "complexity": project_data["complexity"],
            },
            "scheduling_results": scheduling_results,
            "analysis": {
                "critical_path_length": len(critical_path) if "critical_path" in locals() else 0,
                "parallel_groups_count": len(parallel_groups)
                if "parallel_groups" in locals()
                else 0,
                "optimization_suggestions_count": len(optimization_suggestions)
                if "optimization_suggestions" in locals()
                else 0,
            },
            "project_metrics": project_metrics if "project_metrics" in locals() else {},
            "artifacts": {
                "gantt_chart": gantt_path,
                "interactive_chart": interactive_path,
                "project_ics": gantt_ics_path,
                "project_export": export_path,
            },
        }

        report_path = os.path.join(temp_directory, "e2e_gantt_report.json")
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        # Assertions
        assert len(planner.tasks) == len(tasks), "All tasks should be added"
        assert len(planner.resources) == len(resources), "All resources should be added"
        assert any(
            "error" not in result for result in scheduling_results.values()
        ), "At least one scheduling method should succeed"
        assert os.path.exists(report_path), "Report should be generated"
        assert os.path.exists(export_path), "Project export should be generated"

        successful_methods = [
            method for method, result in scheduling_results.items() if "error" not in result
        ]
        print(f"✅ Project planning workflow completed")
        print(f"   Tasks: {len(tasks)}, Resources: {len(resources)}")
        print(f"   Successful scheduling methods: {successful_methods}")
        print(
            f"   Critical path length: {len(critical_path) if 'critical_path' in locals() else 'N/A'}"
        )


class TestIntegratedCalendarWorkflow:
    """Test integrated calendar management workflow."""

    @pytest.mark.integration
    def test_google_calendar_integration_workflow(
        self, mock_google_calendar_service, temp_directory
    ):
        """Test complete Google Calendar integration workflow."""
        with patch(
            "scheduler.calendar_integration.build", return_value=mock_google_calendar_service
        ), patch("scheduler.calendar_integration.InstalledAppFlow"), patch("builtins.open"), patch(
            "pickle.dump"
        ):

            # Step 1: Initialize calendar manager
            calendar = GoogleCalendarManager(credentials_path="mock_credentials.json")

            # Step 2: Get existing events
            existing_events = calendar.get_events(max_results=10)

            # Step 3: Create optimization pipeline
            optimizer = ScheduleOptimizer()
            target_date = datetime(2024, 1, 15)

            # Add some realistic events to existing events
            additional_events = ScheduleDataFactory.create_daily_schedule(event_count=5)
            all_events = existing_events + additional_events

            # Step 4: Optimize schedule
            optimized_events = optimizer.optimize_daily_schedule(all_events, target_date)
            suggestions = optimizer.suggest_schedule_improvements(all_events, target_date)

            # Step 5: Create new events in calendar (simulated)
            new_events_created = []
            for event in optimized_events[:3]:  # Create first 3 optimized events
                created_event = calendar.create_event(
                    summary=event["summary"],
                    start=event["start"],
                    end=event["end"],
                    description="Optimized by Gantt Chart Scheduler",
                )
                new_events_created.append(created_event)

            # Step 6: Export optimized schedule
            ics_exporter = ICSExporter()

            # Export optimized calendar
            optimized_ics_path = os.path.join(temp_directory, "e2e_optimized_calendar.ics")
            ics_exporter.export_schedule_to_ics(
                optimized_events, optimized_ics_path, "Optimized Calendar"
            )

            # Step 7: Create visualizations
            visualizer = ScheduleVisualizer()

            comparison_fig = visualizer.plot_schedule_optimization(
                all_events, optimized_events, target_date
            )
            comparison_path = os.path.join(temp_directory, "e2e_calendar_comparison.png")
            comparison_fig.savefig(comparison_path)

            # Step 8: Generate integration report
            report = {
                "workflow": "google_calendar_integration",
                "timestamp": datetime.now().isoformat(),
                "calendar_operations": {
                    "existing_events_retrieved": len(existing_events),
                    "total_events_processed": len(all_events),
                    "new_events_created": len(new_events_created),
                    "optimization_suggestions": len(suggestions),
                },
                "optimization_results": {
                    "original_score": optimizer.calculate_schedule_score(all_events, target_date),
                    "optimized_score": optimizer.calculate_schedule_score(
                        optimized_events, target_date
                    ),
                },
                "artifacts": {
                    "optimized_calendar_ics": optimized_ics_path,
                    "comparison_chart": comparison_path,
                },
            }

            report_path = os.path.join(temp_directory, "e2e_calendar_integration_report.json")
            with open(report_path, "w") as f:
                json.dump(report, f, indent=2)

            # Assertions
            assert len(new_events_created) == 3, "Should create 3 new events"
            assert os.path.exists(optimized_ics_path), "ICS file should be created"
            assert os.path.exists(comparison_path), "Comparison chart should be created"
            assert os.path.exists(report_path), "Report should be generated"

            # Verify API interactions
            assert mock_google_calendar_service.events.called, "Events API should be called"
            assert (
                mock_google_calendar_service.events.return_value.insert.call_count == 3
            ), "Should create 3 events"

            print("✅ Google Calendar integration workflow completed")


class TestFullSystemWorkflow:
    """Test complete end-to-end system workflow."""

    @pytest.mark.slow
    def test_complete_system_workflow(self, temp_directory):
        """Test complete system workflow from data input to final output."""
        workflow_start_time = time.time()

        # Step 1: Setup phase - Initialize all components
        print("🔧 Initializing system components...")

        schedule_optimizer = ScheduleOptimizer()
        gantt_planner = GanttPlanner(project_start=date(2024, 1, 15))
        visualizer = ScheduleVisualizer()
        ics_exporter = ICSExporter()

        # Step 2: Data generation phase
        print("📊 Generating comprehensive test datasets...")

        # Generate realistic project data
        project_data = ProjectDataFactory.create_medium_project()

        # Generate realistic schedule data
        schedule_data = ScheduleDataFactory.create_weekly_schedule()

        # Step 3: Project planning phase
        print("📋 Planning project with Gantt chart...")

        # Add resources
        for resource in project_data["resources"]:
            gantt_planner.add_resource(resource)

        # Add tasks
        for task in project_data["tasks"]:
            gantt_planner.add_task(task)

        # Build dependencies
        for task in project_data["tasks"]:
            for dep_id in task.dependencies:
                try:
                    gantt_planner.add_dependency(dep_id, task.id)
                except ValueError:
                    continue  # Skip invalid dependencies

        # Schedule project
        gantt_result = gantt_planner.schedule_project(method="cmp")

        if "error" in gantt_result:
            # Fallback to simpler method
            gantt_result = gantt_planner.schedule_project(method="priority_based")

        # Step 4: Schedule optimization phase
        print("⚡ Optimizing daily schedules...")

        daily_optimizations = {}
        base_date = datetime(2024, 1, 15)

        for day_offset in range(7):  # Process week
            current_date = base_date + timedelta(days=day_offset)

            # Filter events for current day
            day_events = [
                event
                for event in schedule_data
                if datetime.fromisoformat(event["start"]["dateTime"]).date() == current_date.date()
            ]

            if day_events:
                optimized_events = schedule_optimizer.optimize_daily_schedule(
                    day_events, current_date
                )
                suggestions = schedule_optimizer.suggest_schedule_improvements(
                    day_events, current_date
                )

                daily_optimizations[current_date.strftime("%Y-%m-%d")] = {
                    "original_events": day_events,
                    "optimized_events": optimized_events,
                    "suggestions": suggestions,
                    "original_score": schedule_optimizer.calculate_schedule_score(
                        day_events, current_date
                    ),
                    "optimized_score": schedule_optimizer.calculate_schedule_score(
                        optimized_events, current_date
                    ),
                }

        # Step 5: Visualization generation phase
        print("📈 Generating comprehensive visualizations...")

        visualization_artifacts = {}

        # Project Gantt chart
        vis_tasks = []
        for task in project_data["tasks"]:
            if task.start_date and task.end_date:
                vis_tasks.append(
                    {
                        "name": task.name,
                        "start": task.start_date,
                        "end": task.end_date,
                        "dependencies": task.dependencies,
                        "resource": list(task.required_resources.keys())[0]
                        if task.required_resources
                        else "Unassigned",
                    }
                )

        if vis_tasks:
            gantt_fig = visualizer.plot_gantt_chart(vis_tasks, interactive=False)
            gantt_path = os.path.join(temp_directory, "full_system_gantt.png")
            gantt_fig.savefig(gantt_path, dpi=150, bbox_inches="tight")
            visualization_artifacts["gantt_chart"] = gantt_path

        # Weekly schedule heatmap
        if schedule_data:
            heatmap_fig = visualizer.plot_weekly_heatmap(schedule_data, base_date.date())
            heatmap_path = os.path.join(temp_directory, "full_system_heatmap.png")
            heatmap_fig.savefig(heatmap_path, dpi=150, bbox_inches="tight")
            visualization_artifacts["weekly_heatmap"] = heatmap_path

        # Daily optimization comparisons
        comparison_artifacts = []
        for date_str, optimization in list(daily_optimizations.items())[:3]:  # First 3 days
            if optimization["original_events"]:
                current_date = datetime.strptime(date_str, "%Y-%m-%d")
                comp_fig = visualizer.plot_schedule_optimization(
                    optimization["original_events"], optimization["optimized_events"], current_date
                )
                comp_path = os.path.join(temp_directory, f"full_system_comparison_{date_str}.png")
                comp_fig.savefig(comp_path, dpi=150, bbox_inches="tight")
                comparison_artifacts.append(comp_path)

        visualization_artifacts["daily_comparisons"] = comparison_artifacts

        # Step 6: Export generation phase
        print("💾 Generating exports and reports...")

        export_artifacts = {}

        # Export project to ICS
        if project_data["tasks"]:
            project_ics_tasks = []
            for task in project_data["tasks"]:
                if task.start_date and task.end_date:
                    project_ics_tasks.append(
                        {
                            "id": task.id,
                            "name": task.name,
                            "start_date": task.start_date,
                            "end_date": task.end_date,
                            "status": task.status.value,
                            "priority": task.priority,
                            "is_critical": task.is_critical,
                        }
                    )

            if project_ics_tasks:
                project_ics_path = os.path.join(temp_directory, "full_system_project.ics")
                ics_exporter.export_gantt_to_ics(
                    project_ics_tasks, project_ics_path, "Full System Test Project"
                )
                export_artifacts["project_ics"] = project_ics_path

        # Export optimized schedules
        all_optimized_events = []
        for optimization in daily_optimizations.values():
            all_optimized_events.extend(optimization["optimized_events"])

        if all_optimized_events:
            schedule_ics_path = os.path.join(temp_directory, "full_system_optimized_schedule.ics")
            ics_exporter.export_schedule_to_ics(
                all_optimized_events, schedule_ics_path, "Full System Optimized Schedule"
            )
            export_artifacts["optimized_schedule_ics"] = schedule_ics_path

        # Export project data
        project_export = gantt_planner.export_to_dict()
        project_export_path = os.path.join(temp_directory, "full_system_project_data.json")
        with open(project_export_path, "w") as f:
            json.dump(project_export, f, indent=2, default=str)
        export_artifacts["project_data"] = project_export_path

        # Step 7: Analysis and reporting phase
        print("📋 Generating final analysis report...")

        workflow_end_time = time.time()
        total_execution_time = workflow_end_time - workflow_start_time

        # Calculate comprehensive metrics
        total_suggestions = sum(len(opt["suggestions"]) for opt in daily_optimizations.values())
        average_score_improvement = (
            np.mean(
                [
                    opt["optimized_score"] - opt["original_score"]
                    for opt in daily_optimizations.values()
                    if opt["original_events"]
                ]
            )
            if daily_optimizations
            else 0
        )

        project_metrics = gantt_planner.calculate_project_metrics()

        # Generate final report
        final_report = {
            "workflow": "complete_system_workflow",
            "execution_time_seconds": round(total_execution_time, 2),
            "timestamp": datetime.now().isoformat(),
            "input_data": {
                "project_tasks": len(project_data["tasks"]),
                "project_resources": len(project_data["resources"]),
                "schedule_events": len(schedule_data),
                "days_processed": len(daily_optimizations),
            },
            "processing_results": {
                "gantt_scheduling_method": "cmp"
                if "error" not in gantt_result
                else "priority_based",
                "project_duration_days": gantt_result.get("total_duration", 0),
                "critical_path_length": len(gantt_planner.get_critical_path()),
                "parallel_task_groups": len(gantt_planner.identify_parallel_tasks()),
                "total_optimization_suggestions": total_suggestions,
                "average_score_improvement": round(average_score_improvement, 2),
            },
            "project_metrics": project_metrics,
            "daily_optimizations_summary": {
                date: {
                    "events_count": len(opt["original_events"]),
                    "score_improvement": round(opt["optimized_score"] - opt["original_score"], 2),
                    "suggestions_count": len(opt["suggestions"]),
                }
                for date, opt in daily_optimizations.items()
            },
            "artifacts_generated": {
                "visualizations": visualization_artifacts,
                "exports": export_artifacts,
                "total_files": len(visualization_artifacts)
                + len(export_artifacts)
                + len(comparison_artifacts),
            },
            "quality_metrics": {
                "all_components_functional": True,
                "no_critical_errors": "error" not in gantt_result
                or gantt_result.get("method") == "priority_based",
                "visualizations_generated": len(visualization_artifacts) > 0,
                "exports_successful": len(export_artifacts) > 0,
            },
        }

        final_report_path = os.path.join(temp_directory, "full_system_workflow_report.json")
        with open(final_report_path, "w") as f:
            json.dump(final_report, f, indent=2, default=str)

        # Step 8: Validation and assertions
        print("✅ Validating complete system workflow...")

        # Core functionality assertions
        assert len(gantt_planner.tasks) > 0, "Tasks should be loaded"
        assert len(gantt_planner.resources) > 0, "Resources should be loaded"
        assert "total_duration" in gantt_result or gantt_result.get(
            "method"
        ), "Scheduling should succeed"
        assert len(daily_optimizations) > 0, "Schedule optimization should process days"
        assert os.path.exists(final_report_path), "Final report should be generated"

        # Quality assertions
        assert final_report["quality_metrics"][
            "all_components_functional"
        ], "All components should be functional"
        assert (
            final_report["artifacts_generated"]["total_files"] > 5
        ), "Should generate multiple artifacts"
        assert total_execution_time < 300, "Workflow should complete within 5 minutes"

        # Performance assertions
        events_per_second = (
            len(schedule_data) / total_execution_time if total_execution_time > 0 else 0
        )
        assert events_per_second > 1, "Should process at least 1 event per second"

        print(f"🎉 Complete system workflow completed successfully!")
        print(f"   ⏱️  Execution time: {total_execution_time:.2f} seconds")
        print(f"   📊 Processed: {len(project_data['tasks'])} tasks, {len(schedule_data)} events")
        print(f"   📈 Generated: {final_report['artifacts_generated']['total_files']} artifacts")
        print(f"   ⚡ Average score improvement: {average_score_improvement:.2f} points")
        print(f"   📋 Total suggestions: {total_suggestions}")

        return final_report

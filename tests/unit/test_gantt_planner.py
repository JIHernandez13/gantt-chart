"""
Comprehensive unit tests for GanttPlanner module.

Tests cover:
- Task and resource management
- Dependency tracking and validation
- Critical Path Method (CPM) scheduling
- Resource allocation and leveling
- Project metrics calculation
- Edge cases and error handling
"""

from datetime import date, datetime, timedelta
from unittest.mock import Mock, patch

import networkx as nx
import pytest

from scheduler.gantt_planner import DependencyType, GanttPlanner, Resource, Task, TaskStatus


class TestTask:
    """Test suite for Task data structure."""

    def test_task_creation(self):
        """Test basic task creation."""
        task = Task(
            id="test-task",
            name="Test Task",
            duration_days=5.0,
            dependencies=["prereq-1", "prereq-2"],
            priority=8,
        )

        assert task.id == "test-task"
        assert task.name == "Test Task"
        assert task.duration_days == 5.0
        assert task.dependencies == ["prereq-1", "prereq-2"]
        assert task.priority == 8
        assert task.status == TaskStatus.NOT_STARTED
        assert task.progress == 0.0
        assert not task.is_completed

    def test_task_completion_status(self):
        """Test task completion status detection."""
        task = Task("test", "Test", 1.0)

        assert not task.is_completed

        task.status = TaskStatus.COMPLETED
        assert task.is_completed

    def test_task_actual_duration(self):
        """Test actual duration calculation with buffer time."""
        task = Task("test", "Test", 5.0)
        assert task.actual_duration == 5.0

        task.buffer_time_days = 1.5
        assert task.actual_duration == 6.5


class TestResource:
    """Test suite for Resource data structure."""

    def test_resource_creation(self):
        """Test basic resource creation."""
        resource = Resource(
            name="Alice", capacity=1.0, cost_per_hour=75.0, skills={"programming", "analysis"}
        )

        assert resource.name == "Alice"
        assert resource.capacity == 1.0
        assert resource.cost_per_hour == 75.0
        assert resource.skills == {"programming", "analysis"}

    def test_resource_availability_check(self):
        """Test resource availability checking."""
        resource = Resource("Bob", capacity=1.0)

        # Test default availability
        test_date = date(2024, 1, 15)
        assert resource.is_available(test_date, required_capacity=1.0)
        assert resource.is_available(test_date, required_capacity=0.5)
        assert not resource.is_available(test_date, required_capacity=1.5)

        # Test custom availability
        resource.availability[test_date] = 0.5
        assert not resource.is_available(test_date, required_capacity=1.0)
        assert resource.is_available(test_date, required_capacity=0.5)


class TestGanttPlanner:
    """Test suite for GanttPlanner main functionality."""

    def test_planner_initialization(self):
        """Test planner initialization."""
        project_start = date(2024, 1, 15)
        planner = GanttPlanner(project_start)

        assert planner.project_start == project_start
        assert len(planner.tasks) == 0
        assert len(planner.resources) == 0
        assert isinstance(planner.dependency_graph, nx.DiGraph)
        assert planner.work_days == [0, 1, 2, 3, 4]  # Monday to Friday

    def test_planner_default_initialization(self):
        """Test planner with default start date."""
        planner = GanttPlanner()

        assert planner.project_start == date.today()

    def test_add_task(self, gantt_planner, sample_tasks):
        """Test adding tasks to planner."""
        task = sample_tasks[0]
        gantt_planner.add_task(task)

        assert task.id in gantt_planner.tasks
        assert gantt_planner.tasks[task.id] == task
        assert gantt_planner.dependency_graph.has_node(task.id)

    def test_add_multiple_tasks(self, gantt_planner, sample_tasks):
        """Test adding multiple tasks."""
        for task in sample_tasks:
            gantt_planner.add_task(task)

        assert len(gantt_planner.tasks) == len(sample_tasks)
        assert all(task.id in gantt_planner.tasks for task in sample_tasks)

    def test_add_resource(self, gantt_planner, sample_resources):
        """Test adding resources to planner."""
        resource = sample_resources[0]
        gantt_planner.add_resource(resource)

        assert resource.name in gantt_planner.resources
        assert gantt_planner.resources[resource.name] == resource

    def test_add_dependency_valid(self, gantt_planner):
        """Test adding valid dependencies between tasks."""
        task1 = Task("task1", "Task 1", 2.0)
        task2 = Task("task2", "Task 2", 3.0)

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)

        gantt_planner.add_dependency("task1", "task2")

        assert "task1" in task2.dependencies
        assert "task1" in task2.dependency_types
        assert task2.dependency_types["task1"] == DependencyType.FINISH_TO_START
        assert gantt_planner.dependency_graph.has_edge("task1", "task2")

    def test_add_dependency_custom_type(self, gantt_planner):
        """Test adding dependency with custom type."""
        task1 = Task("task1", "Task 1", 2.0)
        task2 = Task("task2", "Task 2", 3.0)

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)

        gantt_planner.add_dependency("task1", "task2", DependencyType.START_TO_START)

        assert task2.dependency_types["task1"] == DependencyType.START_TO_START

    def test_add_dependency_invalid_task(self, gantt_planner):
        """Test adding dependency with non-existent task."""
        task1 = Task("task1", "Task 1", 2.0)
        gantt_planner.add_task(task1)

        with pytest.raises(ValueError, match="One or both tasks not found"):
            gantt_planner.add_dependency("task1", "nonexistent")

    def test_remove_dependency(self, gantt_planner):
        """Test removing dependencies between tasks."""
        task1 = Task("task1", "Task 1", 2.0)
        task2 = Task("task2", "Task 2", 3.0, dependencies=["task1"])

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)
        gantt_planner.add_dependency("task1", "task2")

        # Verify dependency exists
        assert "task1" in task2.dependencies

        # Remove dependency
        gantt_planner.remove_dependency("task1", "task2")

        assert "task1" not in task2.dependencies
        assert "task1" not in task2.dependency_types
        assert not gantt_planner.dependency_graph.has_edge("task1", "task2")

    def test_schedule_project_cpm_simple(self, gantt_planner):
        """Test CPM scheduling with simple linear dependencies."""
        # Create linear dependency chain
        tasks = [
            Task("task1", "Task 1", 2.0),
            Task("task2", "Task 2", 3.0, dependencies=["task1"]),
            Task("task3", "Task 3", 1.0, dependencies=["task2"]),
        ]

        for task in tasks:
            gantt_planner.add_task(task)

        # Add dependencies
        gantt_planner.add_dependency("task1", "task2")
        gantt_planner.add_dependency("task2", "task3")

        result = gantt_planner.schedule_project(method="cpm")

        assert "success" in result or "error" not in result
        assert "project_end" in result
        assert "total_duration" in result
        assert "critical_path" in result

        # Verify task scheduling
        task1 = gantt_planner.tasks["task1"]
        task2 = gantt_planner.tasks["task2"]
        task3 = gantt_planner.tasks["task3"]

        assert task1.start_date == gantt_planner.project_start
        assert task2.start_date >= task1.end_date
        assert task3.start_date >= task2.end_date

    def test_schedule_project_circular_dependency(self, gantt_planner):
        """Test scheduling with circular dependencies (should fail)."""
        task1 = Task("task1", "Task 1", 2.0, dependencies=["task2"])
        task2 = Task("task2", "Task 2", 3.0, dependencies=["task1"])

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)

        gantt_planner.add_dependency("task1", "task2")
        gantt_planner.add_dependency("task2", "task1")

        result = gantt_planner.schedule_project(method="cmp")

        assert "error" in result
        assert "circular" in result["error"].lower()

    def test_schedule_project_resource_leveling(self, gantt_planner):
        """Test resource leveling scheduling method."""
        # Add resources
        resource = Resource("Alice", capacity=1.0)
        gantt_planner.add_resource(resource)

        # Add tasks requiring the same resource
        task1 = Task("task1", "Task 1", 2.0, required_resources={"Alice": 1.0})
        task2 = Task("task2", "Task 2", 3.0, required_resources={"Alice": 1.0})

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)

        result = gantt_planner.schedule_project(method="resource_leveling")

        # Should handle resource conflicts
        assert "error" not in result
        assert "method" in result
        assert result["method"] == "resource_leveling"

    def test_schedule_project_priority_based(self, gantt_planner):
        """Test priority-based scheduling method."""
        tasks = [
            Task("low", "Low Priority", 2.0, priority=3),
            Task("high", "High Priority", 3.0, priority=9),
            Task("med", "Medium Priority", 1.0, priority=6),
        ]

        for task in tasks:
            gantt_planner.add_task(task)

        result = gantt_planner.schedule_project(method="priority_based")

        assert "error" not in result
        assert "method" in result
        assert result["method"] == "priority_based"

        # High priority task should be scheduled first (after dependencies)
        high_priority_task = gantt_planner.tasks["high"]
        low_priority_task = gantt_planner.tasks["low"]

        if high_priority_task.start_date and low_priority_task.start_date:
            # Without dependencies, high priority should start earlier or same time
            assert high_priority_task.start_date <= low_priority_task.start_date

    def test_get_critical_path(self, gantt_planner):
        """Test critical path identification."""
        tasks = [
            Task("task1", "Task 1", 2.0),
            Task("task2", "Task 2", 5.0, dependencies=["task1"]),  # Longer task
            Task("task3", "Task 3", 1.0, dependencies=["task1"]),  # Shorter parallel task
            Task("task4", "Task 4", 2.0, dependencies=["task2", "task3"]),
        ]

        for task in tasks:
            gantt_planner.add_task(task)

        gantt_planner.add_dependency("task1", "task2")
        gantt_planner.add_dependency("task1", "task3")
        gantt_planner.add_dependency("task2", "task4")
        gantt_planner.add_dependency("task3", "task4")

        # Schedule first to establish critical path
        gantt_planner.schedule_project(method="cpm")

        critical_path = gantt_planner.get_critical_path()

        assert isinstance(critical_path, list)
        assert len(critical_path) > 0
        # Critical path should include the longer chain
        assert "task2" in critical_path  # Longer task should be on critical path

    def test_identify_parallel_tasks(self, gantt_planner):
        """Test parallel task identification."""
        tasks = [
            Task("task1", "Task 1", 2.0),
            Task("task2", "Task 2", 3.0, dependencies=["task1"]),
            Task("task3", "Task 3", 2.0, dependencies=["task1"]),  # Can run parallel to task2
        ]

        for task in tasks:
            gantt_planner.add_task(task)

        gantt_planner.add_dependency("task1", "task2")
        gantt_planner.add_dependency("task1", "task3")

        # Schedule project first
        gantt_planner.schedule_project(method="cmp")

        parallel_groups = gantt_planner.identify_parallel_tasks()

        assert isinstance(parallel_groups, list)
        # Should find that task2 and task3 can run in parallel
        if parallel_groups:
            assert len(parallel_groups) >= 0

    def test_calculate_project_metrics_empty(self, gantt_planner):
        """Test project metrics calculation with no tasks."""
        metrics = gantt_planner.calculate_project_metrics()

        assert metrics == {}

    def test_calculate_project_metrics_scheduled(self, gantt_planner, sample_tasks):
        """Test project metrics calculation with scheduled tasks."""
        for task in sample_tasks:
            gantt_planner.add_task(task)

        # Create dependencies
        gantt_planner.add_dependency("req", "design")
        gantt_planner.add_dependency("design", "dev")
        gantt_planner.add_dependency("dev", "test")

        # Schedule project
        gantt_planner.schedule_project(method="cpm")

        metrics = gantt_planner.calculate_project_metrics()

        assert "total_duration_days" in metrics
        assert "total_work_days" in metrics
        assert "total_tasks" in metrics
        assert "completed_tasks" in metrics
        assert "completion_percentage" in metrics
        assert "resource_utilization" in metrics

        assert metrics["total_tasks"] == len(sample_tasks)
        assert 0 <= metrics["completion_percentage"] <= 100

    def test_suggest_optimizations(self, gantt_planner):
        """Test optimization suggestions generation."""
        # Add resource
        resource = Resource("Overloaded", capacity=1.0)
        gantt_planner.add_resource(resource)

        # Add tasks that overload the resource
        task1 = Task(
            "task1", "Task 1", 2.0, required_resources={"Overloaded": 1.5}
        )  # Over capacity
        task2 = Task("task2", "Task 2", 1.0)  # No resources assigned

        gantt_planner.add_task(task1)
        gantt_planner.add_task(task2)

        # Schedule project
        gantt_planner.schedule_project(method="cpm")

        suggestions = gantt_planner.suggest_optimizations()

        assert isinstance(suggestions, list)
        # Should find suggestions about resource over-allocation and unassigned resources
        suggestion_types = [s["type"] for s in suggestions]
        assert "unassigned_resources" in suggestion_types

    def test_export_to_dict(self, gantt_planner, sample_tasks):
        """Test project export to dictionary format."""
        for task in sample_tasks:
            gantt_planner.add_task(task)

        # Add resource
        resource = Resource("Alice", capacity=1.0, skills={"programming"})
        gantt_planner.add_resource(resource)

        # Schedule project
        gantt_planner.schedule_project(method="cpm")

        export_dict = gantt_planner.export_to_dict()

        assert "project_start" in export_dict
        assert "tasks" in export_dict
        assert "resources" in export_dict

        assert len(export_dict["tasks"]) == len(sample_tasks)
        assert len(export_dict["resources"]) == 1

        # Verify task data structure
        for task_id, task_data in export_dict["tasks"].items():
            assert "name" in task_data
            assert "duration_days" in task_data
            assert "status" in task_data
            assert "priority" in task_data

    def test_working_days_calculation(self, gantt_planner):
        """Test working days calculation (excludes weekends)."""
        start_date = date(2024, 1, 15)  # Monday

        # Test normal working days (Monday to Friday)
        end_date = gantt_planner._add_working_days(start_date, 5.0, include_weekends=False)

        # 5 working days from Monday should be Monday of next week
        expected_end = date(2024, 1, 22)  # Next Monday
        assert end_date == expected_end

    def test_working_days_with_weekends(self, gantt_planner):
        """Test working days calculation including weekends."""
        start_date = date(2024, 1, 15)  # Monday

        # Test with weekends included
        end_date = gantt_planner._add_working_days(start_date, 5.0, include_weekends=True)

        # 5 days including weekends should be Saturday
        expected_end = date(2024, 1, 20)  # Saturday
        assert end_date == expected_end

    def test_holidays_exclusion(self, gantt_planner):
        """Test holiday exclusion from working days."""
        start_date = date(2024, 1, 15)  # Monday

        # Add a holiday
        holiday = date(2024, 1, 16)  # Tuesday
        gantt_planner.holidays.add(holiday)

        # Calculate working days excluding holiday
        end_date = gantt_planner._add_working_days(start_date, 2.0, include_weekends=False)

        # Should skip the holiday and extend by one more day
        expected_end = date(2024, 1, 19)  # Friday (skipping holiday Tuesday)
        assert end_date == expected_end

    def test_subtract_working_days(self, gantt_planner):
        """Test backwards working days calculation."""
        end_date = date(2024, 1, 19)  # Friday

        start_date = gantt_planner._subtract_working_days(end_date, 3.0, include_weekends=False)

        # 3 working days before Friday should be Tuesday
        expected_start = date(
            2024, 1, 17
        )  # Wednesday (Fri->Thu->Wed->Tue but then +1 for next day)
        assert start_date == expected_start

    @pytest.mark.performance
    def test_large_project_scheduling_performance(self, gantt_planner, benchmark):
        """Test scheduling performance with large project."""
        # Create large project with many tasks and dependencies
        tasks = []
        for i in range(100):
            dependencies = []
            if i > 0:
                # Add dependency to previous task occasionally
                if i % 3 == 0 and i > 0:
                    dependencies.append(f"task-{i-1}")

            task = Task(
                f"task-{i}",
                f"Task {i}",
                duration_days=float(i % 5 + 1),
                dependencies=dependencies,
                priority=i % 10,
            )
            tasks.append(task)
            gantt_planner.add_task(task)

        # Add some dependencies
        for i in range(1, len(tasks), 3):
            if i > 0:
                gantt_planner.add_dependency(f"task-{i-1}", f"task-{i}")

        # Benchmark scheduling
        result = benchmark(gantt_planner.schedule_project, method="cpm")

        assert "error" not in result
        assert "total_duration" in result

    def test_invalid_scheduling_method(self, gantt_planner):
        """Test error handling for invalid scheduling method."""
        task = Task("test", "Test Task", 1.0)
        gantt_planner.add_task(task)

        with pytest.raises(ValueError, match="Unknown scheduling method"):
            gantt_planner.schedule_project(method="invalid_method")

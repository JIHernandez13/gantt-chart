"""
Performance tests for schedule optimization algorithms.

Tests verify:
- Algorithm scalability with large event sets
- Critical Path Method (CPM) performance
- Resource leveling algorithm efficiency
- Memory usage optimization
- Concurrent processing capabilities
"""

import os
import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List

import numpy as np
import psutil
import pytest
from memory_profiler import profile

from scheduler.gantt_planner import GanttPlanner, Resource, Task
from scheduler.schedule_optimizer import EventType, Priority, ScheduleOptimizer, TimeBlock


@pytest.mark.performance
class TestScheduleOptimizationPerformance:
    """Performance test suite for schedule optimization algorithms."""

    def test_small_dataset_baseline(self, schedule_optimizer, benchmark):
        """Establish baseline performance with small dataset."""
        events = self._generate_test_events(10)
        target_date = datetime(2024, 1, 15)

        result = benchmark(schedule_optimizer.optimize_daily_schedule, events, target_date)

        assert len(result) == 10
        # Baseline should complete very quickly
        assert benchmark.stats["mean"] < 0.1  # Less than 100ms

    def test_medium_dataset_scalability(self, schedule_optimizer, benchmark):
        """Test performance scaling with medium dataset."""
        events = self._generate_test_events(100)
        target_date = datetime(2024, 1, 15)

        result = benchmark(schedule_optimizer.optimize_daily_schedule, events, target_date)

        assert len(result) == 100
        # Should scale reasonably well
        assert benchmark.stats["mean"] < 1.0  # Less than 1 second

    def test_large_dataset_performance(self, schedule_optimizer, benchmark):
        """Test performance with large dataset."""
        events = self._generate_test_events(1000)
        target_date = datetime(2024, 1, 15)

        # Custom benchmark configuration for large dataset
        result = benchmark.pedantic(
            schedule_optimizer.optimize_daily_schedule,
            args=(events, target_date),
            iterations=3,  # Fewer iterations for large dataset
            rounds=1,
        )

        assert len(result) == 1000
        # Should complete within reasonable time
        assert benchmark.stats["mean"] < 10.0  # Less than 10 seconds

    def test_memory_usage_optimization(self, schedule_optimizer):
        """Test memory usage during optimization with large datasets."""
        process = psutil.Process(os.getpid())

        # Measure baseline memory
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Generate large dataset
        events = self._generate_test_events(5000)
        target_date = datetime(2024, 1, 15)

        # Measure memory before optimization
        pre_optimization_memory = process.memory_info().rss / 1024 / 1024

        # Run optimization
        result = schedule_optimizer.optimize_daily_schedule(events, target_date)

        # Measure memory after optimization
        post_optimization_memory = process.memory_info().rss / 1024 / 1024

        # Verify results
        assert len(result) == 5000

        # Memory usage should be reasonable (less than 500MB increase)
        memory_increase = post_optimization_memory - baseline_memory
        assert memory_increase < 500, f"Memory usage increased by {memory_increase:.2f} MB"

        print(
            f"Memory usage: Baseline: {baseline_memory:.2f}MB, "
            f"Peak: {post_optimization_memory:.2f}MB, "
            f"Increase: {memory_increase:.2f}MB"
        )

    def test_concurrent_optimization_performance(self, benchmark):
        """Test performance of concurrent optimization operations."""
        import concurrent.futures

        def optimize_batch(batch_id: int) -> List[Dict[str, Any]]:
            optimizer = ScheduleOptimizer()
            events = self._generate_test_events(100, offset_hours=batch_id * 24)
            target_date = datetime(2024, 1, 15 + batch_id)
            return optimizer.optimize_daily_schedule(events, target_date)

        def run_concurrent_optimization():
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                futures = [executor.submit(optimize_batch, i) for i in range(4)]
                results = [future.result() for future in concurrent.futures.as_completed(futures)]
            return results

        results = benchmark(run_concurrent_optimization)

        assert len(results) == 4
        assert all(len(result) == 100 for result in results)

    def test_suggestion_algorithm_performance(self, schedule_optimizer, benchmark):
        """Test performance of schedule improvement suggestion algorithm."""
        # Create problematic schedule for comprehensive suggestions
        events = []
        base_time = datetime(2024, 1, 15, 8, 0, 0)

        # Create overloaded schedule with various issues
        for i in range(500):
            events.append(
                {
                    "id": str(i),
                    "summary": f"Event {i}",
                    "start": {"dateTime": (base_time + timedelta(minutes=i * 15)).isoformat()},
                    "end": {"dateTime": (base_time + timedelta(minutes=i * 15 + 60)).isoformat()},
                    "event_type": "meeting" if i % 3 == 0 else "task",
                    "priority": (i % 4) + 1,
                    "is_flexible": i % 2 == 0,
                }
            )

        target_date = datetime(2024, 1, 15)

        suggestions = benchmark(
            schedule_optimizer.suggest_schedule_improvements, events, target_date
        )

        assert isinstance(suggestions, list)
        assert len(suggestions) > 0
        # Should complete quickly even for large datasets
        assert benchmark.stats["mean"] < 2.0  # Less than 2 seconds

    def test_scoring_algorithm_performance(self, schedule_optimizer, benchmark):
        """Test performance of schedule scoring algorithm."""
        events = self._generate_test_events(1000)
        target_date = datetime(2024, 1, 15)

        score = benchmark(schedule_optimizer.calculate_schedule_score, events, target_date)

        assert isinstance(score, float)
        assert 0 <= score <= 100
        # Scoring should be very fast
        assert benchmark.stats["mean"] < 0.5  # Less than 500ms

    def test_productivity_curve_impact_performance(self, benchmark):
        """Test performance impact of different productivity curve complexities."""
        events = self._generate_test_events(100)
        target_date = datetime(2024, 1, 15)

        # Test with simple productivity curve
        optimizer_simple = ScheduleOptimizer()
        optimizer_simple.productivity_curve = {9: 0.5, 10: 1.0, 11: 0.8, 12: 0.3}

        # Test with complex productivity curve
        optimizer_complex = ScheduleOptimizer()
        optimizer_complex.productivity_curve = {
            hour: 0.3 + 0.7 * np.sin((hour - 6) * np.pi / 12) for hour in range(6, 24)
        }

        # Benchmark simple curve
        simple_result = benchmark.pedantic(
            optimizer_simple.optimize_daily_schedule,
            args=(events, target_date),
            rounds=5,
            iterations=3,
        )
        simple_time = benchmark.stats["mean"]

        # Benchmark complex curve
        complex_result = benchmark.pedantic(
            optimizer_complex.optimize_daily_schedule,
            args=(events, target_date),
            rounds=5,
            iterations=3,
        )
        complex_time = benchmark.stats["mean"]

        # Both should complete successfully
        assert len(simple_result) == 100
        assert len(complex_result) == 100

        # Complex curve shouldn't be significantly slower
        performance_ratio = complex_time / simple_time
        assert performance_ratio < 2.0, f"Complex curve is {performance_ratio:.2f}x slower"

    def _generate_test_events(self, count: int, offset_hours: int = 0) -> List[Dict[str, Any]]:
        """Generate test events for performance testing."""
        events = []
        base_time = datetime(2024, 1, 15, 9, 0, 0) + timedelta(hours=offset_hours)

        event_types = ["meeting", "task", "break"]
        priorities = [1, 2, 3, 4]

        for i in range(count):
            # Distribute events across time to avoid clustering
            start_offset = timedelta(minutes=(i * 30) % (24 * 60))
            duration = timedelta(minutes=30 + (i % 120))  # 30min to 2.5 hours

            start_time = base_time + start_offset
            end_time = start_time + duration

            events.append(
                {
                    "id": f"perf-event-{i}",
                    "summary": f"Performance Test Event {i}",
                    "start": {"dateTime": start_time.isoformat()},
                    "end": {"dateTime": end_time.isoformat()},
                    "event_type": event_types[i % len(event_types)],
                    "priority": priorities[i % len(priorities)],
                    "is_flexible": i % 3 != 0,  # 2/3 flexible
                    "description": f"Generated event for performance testing - ID {i}",
                }
            )

        return events


@pytest.mark.performance
class TestGanttPlannerPerformance:
    """Performance test suite for Gantt chart planning algorithms."""

    def test_cpm_algorithm_performance(self, gantt_planner, benchmark):
        """Test Critical Path Method algorithm performance."""
        # Create complex project with many tasks and dependencies
        tasks, dependencies = self._generate_complex_project(100)

        # Add tasks to planner
        for task in tasks:
            gantt_planner.add_task(task)

        # Add dependencies
        for pred, succ in dependencies:
            gantt_planner.add_dependency(pred, succ)

        # Benchmark CPM scheduling
        result = benchmark(gantt_planner.schedule_project, method="cpm")

        assert "error" not in result
        assert "total_duration" in result
        assert "critical_path" in result

        # Should complete within reasonable time for 100 tasks
        assert benchmark.stats["mean"] < 5.0  # Less than 5 seconds

    def test_resource_leveling_performance(self, gantt_planner, benchmark):
        """Test resource leveling algorithm performance."""
        # Add resources with limited capacity
        resources = [
            Resource(f"Resource-{i}", capacity=1.0, skills={"skill1", "skill2"}) for i in range(10)
        ]

        for resource in resources:
            gantt_planner.add_resource(resource)

        # Create tasks with resource requirements
        tasks = []
        for i in range(50):
            resource_req = {f"Resource-{i % 10}": 0.5 + (i % 2) * 0.5}
            task = Task(
                f"task-{i}",
                f"Task {i}",
                duration_days=float(1 + i % 5),
                required_resources=resource_req,
                priority=i % 10,
            )
            tasks.append(task)
            gantt_planner.add_task(task)

        # Add some dependencies to create complexity
        for i in range(1, 50, 5):
            gantt_planner.add_dependency(f"task-{i-1}", f"task-{i}")

        # Benchmark resource leveling
        result = benchmark(gantt_planner.schedule_project, method="resource_leveling")

        assert "error" not in result
        assert "method" in result
        assert result["method"] == "resource_leveling"

        # Resource leveling is more complex but should still be reasonable
        assert benchmark.stats["mean"] < 10.0  # Less than 10 seconds

    def test_large_project_scalability(self, benchmark):
        """Test scalability with very large projects."""
        large_planner = GanttPlanner(project_start=date(2024, 1, 1))

        # Create very large project
        tasks, dependencies = self._generate_complex_project(500)

        # Add tasks
        for task in tasks:
            large_planner.add_task(task)

        # Add dependencies (fewer for very large projects to avoid exponential complexity)
        for pred, succ in dependencies[:100]:  # Limit dependencies
            large_planner.add_dependency(pred, succ)

        # Benchmark with reduced iterations for large dataset
        result = benchmark.pedantic(
            large_planner.schedule_project,
            kwargs={"method": "priority_based"},  # Simpler method for large projects
            iterations=1,
            rounds=3,
        )

        assert "error" not in result
        assert "total_duration" in result

        # Should handle 500 tasks, though may take longer
        assert benchmark.stats["mean"] < 30.0  # Less than 30 seconds

    def test_critical_path_identification_performance(self, gantt_planner, benchmark):
        """Test performance of critical path identification."""
        # Create diamond-shaped dependency structure for complex critical path
        tasks = []

        # Start task
        tasks.append(Task("start", "Start Task", 1.0))

        # Parallel branches of different lengths
        for branch in range(5):
            for step in range(3 + branch):  # Different branch lengths
                task_id = f"branch{branch}_step{step}"
                deps = ["start"] if step == 0 else [f"branch{branch}_step{step-1}"]
                tasks.append(
                    Task(
                        task_id,
                        f"Branch {branch} Step {step}",
                        float(1 + step % 3),
                        dependencies=deps,
                    )
                )

        # End task depends on all branches
        end_deps = [f"branch{branch}_step{2+branch}" for branch in range(5)]
        tasks.append(Task("end", "End Task", 1.0, dependencies=end_deps))

        # Add all tasks and dependencies
        for task in tasks:
            gantt_planner.add_task(task)

        # Build dependencies
        for task in tasks:
            for dep in task.dependencies:
                gantt_planner.add_dependency(dep, task.id)

        # Schedule first
        gantt_planner.schedule_project(method="cmp")

        # Benchmark critical path identification
        critical_path = benchmark(gantt_planner.get_critical_path)

        assert isinstance(critical_path, list)
        assert len(critical_path) > 0

        # Critical path identification should be fast
        assert benchmark.stats["mean"] < 1.0  # Less than 1 second

    def test_parallel_task_identification_performance(self, gantt_planner, benchmark):
        """Test performance of parallel task identification."""
        # Create project with many parallel opportunities
        tasks = []

        # Create base tasks
        for i in range(20):
            tasks.append(Task(f"base-{i}", f"Base Task {i}", 2.0))

        # Create parallel task groups
        for group in range(10):
            for task_in_group in range(5):
                task_id = f"parallel-{group}-{task_in_group}"
                deps = [f"base-{group % 20}"]  # Depend on one base task
                tasks.append(
                    Task(task_id, f"Parallel {group}-{task_in_group}", 1.0, dependencies=deps)
                )

        # Add tasks and dependencies
        for task in tasks:
            gantt_planner.add_task(task)

        for task in tasks:
            for dep in task.dependencies:
                gantt_planner.add_dependency(dep, task.id)

        # Schedule project
        gantt_planner.schedule_project(method="cmp")

        # Benchmark parallel task identification
        parallel_groups = benchmark(gantt_planner.identify_parallel_tasks)

        assert isinstance(parallel_groups, list)
        assert len(parallel_groups) > 0  # Should find parallel opportunities

        # Should be fast even with many tasks
        assert benchmark.stats["mean"] < 2.0  # Less than 2 seconds

    def test_project_metrics_calculation_performance(self, gantt_planner, benchmark):
        """Test performance of project metrics calculation."""
        # Create moderate-sized project
        tasks, dependencies = self._generate_complex_project(200)

        # Add tasks and dependencies
        for task in tasks:
            gantt_planner.add_task(task)

        for pred, succ in dependencies:
            gantt_planner.add_dependency(pred, succ)

        # Add resources
        for i in range(20):
            resource = Resource(f"Resource-{i}", capacity=1.0)
            gantt_planner.add_resource(resource)

        # Schedule project
        gantt_planner.schedule_project(method="priority_based")

        # Benchmark metrics calculation
        metrics = benchmark(gantt_planner.calculate_project_metrics)

        assert "total_duration_days" in metrics
        assert "total_tasks" in metrics
        assert "resource_utilization" in metrics

        # Metrics calculation should be fast
        assert benchmark.stats["mean"] < 1.0  # Less than 1 second

    def test_memory_efficiency_large_project(self):
        """Test memory efficiency with large project datasets."""
        process = psutil.Process(os.getpid())
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Create large planner
        large_planner = GanttPlanner(project_start=date(2024, 1, 1))

        # Generate very large project
        tasks = []
        for i in range(2000):
            task = Task(
                f"memory-test-{i}",
                f"Memory Test Task {i}",
                duration_days=float(1 + i % 10),
                priority=i % 10,
            )
            tasks.append(task)
            large_planner.add_task(task)

        # Add sparse dependencies to avoid exponential complexity
        for i in range(0, 2000, 10):
            if i + 1 < 2000:
                large_planner.add_dependency(f"memory-test-{i}", f"memory-test-{i+1}")

        # Schedule project
        result = large_planner.schedule_project(method="priority_based")

        # Measure final memory
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = final_memory - baseline_memory

        # Verify success
        assert "error" not in result

        # Memory increase should be reasonable (less than 1GB)
        assert memory_increase < 1000, f"Memory increased by {memory_increase:.2f} MB"

        print(
            f"Large project memory usage: Baseline: {baseline_memory:.2f}MB, "
            f"Final: {final_memory:.2f}MB, Increase: {memory_increase:.2f}MB"
        )

    def _generate_complex_project(self, task_count: int) -> tuple:
        """Generate complex project with tasks and dependencies."""
        tasks = []
        dependencies = []

        # Generate tasks
        for i in range(task_count):
            task = Task(
                f"task-{i}",
                f"Complex Task {i}",
                duration_days=float(1 + i % 8),  # 1-8 days
                priority=1 + (i % 10),  # Priority 1-10
                required_skills={f"skill-{i % 5}"},  # Rotating skills
            )
            tasks.append(task)

        # Generate dependencies (create chains and some branching)
        for i in range(1, task_count):
            if i % 5 == 0:  # Every 5th task starts new chain
                continue
            elif i % 3 == 0:  # Every 3rd task creates branch
                # Depend on task from 2 steps back
                if i >= 2:
                    dependencies.append((f"task-{i-2}", f"task-{i}"))
            else:  # Sequential dependency
                dependencies.append((f"task-{i-1}", f"task-{i}"))

        # Add some cross-chain dependencies for complexity
        for i in range(10, task_count, 20):
            if i + 10 < task_count:
                dependencies.append((f"task-{i}", f"task-{i+10}"))

        return tasks, dependencies

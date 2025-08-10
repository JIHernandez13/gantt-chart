"""
Test data factories for generating realistic test datasets.

Uses Factory Boy pattern for creating test objects with realistic,
varied data for comprehensive testing scenarios.
"""

import random
from datetime import date, datetime, timedelta
from typing import Any, Dict, List

import factory
from faker import Faker

from scheduler.gantt_planner import Resource, Task, TaskStatus
from scheduler.schedule_optimizer import EventType, Priority

fake = Faker()


class EventDataFactory(factory.Factory):
    """Factory for creating calendar event test data."""

    class Meta:
        model = dict

    id = factory.Sequence(lambda n: f"event-{n}")
    summary = factory.LazyFunction(lambda: fake.sentence(nb_words=4).rstrip("."))

    @factory.LazyAttribute
    def start(obj):
        base_date = datetime(2024, 1, 15, 9, 0, 0)
        offset_hours = random.randint(0, 8)
        offset_minutes = random.choice([0, 15, 30, 45])
        start_time = base_date + timedelta(hours=offset_hours, minutes=offset_minutes)
        return {"dateTime": start_time.isoformat()}

    @factory.LazyAttribute
    def end(obj):
        start_time = datetime.fromisoformat(obj.start["dateTime"])
        duration_minutes = random.choice([15, 30, 45, 60, 90, 120])
        end_time = start_time + timedelta(minutes=duration_minutes)
        return {"dateTime": end_time.isoformat()}

    event_type = factory.Iterator(["meeting", "task", "break", "personal"])
    priority = factory.Iterator([1, 2, 3, 4])
    is_flexible = factory.Iterator([True, False])

    description = factory.LazyFunction(lambda: fake.paragraph(nb_sentences=2))
    location = factory.LazyFunction(lambda: fake.address().replace("\n", ", "))


class TaskFactory(factory.Factory):
    """Factory for creating Gantt chart task objects."""

    class Meta:
        model = Task

    id = factory.Sequence(lambda n: f"task-{n}")
    name = factory.LazyFunction(lambda: fake.catch_phrase())
    duration_days = factory.Iterator([1.0, 2.0, 3.0, 5.0, 8.0, 10.0])

    dependencies = factory.LazyFunction(lambda: [])
    priority = factory.Iterator(range(1, 11))
    status = factory.Iterator(list(TaskStatus))
    progress = factory.LazyFunction(lambda: round(random.uniform(0.0, 1.0), 2))

    @factory.LazyAttribute
    def required_resources(obj):
        resource_names = ["Alice", "Bob", "Carol", "David", "Eve"]
        num_resources = random.randint(0, 2)  # 0-2 resources per task
        if num_resources == 0:
            return {}

        selected_resources = random.sample(resource_names, num_resources)
        return {name: round(random.uniform(0.2, 1.0), 1) for name in selected_resources}

    @factory.LazyAttribute
    def required_skills(obj):
        skills_pool = [
            "programming",
            "design",
            "analysis",
            "testing",
            "documentation",
            "management",
            "research",
            "communication",
        ]
        num_skills = random.randint(1, 3)
        return set(random.sample(skills_pool, num_skills))

    buffer_time_days = factory.LazyFunction(lambda: round(random.uniform(0.0, 2.0), 1))
    can_work_weekends = factory.Iterator([True, False])
    is_milestone = factory.LazyFunction(
        lambda: random.choice([True] * 1 + [False] * 9)
    )  # 10% milestones


class ResourceFactory(factory.Factory):
    """Factory for creating project resource objects."""

    class Meta:
        model = Resource

    name = factory.LazyFunction(lambda: fake.first_name())
    capacity = factory.Iterator([0.5, 0.75, 1.0, 1.25])
    cost_per_hour = factory.LazyFunction(lambda: round(random.uniform(50.0, 200.0), 2))

    @factory.LazyAttribute
    def skills(obj):
        skills_pool = [
            "programming",
            "design",
            "analysis",
            "testing",
            "documentation",
            "management",
            "research",
            "communication",
            "architecture",
            "security",
        ]
        num_skills = random.randint(2, 5)
        return set(random.sample(skills_pool, num_skills))

    @factory.LazyAttribute
    def availability(obj):
        # Generate random availability for next 30 days
        availability = {}
        base_date = date.today()

        for i in range(30):
            current_date = base_date + timedelta(days=i)
            # 90% chance of full availability, 10% reduced
            if random.random() < 0.9:
                availability[current_date] = obj.capacity
            else:
                availability[current_date] = round(obj.capacity * random.uniform(0.2, 0.8), 1)

        return availability


class ProjectDataFactory:
    """Factory for creating complete project datasets."""

    @staticmethod
    def create_small_project() -> Dict[str, Any]:
        """Create a small project (5-10 tasks) for unit testing."""
        num_tasks = random.randint(5, 10)
        tasks = TaskFactory.build_batch(num_tasks)

        # Add some dependencies
        for i in range(1, min(num_tasks, 5)):
            if random.random() < 0.6:  # 60% chance of dependency
                tasks[i].dependencies = [tasks[i - 1].id]

        resources = ResourceFactory.build_batch(3)

        return {
            "tasks": tasks,
            "resources": resources,
            "project_start": date.today(),
            "complexity": "small",
        }

    @staticmethod
    def create_medium_project() -> Dict[str, Any]:
        """Create a medium project (20-50 tasks) for integration testing."""
        num_tasks = random.randint(20, 50)
        tasks = TaskFactory.build_batch(num_tasks)

        # Create more complex dependency structure
        for i in range(1, num_tasks):
            if i % 5 == 0:  # Start new chain every 5 tasks
                continue
            elif i % 3 == 0 and i >= 2:  # Branch dependency
                tasks[i].dependencies = [tasks[i - 2].id]
            else:  # Sequential
                tasks[i].dependencies = [tasks[i - 1].id]

        # Add cross-dependencies for complexity
        for i in range(10, num_tasks, 10):
            if i + 5 < num_tasks:
                tasks[i + 5].dependencies.append(tasks[i].id)

        resources = ResourceFactory.build_batch(random.randint(5, 8))

        return {
            "tasks": tasks,
            "resources": resources,
            "project_start": date.today(),
            "complexity": "medium",
        }

    @staticmethod
    def create_large_project() -> Dict[str, Any]:
        """Create a large project (100+ tasks) for performance testing."""
        num_tasks = random.randint(100, 200)
        tasks = TaskFactory.build_batch(num_tasks)

        # Create realistic enterprise project structure
        # Phase 1: Planning (10% of tasks)
        planning_tasks = num_tasks // 10

        # Phase 2: Development (60% of tasks)
        dev_start = planning_tasks
        dev_end = dev_start + (num_tasks * 6 // 10)

        # Phase 3: Testing (20% of tasks)
        test_start = dev_end
        test_end = test_start + (num_tasks * 2 // 10)

        # Phase 4: Deployment (10% of tasks)
        deploy_start = test_end

        # Set up phase dependencies
        for i in range(dev_start, dev_end):
            if random.random() < 0.3:  # 30% depend on planning
                planning_task = random.choice(tasks[:planning_tasks])
                tasks[i].dependencies = [planning_task.id]

        for i in range(test_start, test_end):
            if random.random() < 0.5:  # 50% depend on dev tasks
                dev_task = random.choice(tasks[dev_start:dev_end])
                tasks[i].dependencies = [dev_task.id]

        for i in range(deploy_start, num_tasks):
            if random.random() < 0.7:  # 70% depend on testing
                test_task = random.choice(tasks[test_start:test_end])
                tasks[i].dependencies = [test_task.id]

        resources = ResourceFactory.build_batch(random.randint(10, 20))

        return {
            "tasks": tasks,
            "resources": resources,
            "project_start": date.today(),
            "complexity": "large",
        }


class ScheduleDataFactory:
    """Factory for creating complete schedule datasets."""

    @staticmethod
    def create_daily_schedule(event_count: int = None) -> List[Dict[str, Any]]:
        """Create a realistic daily schedule."""
        if event_count is None:
            event_count = random.randint(5, 15)

        events = []
        base_date = datetime(2024, 1, 15, 8, 0, 0)
        current_time = base_date

        for i in range(event_count):
            # Add gaps between events (15-60 minutes)
            if i > 0:
                gap_minutes = random.randint(15, 60)
                current_time += timedelta(minutes=gap_minutes)

            # Event duration (15 minutes to 3 hours)
            duration_minutes = random.choice([15, 30, 45, 60, 90, 120, 180])
            end_time = current_time + timedelta(minutes=duration_minutes)

            # Ensure we don't go beyond reasonable work hours
            if end_time.hour > 18:
                break

            event = EventDataFactory.build(
                start={"dateTime": current_time.isoformat()}, end={"dateTime": end_time.isoformat()}
            )
            events.append(event)

            current_time = end_time

        return events

    @staticmethod
    def create_weekly_schedule() -> List[Dict[str, Any]]:
        """Create a realistic weekly schedule."""
        all_events = []
        base_date = datetime(2024, 1, 15, 8, 0, 0)  # Monday

        for day_offset in range(7):
            day_events = ScheduleDataFactory.create_daily_schedule(
                event_count=random.randint(3, 10)
            )

            # Adjust dates for the current day
            for event in day_events:
                start_dt = datetime.fromisoformat(event["start"]["dateTime"])
                end_dt = datetime.fromisoformat(event["end"]["dateTime"])

                # Add day offset
                start_dt = start_dt.replace(
                    year=base_date.year, month=base_date.month, day=base_date.day
                ) + timedelta(days=day_offset)

                end_dt = end_dt.replace(
                    year=base_date.year, month=base_date.month, day=base_date.day
                ) + timedelta(days=day_offset)

                event["start"]["dateTime"] = start_dt.isoformat()
                event["end"]["dateTime"] = end_dt.isoformat()

            all_events.extend(day_events)

        return all_events

    @staticmethod
    def create_problematic_schedule() -> List[Dict[str, Any]]:
        """Create a schedule with known issues for testing suggestions."""
        events = []
        base_date = datetime(2024, 1, 15, 8, 0, 0)

        # Overloaded schedule (12+ hours of work)
        for i in range(15):
            start_time = base_date + timedelta(minutes=i * 45)
            end_time = start_time + timedelta(minutes=60)  # 1-hour events

            events.append(
                {
                    "id": f"overload-{i}",
                    "summary": f"Work Block {i}",
                    "start": {"dateTime": start_time.isoformat()},
                    "end": {"dateTime": end_time.isoformat()},
                    "event_type": "task",
                    "priority": 4,  # All high priority
                    "is_flexible": True,
                }
            )

        # Add some back-to-back meetings (no breaks)
        meeting_start = base_date.replace(hour=13, minute=0)
        for i in range(4):
            start_time = meeting_start + timedelta(hours=i)
            end_time = start_time + timedelta(hours=1)

            events.append(
                {
                    "id": f"meeting-{i}",
                    "summary": f"Back-to-back Meeting {i}",
                    "start": {"dateTime": start_time.isoformat()},
                    "end": {"dateTime": end_time.isoformat()},
                    "event_type": "meeting",
                    "priority": 3,
                    "is_flexible": False,
                }
            )

        return events


class TestDataManager:
    """Manager class for organizing and providing test data."""

    def __init__(self):
        self.cached_datasets = {}

    def get_project_data(self, complexity: str = "medium") -> Dict[str, Any]:
        """Get project data by complexity level."""
        if complexity not in self.cached_datasets:
            if complexity == "small":
                self.cached_datasets[complexity] = ProjectDataFactory.create_small_project()
            elif complexity == "medium":
                self.cached_datasets[complexity] = ProjectDataFactory.create_medium_project()
            elif complexity == "large":
                self.cached_datasets[complexity] = ProjectDataFactory.create_large_project()
            else:
                raise ValueError(f"Unknown complexity level: {complexity}")

        return self.cached_datasets[complexity]

    def get_schedule_data(self, schedule_type: str = "daily") -> List[Dict[str, Any]]:
        """Get schedule data by type."""
        cache_key = f"schedule_{schedule_type}"

        if cache_key not in self.cached_datasets:
            if schedule_type == "daily":
                self.cached_datasets[cache_key] = ScheduleDataFactory.create_daily_schedule()
            elif schedule_type == "weekly":
                self.cached_datasets[cache_key] = ScheduleDataFactory.create_weekly_schedule()
            elif schedule_type == "problematic":
                self.cached_datasets[cache_key] = ScheduleDataFactory.create_problematic_schedule()
            else:
                raise ValueError(f"Unknown schedule type: {schedule_type}")

        return self.cached_datasets[cache_key]

    def clear_cache(self):
        """Clear cached datasets."""
        self.cached_datasets.clear()


# Global test data manager instance
test_data_manager = TestDataManager()

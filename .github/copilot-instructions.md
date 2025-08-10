# Copilot Instructions for Gantt Chart Scheduler

## Project Overview

This repository implements a Python-based Gantt chart and schedule optimization toolkit with:

- Daily and project-level schedule optimization
- Google Calendar integration (API + ICS)
- Advanced Gantt chart planning and visualization
- Resource allocation, dependency management, and productivity-aware scheduling

## Architecture & Key Components

- `scheduler/` — Core logic modules:
  - `schedule_optimizer.py`: Daily schedule optimization, productivity curves, suggestions
  - `gantt_planner.py`: Project planning, dependencies, resource leveling, CPM
  - `calendar_integration.py`: Google Calendar API, event sync
  - `ics_exporter.py`: ICS file export for events/tasks
  - `visualization.py`: Matplotlib/plotly charting (Gantt, heatmap, timeline)
- `examples/` — Usage demos (see `quick_start.py`)
- `main.py` — CLI entry point for demos and batch runs
- `tests/` — Unit, integration, and regression tests (see subfolders)

## Developer Workflows

- **Install dependencies:**
  - Preferred: `poetry install && poetry shell`
  - Or: `pip install -r requirements.txt`
- **Run demos:**
  - `python main.py --demo` (full feature demo)
  - `python examples/quick_start.py` (minimal example)
- **Run tests:**
  - `pytest` (all tests)
  - `pytest tests/unit/` (unit tests only)
- **Google Calendar:**
  - Requires `credentials.json` (OAuth2) in project root
  - See README for setup steps

## Project-Specific Patterns & Conventions

- **Events** are dicts with keys: `summary`, `start`, `end`, `event_type`, `priority`, `is_flexible`
- **Tasks** (for Gantt) use `Task` class with dependencies and resource requirements
- **Resource** objects are required for resource-leveling
- **Productivity curves** are set via `ScheduleOptimizer.productivity_curve`
- **Visualization**: Use `ScheduleVisualizer` for all charting; outputs are matplotlib/plotly figures
- **Export**: Use `ICSExporter` for all calendar file generation
- **Testing**: Tests are organized by type (unit, integration, performance, visual regression)

## Integration Points

- **Google Calendar**: via `GoogleCalendarManager` (API) and `ICSExporter` (ICS)
- **Visualization**: All plotting is handled in `visualization.py` (matplotlib/plotly)
- **Data**: Uses `pandas` for event/task dataframes

## Examples

- See `examples/quick_start.py` and README for code patterns
- Typical usage: import from `scheduler`, instantiate core class, call `optimize_...`, `schedule_...`, or `plot_...` methods

## Additional Notes

- All code is GPL-3.0 licensed
- For new features, add/extend tests in `tests/`
- For Google Calendar, follow OAuth2 setup in README
- For Python code, use type hints everywhere

---

For more, see `README.md` and module docstrings. Update this file as project structure evolves.

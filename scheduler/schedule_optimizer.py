"""Schedule optimization algorithms and utilities."""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta, time
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum
import heapq
from collections import defaultdict


class Priority(Enum):
    """Event/task priority levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


class EventType(Enum):
    """Types of calendar events."""
    MEETING = "meeting"
    TASK = "task"
    BREAK = "break"
    COMMUTE = "commute"
    PERSONAL = "personal"
    WORK = "work"


@dataclass
class TimeBlock:
    """Represents a time block in the schedule."""
    start: datetime
    end: datetime
    event_id: Optional[str] = None
    event_type: EventType = EventType.TASK
    priority: Priority = Priority.MEDIUM
    is_flexible: bool = True
    buffer_time: int = 0  # minutes
    
    @property
    def duration_minutes(self) -> int:
        """Get duration in minutes."""
        return int((self.end - self.start).total_seconds() / 60)
    
    def overlaps_with(self, other: 'TimeBlock') -> bool:
        """Check if this time block overlaps with another."""
        return self.start < other.end and self.end > other.start


class ScheduleOptimizer:
    """Optimizes daily schedules based on various criteria."""
    
    def __init__(self, 
                 work_start: time = time(9, 0),
                 work_end: time = time(17, 30),
                 break_duration: int = 15,
                 lunch_duration: int = 60,
                 commute_time: int = 30):
        """Initialize the optimizer with default preferences.
        
        Args:
            work_start: Default work start time
            work_end: Default work end time  
            break_duration: Default break duration in minutes
            lunch_duration: Lunch break duration in minutes
            commute_time: Commute time in minutes
        """
        self.work_start = work_start
        self.work_end = work_end
        self.break_duration = break_duration
        self.lunch_duration = lunch_duration
        self.commute_time = commute_time
        
        # Energy and focus patterns (hour of day -> productivity multiplier)
        self.productivity_curve = self._default_productivity_curve()
        
        # Meeting and focus time preferences
        self.meeting_preferences = {
            'avoid_early_morning': True,
            'avoid_lunch_time': True,
            'prefer_morning': False,
            'max_consecutive_meetings': 3
        }
        
    def _default_productivity_curve(self) -> Dict[int, float]:
        """Default productivity curve throughout the day."""
        return {
            6: 0.3, 7: 0.5, 8: 0.7, 9: 0.9, 10: 1.0, 11: 0.95,
            12: 0.7, 13: 0.6, 14: 0.8, 15: 0.9, 16: 0.85, 17: 0.7,
            18: 0.6, 19: 0.5, 20: 0.4, 21: 0.3, 22: 0.2
        }
    
    def optimize_daily_schedule(self, 
                              events: List[Dict[str, Any]],
                              date: datetime,
                              constraints: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Optimize a daily schedule by rearranging flexible events.
        
        Args:
            events: List of events to optimize
            date: Target date for optimization
            constraints: Additional scheduling constraints
            
        Returns:
            Optimized list of events
        """
        if constraints is None:
            constraints = {}
            
        # Convert events to TimeBlocks
        time_blocks = self._events_to_timeblocks(events, date)
        
        # Separate fixed and flexible events
        fixed_blocks, flexible_blocks = self._separate_fixed_flexible(time_blocks)
        
        # Find available time slots
        available_slots = self._find_available_slots(fixed_blocks, date)
        
        # Optimize flexible events placement
        optimized_flexible = self._optimize_flexible_events(
            flexible_blocks, available_slots, constraints
        )
        
        # Combine fixed and optimized flexible events
        all_blocks = fixed_blocks + optimized_flexible
        all_blocks.sort(key=lambda x: x.start)
        
        # Add buffer times and breaks
        final_blocks = self._add_buffers_and_breaks(all_blocks, date)
        
        # Convert back to events format
        return self._timeblocks_to_events(final_blocks)
    
    def suggest_schedule_improvements(self, 
                                    events: List[Dict[str, Any]],
                                    date: datetime) -> List[Dict[str, str]]:
        """Analyze schedule and suggest improvements.
        
        Args:
            events: List of events to analyze
            date: Target date
            
        Returns:
            List of improvement suggestions
        """
        suggestions = []
        time_blocks = self._events_to_timeblocks(events, date)
        
        # Check for overloading
        total_work_time = sum(
            block.duration_minutes for block in time_blocks 
            if block.event_type in [EventType.MEETING, EventType.TASK, EventType.WORK]
        )
        
        if total_work_time > 8 * 60:  # More than 8 hours
            suggestions.append({
                'type': 'overload',
                'message': f'Schedule is overloaded with {total_work_time//60:.1f} hours of work. Consider rescheduling some tasks.',
                'severity': 'high'
            })
        
        # Check for missing breaks
        work_blocks = [b for b in time_blocks if b.event_type in [EventType.MEETING, EventType.TASK, EventType.WORK]]
        if len(work_blocks) > 3:
            break_blocks = [b for b in time_blocks if b.event_type == EventType.BREAK]
            if len(break_blocks) == 0:
                suggestions.append({
                    'type': 'breaks',
                    'message': 'No breaks scheduled. Consider adding 15-minute breaks between intensive tasks.',
                    'severity': 'medium'
                })
        
        # Check for consecutive meetings
        meetings = [b for b in time_blocks if b.event_type == EventType.MEETING]
        consecutive_count = self._count_consecutive_meetings(meetings)
        if consecutive_count >= 4:
            suggestions.append({
                'type': 'consecutive_meetings',
                'message': f'{consecutive_count} consecutive meetings detected. Consider adding buffer time.',
                'severity': 'medium'
            })
        
        # Check energy-task alignment
        low_energy_tasks = []
        for block in time_blocks:
            if block.event_type in [EventType.TASK, EventType.WORK]:
                hour = block.start.hour
                productivity = self.productivity_curve.get(hour, 0.5)
                if block.priority == Priority.HIGH and productivity < 0.7:
                    low_energy_tasks.append((block, productivity))
        
        if low_energy_tasks:
            suggestions.append({
                'type': 'energy_mismatch',
                'message': f'{len(low_energy_tasks)} high-priority tasks scheduled during low-energy hours.',
                'severity': 'medium'
            })
        
        # Check for lunch break
        has_lunch = any(
            b.duration_minutes >= 30 and 11 <= b.start.hour <= 14 
            for b in time_blocks if b.event_type == EventType.BREAK
        )
        
        if not has_lunch and total_work_time > 6 * 60:
            suggestions.append({
                'type': 'lunch',
                'message': 'No lunch break scheduled. Consider adding a 30-60 minute break between 12-2 PM.',
                'severity': 'medium'
            })
        
        return suggestions
    
    def calculate_schedule_score(self, events: List[Dict[str, Any]], date: datetime) -> float:
        """Calculate a score for schedule quality (0-100).
        
        Args:
            events: List of events to score
            date: Target date
            
        Returns:
            Schedule quality score (0-100, higher is better)
        """
        time_blocks = self._events_to_timeblocks(events, date)
        score = 100.0
        
        # Penalize overloading
        total_work_time = sum(
            block.duration_minutes for block in time_blocks 
            if block.event_type in [EventType.MEETING, EventType.TASK, EventType.WORK]
        )
        
        if total_work_time > 8 * 60:
            score -= min(30, (total_work_time - 480) / 10)
        
        # Reward proper breaks
        work_blocks = [b for b in time_blocks if b.event_type in [EventType.MEETING, EventType.TASK, EventType.WORK]]
        break_blocks = [b for b in time_blocks if b.event_type == EventType.BREAK]
        
        if len(work_blocks) > 3 and len(break_blocks) == 0:
            score -= 20
        elif len(break_blocks) > 0:
            score += 10
        
        # Reward energy-task alignment
        energy_alignment_score = 0
        for block in time_blocks:
            if block.event_type in [EventType.TASK, EventType.WORK]:
                hour = block.start.hour
                productivity = self.productivity_curve.get(hour, 0.5)
                
                if block.priority == Priority.HIGH:
                    energy_alignment_score += productivity * 10
                elif block.priority == Priority.MEDIUM:
                    energy_alignment_score += productivity * 5
        
        score += min(20, energy_alignment_score)
        
        # Penalize consecutive meetings
        meetings = [b for b in time_blocks if b.event_type == EventType.MEETING]
        consecutive_count = self._count_consecutive_meetings(meetings)
        score -= max(0, (consecutive_count - 2) * 5)
        
        return max(0, min(100, score))
    
    def find_optimal_meeting_time(self, 
                                duration_minutes: int,
                                participants_availability: List[List[Tuple[datetime, datetime]]],
                                date: datetime,
                                preferences: Optional[Dict[str, Any]] = None) -> Optional[datetime]:
        """Find optimal meeting time considering all participants' availability.
        
        Args:
            duration_minutes: Meeting duration in minutes
            participants_availability: List of available time slots for each participant
            date: Target date
            preferences: Meeting time preferences
            
        Returns:
            Optimal meeting start time or None if no suitable time found
        """
        if not participants_availability:
            return None
            
        if preferences is None:
            preferences = self.meeting_preferences
        
        # Find common available slots
        common_slots = self._find_common_availability(
            participants_availability, duration_minutes
        )
        
        if not common_slots:
            return None
        
        # Score each slot based on preferences
        scored_slots = []
        for slot_start, slot_end in common_slots:
            score = self._score_meeting_slot(slot_start, preferences)
            scored_slots.append((score, slot_start))
        
        # Return the highest scoring slot
        scored_slots.sort(reverse=True)
        return scored_slots[0][1] if scored_slots else None
    
    def _events_to_timeblocks(self, events: List[Dict[str, Any]], date: datetime) -> List[TimeBlock]:
        """Convert events to TimeBlock objects."""
        blocks = []
        for event in events:
            start_time, end_time = self._parse_event_times(event)
            
            # Only process events for the target date
            if start_time.date() != date.date():
                continue
            
            event_type = EventType(event.get('event_type', 'task'))
            priority = Priority(event.get('priority', 2))
            is_flexible = event.get('is_flexible', True)
            
            block = TimeBlock(
                start=start_time,
                end=end_time,
                event_id=event.get('id'),
                event_type=event_type,
                priority=priority,
                is_flexible=is_flexible
            )
            blocks.append(block)
        
        return blocks
    
    def _separate_fixed_flexible(self, blocks: List[TimeBlock]) -> Tuple[List[TimeBlock], List[TimeBlock]]:
        """Separate fixed and flexible time blocks."""
        fixed = [b for b in blocks if not b.is_flexible]
        flexible = [b for b in blocks if b.is_flexible]
        return fixed, flexible
    
    def _find_available_slots(self, fixed_blocks: List[TimeBlock], date: datetime) -> List[Tuple[datetime, datetime]]:
        """Find available time slots between fixed blocks."""
        if not fixed_blocks:
            day_start = datetime.combine(date.date(), self.work_start)
            day_end = datetime.combine(date.date(), self.work_end)
            return [(day_start, day_end)]
        
        # Sort fixed blocks by start time
        sorted_blocks = sorted(fixed_blocks, key=lambda x: x.start)
        
        available_slots = []
        day_start = datetime.combine(date.date(), self.work_start)
        day_end = datetime.combine(date.date(), self.work_end)
        
        # Check slot before first fixed block
        if sorted_blocks[0].start > day_start:
            available_slots.append((day_start, sorted_blocks[0].start))
        
        # Check slots between fixed blocks
        for i in range(len(sorted_blocks) - 1):
            current_end = sorted_blocks[i].end
            next_start = sorted_blocks[i + 1].start
            if current_end < next_start:
                available_slots.append((current_end, next_start))
        
        # Check slot after last fixed block
        if sorted_blocks[-1].end < day_end:
            available_slots.append((sorted_blocks[-1].end, day_end))
        
        return available_slots
    
    def _optimize_flexible_events(self, 
                                flexible_blocks: List[TimeBlock],
                                available_slots: List[Tuple[datetime, datetime]],
                                constraints: Dict[str, Any]) -> List[TimeBlock]:
        """Optimize placement of flexible events in available slots."""
        if not flexible_blocks or not available_slots:
            return flexible_blocks
        
        # Sort flexible blocks by priority and preference
        flexible_blocks.sort(key=lambda x: (
            -x.priority.value,  # Higher priority first
            -self.productivity_curve.get(x.start.hour, 0.5)  # Better energy alignment
        ))
        
        optimized_blocks = []
        remaining_slots = available_slots.copy()
        
        for block in flexible_blocks:
            best_slot = None
            best_score = -1
            
            for slot_start, slot_end in remaining_slots:
                # Check if block fits in this slot
                required_duration = timedelta(minutes=block.duration_minutes)
                if slot_start + required_duration <= slot_end:
                    # Calculate score for this placement
                    new_start = slot_start
                    score = self._score_event_placement(block, new_start)
                    
                    if score > best_score:
                        best_score = score
                        best_slot = (slot_start, slot_end, new_start)
            
            if best_slot:
                slot_start, slot_end, new_start = best_slot
                # Create optimized block
                new_end = new_start + timedelta(minutes=block.duration_minutes)
                optimized_block = TimeBlock(
                    start=new_start,
                    end=new_end,
                    event_id=block.event_id,
                    event_type=block.event_type,
                    priority=block.priority,
                    is_flexible=block.is_flexible
                )
                optimized_blocks.append(optimized_block)
                
                # Update remaining slots
                remaining_slots.remove((slot_start, slot_end))
                
                # Add remaining parts of the slot back
                if new_start > slot_start:
                    remaining_slots.append((slot_start, new_start))
                if new_end < slot_end:
                    remaining_slots.append((new_end, slot_end))
            else:
                # Keep original placement if no better slot found
                optimized_blocks.append(block)
        
        return optimized_blocks
    
    def _add_buffers_and_breaks(self, blocks: List[TimeBlock], date: datetime) -> List[TimeBlock]:
        """Add buffer times and breaks between events."""
        if not blocks:
            return blocks
        
        final_blocks = []
        
        for i, block in enumerate(blocks):
            final_blocks.append(block)
            
            # Add buffer/break after this block (except for the last one)
            if i < len(blocks) - 1:
                next_block = blocks[i + 1]
                gap_duration = (next_block.start - block.end).total_seconds() / 60
                
                # Add break if gap is too small or if needed between intensive tasks
                if (gap_duration < 15 and 
                    block.event_type in [EventType.MEETING, EventType.TASK] and
                    next_block.event_type in [EventType.MEETING, EventType.TASK]):
                    
                    break_start = block.end
                    break_end = break_start + timedelta(minutes=self.break_duration)
                    
                    if break_end <= next_block.start:
                        break_block = TimeBlock(
                            start=break_start,
                            end=break_end,
                            event_type=EventType.BREAK,
                            priority=Priority.LOW,
                            is_flexible=False
                        )
                        final_blocks.append(break_block)
        
        return final_blocks
    
    def _timeblocks_to_events(self, blocks: List[TimeBlock]) -> List[Dict[str, Any]]:
        """Convert TimeBlock objects back to events format."""
        events = []
        for block in blocks:
            event = {
                'start': {'dateTime': block.start.isoformat()},
                'end': {'dateTime': block.end.isoformat()},
                'summary': f'{block.event_type.value.title()}',
                'event_type': block.event_type.value,
                'priority': block.priority.value,
                'is_flexible': block.is_flexible
            }
            
            if block.event_id:
                event['id'] = block.event_id
            
            events.append(event)
        
        return events
    
    def _parse_event_times(self, event: Dict[str, Any]) -> Tuple[datetime, datetime]:
        """Parse event start and end times."""
        start = event.get('start', {})
        end = event.get('end', {})
        
        if isinstance(start, dict):
            if 'dateTime' in start:
                start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
            else:
                start_time = datetime.fromisoformat(start.get('date', ''))
        else:
            start_time = start if isinstance(start, datetime) else datetime.fromisoformat(str(start))
        
        if isinstance(end, dict):
            if 'dateTime' in end:
                end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
            else:
                end_time = datetime.fromisoformat(end.get('date', ''))
        else:
            end_time = end if isinstance(end, datetime) else datetime.fromisoformat(str(end))
        
        return start_time, end_time
    
    def _count_consecutive_meetings(self, meetings: List[TimeBlock]) -> int:
        """Count maximum consecutive meetings."""
        if len(meetings) <= 1:
            return len(meetings)
        
        meetings.sort(key=lambda x: x.start)
        max_consecutive = 1
        current_consecutive = 1
        
        for i in range(1, len(meetings)):
            if meetings[i].start <= meetings[i-1].end + timedelta(minutes=15):
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 1
        
        return max_consecutive
    
    def _score_event_placement(self, block: TimeBlock, new_start: datetime) -> float:
        """Score an event placement based on energy levels and preferences."""
        hour = new_start.hour
        productivity = self.productivity_curve.get(hour, 0.5)
        
        base_score = productivity * 100
        
        # Bonus for high-priority tasks during high-energy times
        if block.priority == Priority.HIGH and productivity > 0.8:
            base_score += 20
        elif block.priority == Priority.LOW and productivity < 0.5:
            base_score += 10  # Low-priority tasks during low energy is fine
        
        # Penalty for meetings very early or very late
        if block.event_type == EventType.MEETING:
            if hour < 9 or hour > 17:
                base_score -= 20
        
        return base_score
    
    def _find_common_availability(self, 
                                participants_availability: List[List[Tuple[datetime, datetime]]],
                                duration_minutes: int) -> List[Tuple[datetime, datetime]]:
        """Find time slots where all participants are available."""
        if not participants_availability:
            return []
        
        # Start with first participant's availability
        common_slots = participants_availability[0].copy()
        
        # Intersect with each other participant's availability
        for participant_slots in participants_availability[1:]:
            new_common_slots = []
            
            for common_start, common_end in common_slots:
                for avail_start, avail_end in participant_slots:
                    # Find intersection
                    intersect_start = max(common_start, avail_start)
                    intersect_end = min(common_end, avail_end)
                    
                    if intersect_start < intersect_end:
                        # Check if intersection is long enough for the meeting
                        if (intersect_end - intersect_start).total_seconds() / 60 >= duration_minutes:
                            new_common_slots.append((intersect_start, intersect_end))
            
            common_slots = new_common_slots
        
        return common_slots
    
    def _score_meeting_slot(self, slot_start: datetime, preferences: Dict[str, Any]) -> float:
        """Score a meeting time slot based on preferences."""
        score = 50.0  # Base score
        hour = slot_start.hour
        
        # Avoid early morning if preference is set
        if preferences.get('avoid_early_morning', True) and hour < 9:
            score -= 20
        
        # Avoid lunch time
        if preferences.get('avoid_lunch_time', True) and 12 <= hour <= 13:
            score -= 15
        
        # Prefer morning meetings
        if preferences.get('prefer_morning', False) and 9 <= hour <= 11:
            score += 15
        
        # General productivity curve
        productivity = self.productivity_curve.get(hour, 0.5)
        score += productivity * 30
        
        return score
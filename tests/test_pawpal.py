"""
PawPal+ — Automated test suite  (tests/test_pawpal.py)

Run with:  python -m pytest tests/ -v
"""

import pytest
from datetime import date, timedelta
from pawpal_system import Owner, Pet, Task, Scheduler, DailyPlan, TIME_SLOTS


# ── Fixtures / helpers ─────────────────────────────────────────────────────────

TODAY = date.today()


def task(
    title="Walk",
    duration_minutes=30,
    priority="High",
    category="Walk",
    due_time="",
    frequency="Once",
    due_date=None,
    notes="",
) -> Task:
    return Task(
        title=title,
        duration_minutes=duration_minutes,
        priority=priority,
        category=category,
        due_time=due_time,
        frequency=frequency,
        due_date=due_date or TODAY,
        notes=notes,
    )


def make_owner(minutes: int = 120, prefers_morning: bool = False) -> Owner:
    return Owner(name="Alex", available_minutes=minutes, prefers_morning=prefers_morning)


def make_pet(name: str = "Buddy") -> Pet:
    return Pet(name=name, species="Dog")


def make_plan(tasks, minutes: int = 120, target_date=None) -> DailyPlan:
    """Helper: create an owner+pet, attach tasks, build and return a DailyPlan."""
    owner = make_owner(minutes)
    pet   = make_pet()
    owner.add_pet(pet)
    for t in tasks:
        pet.add_task(t)
    return Scheduler().build_daily_plan(owner, target_date or TODAY)


# ══════════════════════════════════════════════════════════════════════════════
# Task — priority_score
# ══════════════════════════════════════════════════════════════════════════════

class TestPriorityScore:
    def test_high_returns_1(self):
        assert task(priority="High").priority_score() == 1

    def test_medium_returns_2(self):
        assert task(priority="Medium").priority_score() == 2

    def test_low_returns_3(self):
        assert task(priority="Low").priority_score() == 3

    def test_ordering_high_before_low(self):
        assert task(priority="High").priority_score() < task(priority="Low").priority_score()


# ══════════════════════════════════════════════════════════════════════════════
# Task — mark_complete and recurrence
# ══════════════════════════════════════════════════════════════════════════════

class TestTaskMarkComplete:
    def test_sets_completed_true(self):
        t = task(frequency="Once")
        t.mark_complete()
        assert t.completed is True

    def test_once_returns_none(self):
        assert task(frequency="Once").mark_complete() is None

    def test_daily_returns_new_task(self):
        t = task("Walk", frequency="Daily", due_date=TODAY)
        nxt = t.mark_complete()
        assert nxt is not None
        assert nxt.completed is False

    def test_daily_next_due_date_is_tomorrow(self):
        t = task(frequency="Daily", due_date=TODAY)
        nxt = t.mark_complete()
        assert nxt.due_date == TODAY + timedelta(days=1)

    def test_weekly_next_due_date_is_seven_days(self):
        t = task(frequency="Weekly", due_date=TODAY)
        nxt = t.mark_complete()
        assert nxt.due_date == TODAY + timedelta(days=7)

    def test_recurring_copy_preserves_title_and_duration(self):
        t = task("Morning walk", duration_minutes=30, frequency="Daily", notes="Leash")
        nxt = t.mark_complete()
        assert nxt.title           == "Morning walk"
        assert nxt.duration_minutes == 30
        assert nxt.notes           == "Leash"

    def test_recurring_copy_is_distinct_object(self):
        t   = task(frequency="Daily")
        nxt = t.mark_complete()
        assert nxt is not t


# ══════════════════════════════════════════════════════════════════════════════
# Pet — task management
# ══════════════════════════════════════════════════════════════════════════════

class TestPet:
    def test_add_task_increases_count(self):
        pet = make_pet()
        pet.add_task(task("Walk"))
        assert len(pet.tasks) == 1

    def test_remove_task_by_index(self):
        pet = make_pet()
        pet.add_task(task("Walk"))
        pet.remove_task(0)
        assert len(pet.tasks) == 0

    def test_remove_task_removes_correct_item(self):
        pet = make_pet()
        pet.add_task(task("Walk"))
        pet.add_task(task("Feed"))
        pet.remove_task(0)
        assert pet.tasks[0].title == "Feed"

    def test_update_task_replaces_at_index(self):
        pet = make_pet()
        pet.add_task(task("Old"))
        pet.update_task(0, task("New"))
        assert pet.tasks[0].title == "New"

    def test_mark_task_complete_delegates_to_task(self):
        pet = make_pet()
        pet.add_task(task("Walk", frequency="Once"))
        result = pet.mark_task_complete(0)
        assert pet.tasks[0].completed is True
        assert result is None   # Once task returns None

    def test_mark_task_complete_daily_returns_next(self):
        pet = make_pet()
        pet.add_task(task("Walk", frequency="Daily"))
        nxt = pet.mark_task_complete(0)
        assert nxt is not None
        assert nxt.completed is False


# ══════════════════════════════════════════════════════════════════════════════
# Owner — pet and task management
# ══════════════════════════════════════════════════════════════════════════════

class TestOwner:
    def test_add_pet(self):
        owner = make_owner()
        owner.add_pet(make_pet("Buddy"))
        assert len(owner.pets) == 1

    def test_get_pet_returns_correct_pet(self):
        owner = make_owner()
        buddy = make_pet("Buddy")
        owner.add_pet(buddy)
        assert owner.get_pet("Buddy") is buddy

    def test_get_pet_returns_none_when_missing(self):
        owner = make_owner()
        assert owner.get_pet("Ghost") is None

    def test_get_all_tasks_returns_tuples(self):
        owner = make_owner()
        pet   = make_pet()
        owner.add_pet(pet)
        pet.add_task(task("Walk"))
        result = owner.get_all_tasks()
        assert len(result) == 1
        assert result[0][0] is pet
        assert result[0][1].title == "Walk"

    def test_get_all_tasks_multiple_pets(self):
        owner = make_owner()
        buddy = make_pet("Buddy")
        luna  = make_pet("Luna")
        owner.add_pet(buddy)
        owner.add_pet(luna)
        buddy.add_task(task("Walk"))
        luna.add_task(task("Feed"))
        luna.add_task(task("Play"))
        assert len(owner.get_all_tasks()) == 3

    def test_get_all_tasks_empty(self):
        assert make_owner().get_all_tasks() == []


# ══════════════════════════════════════════════════════════════════════════════
# DailyPlan — total_minutes
# ══════════════════════════════════════════════════════════════════════════════

class TestDailyPlanTotalMinutes:
    def test_total_minutes_empty_plan(self):
        p = make_plan([])
        assert p.total_minutes() == 0

    def test_total_minutes_single_task(self):
        p = make_plan([task(duration_minutes=25)])
        assert p.total_minutes() == 25

    def test_total_minutes_multiple_tasks(self):
        tasks = [task(f"T{i}", duration_minutes=10) for i in range(4)]
        p = make_plan(tasks, minutes=120)
        assert p.total_minutes() == 40

    def test_total_minutes_never_exceeds_available(self):
        tasks = [task(f"T{i}", duration_minutes=20) for i in range(10)]
        p = make_plan(tasks, minutes=60)
        assert p.total_minutes() <= 60


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — build_daily_plan basics
# ══════════════════════════════════════════════════════════════════════════════

class TestSchedulerBasics:
    def test_empty_tasks_empty_plan(self):
        p = make_plan([])
        assert p.scheduled_tasks == []
        assert p.skipped_tasks   == []

    def test_single_task_scheduled(self):
        p = make_plan([task("Walk", duration_minutes=20)])
        assert len(p.scheduled_tasks) == 1
        assert p.scheduled_tasks[0].task.title == "Walk"

    def test_completed_tasks_excluded(self):
        t = task("Done", duration_minutes=20, priority="High")
        t.completed = True
        p = make_plan([t])
        assert len(p.scheduled_tasks) == 0

    def test_future_due_date_excluded(self):
        t = task("Future", due_date=TODAY + timedelta(days=5))
        p = make_plan([t])
        assert len(p.scheduled_tasks) == 0

    def test_today_due_date_included(self):
        t = task("Today", due_date=TODAY)
        p = make_plan([t])
        assert len(p.scheduled_tasks) == 1

    def test_past_due_date_included(self):
        t = task("Overdue", due_date=TODAY - timedelta(days=1))
        p = make_plan([t])
        assert len(p.scheduled_tasks) == 1

    def test_plan_holds_reference_to_owner(self):
        owner = make_owner(60)
        pet   = make_pet()
        owner.add_pet(pet)
        pet.add_task(task())
        p = Scheduler().build_daily_plan(owner, TODAY)
        assert p.owner is owner


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — priority ordering
# ══════════════════════════════════════════════════════════════════════════════

class TestPriority:
    def test_high_beats_low_when_only_one_fits(self):
        tasks = [task("Low",  50, "Low"), task("High", 50, "High")]
        p = make_plan(tasks, minutes=60)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "High" in titles
        assert "Low"  not in titles

    def test_high_beats_medium_when_tight(self):
        tasks = [task("Med", 60, "Medium"), task("High", 60, "High")]
        p = make_plan(tasks, minutes=60)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "High" in titles
        assert "Med"  not in titles

    def test_medium_beats_low_when_tight(self):
        tasks = [task("Low", 60, "Low"), task("Med", 60, "Medium")]
        p = make_plan(tasks, minutes=60)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "Med" in titles
        assert "Low" not in titles

    def test_all_high_scheduled_before_low(self):
        tasks = [task("H1", 10, "High"), task("H2", 10, "High"), task("L1", 10, "Low")]
        p = make_plan(tasks, minutes=30)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "H1" in titles and "H2" in titles

    def test_shorter_task_first_among_equal_priority(self):
        tasks = [task("Long", 40, "High"), task("Short", 10, "High")]
        p = make_plan(tasks, minutes=120)
        assert p.scheduled_tasks[0].task.title == "Short"

    def test_low_scheduled_when_time_remains(self):
        tasks = [task("High", 20, "High"), task("Low", 20, "Low")]
        p = make_plan(tasks, minutes=60)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "Low" in titles


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — time slot assignment
# ══════════════════════════════════════════════════════════════════════════════

class TestTimeSlots:
    def test_morning_hour_maps_to_morning(self):
        p = make_plan([task(due_time="07:00")])
        assert p.scheduled_tasks[0].start_time == "07:00"

    def test_evening_hour_start_end_computed(self):
        p = make_plan([task(due_time="18:00", duration_minutes=30)])
        s = p.scheduled_tasks[0]
        assert s.start_time == "18:00"
        assert s.end_time   == "18:30"

    def test_no_due_time_assigns_a_slot_name(self):
        p = make_plan([task(due_time="")])
        s = p.scheduled_tasks[0]
        assert s.start_time in TIME_SLOTS

    def test_prefers_morning_routes_untimed_to_morning(self):
        owner = make_owner(120, prefers_morning=True)
        pet   = make_pet()
        owner.add_pet(pet)
        pet.add_task(task(due_time=""))
        p = Scheduler().build_daily_plan(owner, TODAY)
        assert p.scheduled_tasks[0].start_time == "Morning"

    def test_start_end_same_when_no_due_time(self):
        p = make_plan([task(due_time="")])
        s = p.scheduled_tasks[0]
        assert s.start_time == s.end_time


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — skipping behaviour
# ══════════════════════════════════════════════════════════════════════════════

class TestSkipping:
    def test_task_skipped_when_no_time(self):
        p = make_plan([task("Big", 100, "Low")], minutes=30)
        assert len(p.skipped_tasks) == 1
        assert "Big" in p.skipped_tasks[0]

    def test_skip_reason_is_string(self):
        p = make_plan([task("Big", 100, "Low")], minutes=30)
        assert isinstance(p.skipped_tasks[0], str)

    def test_zero_minutes_skips_everything(self):
        p = make_plan([task("T", 5, "High")], minutes=0)
        assert len(p.scheduled_tasks) == 0
        assert len(p.skipped_tasks)   == 1

    def test_high_priority_not_displaced_by_low(self):
        tasks = [task("L1", 30, "Low"), task("L2", 30, "Low"), task("H", 30, "High")]
        p = make_plan(tasks, minutes=60)
        titles = [s.task.title for s in p.scheduled_tasks]
        assert "H" in titles

    def test_scheduled_plus_skipped_equals_eligible_tasks(self):
        tasks = [task(f"T{i}", 25, "Medium") for i in range(6)]
        p = make_plan(tasks, minutes=60)
        assert len(p.scheduled_tasks) + len(p.skipped_tasks) == 6


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — sort_by_time
# ══════════════════════════════════════════════════════════════════════════════

class TestSortByTime:
    def _pet_tasks(self, tasks):
        pet = make_pet()
        for t in tasks:
            pet.add_task(t)
        return [(pet, t) for t in pet.tasks]

    def test_sorted_chronologically(self):
        pt = self._pet_tasks([
            task("Lunch",    due_time="12:00"),
            task("Morning",  due_time="07:00"),
            task("Evening",  due_time="19:00"),
        ])
        result = Scheduler().sort_by_time(pt)
        titles = [t.title for _, t in result]
        assert titles == ["Morning", "Lunch", "Evening"]

    def test_untimed_tasks_go_last(self):
        pt = self._pet_tasks([task("NoTime", due_time=""), task("Early", due_time="06:00")])
        result = Scheduler().sort_by_time(pt)
        assert result[-1][1].title == "NoTime"

    def test_empty_list_returns_empty(self):
        assert Scheduler().sort_by_time([]) == []


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — filter_tasks
# ══════════════════════════════════════════════════════════════════════════════

class TestFilterTasks:
    def _build(self, tasks):
        owner = make_owner()
        pet   = make_pet("Buddy")
        owner.add_pet(pet)
        for t in tasks:
            pet.add_task(t)
        return owner, Scheduler()

    def test_filter_pending(self):
        done = task("Done");  done.completed = True
        pend = task("Pend")
        owner, sched = self._build([done, pend])
        result = sched.filter_tasks(owner.get_all_tasks(), completed=False)
        assert len(result) == 1
        assert result[0][1].title == "Pend"

    def test_filter_completed(self):
        done = task("Done");  done.completed = True
        pend = task("Pend")
        owner, sched = self._build([done, pend])
        result = sched.filter_tasks(owner.get_all_tasks(), completed=True)
        assert len(result) == 1
        assert result[0][1].title == "Done"

    def test_filter_by_pet_name(self):
        owner = make_owner()
        buddy = make_pet("Buddy");  luna = make_pet("Luna")
        owner.add_pet(buddy);       owner.add_pet(luna)
        buddy.add_task(task("Walk"))
        luna.add_task(task("Feed"))
        result = Scheduler().filter_tasks(owner.get_all_tasks(), pet_name="Buddy")
        assert len(result) == 1
        assert result[0][1].title == "Walk"

    def test_filter_no_criteria_returns_all(self):
        owner, sched = self._build([task("A"), task("B"), task("C")])
        result = sched.filter_tasks(owner.get_all_tasks())
        assert len(result) == 3

    def test_filter_combined_pet_and_completed(self):
        owner = make_owner()
        buddy = make_pet("Buddy");  luna = make_pet("Luna")
        owner.add_pet(buddy);       owner.add_pet(luna)
        t_done = task("Walk");  t_done.completed = True
        buddy.add_task(t_done)
        buddy.add_task(task("Meds"))
        luna.add_task(task("Feed"))
        result = Scheduler().filter_tasks(
            owner.get_all_tasks(), pet_name="Buddy", completed=False
        )
        assert len(result) == 1
        assert result[0][1].title == "Meds"


# ══════════════════════════════════════════════════════════════════════════════
# Scheduler — detect_conflicts
# ══════════════════════════════════════════════════════════════════════════════

class TestDetectConflicts:
    def _pt(self, tasks):
        pet = make_pet()
        for t in tasks:
            pet.add_task(t)
        return [(pet, t) for t in pet.tasks]

    def test_no_conflicts_different_times(self):
        pt = self._pt([task("T1", due_time="07:00"), task("T2", due_time="08:00")])
        assert Scheduler().detect_conflicts(pt) == []

    def test_conflict_same_time(self):
        pt = self._pt([task("T1", due_time="07:00"), task("T2", due_time="07:00")])
        result = Scheduler().detect_conflicts(pt)
        assert len(result) == 1
        assert "T1" in result[0] and "T2" in result[0]

    def test_conflict_returns_strings(self):
        pt = self._pt([task("T1", due_time="07:00"), task("T2", due_time="07:00")])
        result = Scheduler().detect_conflicts(pt)
        assert all(isinstance(c, str) for c in result)

    def test_no_conflict_when_untimed(self):
        pt = self._pt([task("T1", due_time=""), task("T2", due_time="")])
        assert Scheduler().detect_conflicts(pt) == []

    def test_conflicts_appear_in_plan(self):
        p = make_plan([task("T1", due_time="07:00"), task("T2", due_time="07:00")])
        assert len(p.conflicts) == 1

    def test_empty_returns_empty(self):
        assert Scheduler().detect_conflicts([]) == []


# ══════════════════════════════════════════════════════════════════════════════
# DailyPlan — reasoning_summary
# ══════════════════════════════════════════════════════════════════════════════

class TestReasoningSummary:
    def test_contains_scheduled_title(self):
        p = make_plan([task("Walk", duration_minutes=20)])
        assert "Walk" in p.reasoning_summary()

    def test_contains_skipped_title(self):
        p = make_plan([task("BigTask", duration_minutes=200, priority="Low")], minutes=30)
        assert "BigTask" in p.reasoning_summary()

    def test_mentions_time_used(self):
        p = make_plan([task(duration_minutes=20)])
        assert "20" in p.reasoning_summary()

    def test_empty_plan_mentions_zero(self):
        assert "0" in make_plan([]).reasoning_summary()

    def test_conflict_mentioned_in_summary(self):
        p = make_plan([task("T1", due_time="07:00"), task("T2", due_time="07:00")])
        summary = p.reasoning_summary()
        assert "conflict" in summary.lower() or "07:00" in summary

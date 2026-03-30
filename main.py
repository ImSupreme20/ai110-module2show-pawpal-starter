# -*- coding: utf-8 -*-
"""
PawPal+ - CLI Demo Script  (main.py)

Demonstrates:
  - Creating Owners, Pets, and Tasks
  - Sorting tasks chronologically (sort_by_time)
  - Filtering by completion status and pet name (filter_tasks)
  - Detecting scheduling conflicts (detect_conflicts)
  - Building and printing a daily plan (build_daily_plan)
  - Recurring task behaviour (mark_complete / mark_task_complete)

Run with:  python main.py
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from datetime import date
from pawpal_system import Owner, Pet, Task, Scheduler, CATEGORY_ICONS

# ── ANSI colours ───────────────────────────────────────────────────────────────
RED    = "\033[91m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"
PRI_COLOR = {"High": RED, "Medium": YELLOW, "Low": GREEN}


def sep(w: int = 60) -> None:
    print("─" * w)


def print_task(t: Task, prefix: str = "  ") -> None:
    icon  = CATEGORY_ICONS.get(t.category, "📌")
    color = PRI_COLOR.get(t.priority, RESET)
    done  = " ✓" if t.completed else ""
    time  = f" [{t.due_time}]" if t.due_time else ""
    print(
        f"{prefix}{icon} {color}{t.priority:<6}{RESET}  "
        f"{t.duration_minutes:>3} min  {t.title}{time}{done}"
        + (f"  ({t.notes})" if t.notes else "")
    )


# ── Build the scenario ─────────────────────────────────────────────────────────

print(f"\n{BOLD}{'=' * 60}")
print("  PawPal+  --  Daily Care Planner  (CLI Demo)")
print(f"{'=' * 60}{RESET}\n")

today = date.today()

# Owner: Jordan, 120 minutes available, prefers morning
owner = Owner(name="Jordan", available_minutes=120, prefers_morning=True)

# ── Pet 1: Buddy (dog) ─────────────────────────────────────────────────────────
buddy = Pet(name="Buddy", species="Dog")
owner.add_pet(buddy)

buddy.add_task(Task("Morning walk",    30, "High",   "Walk",       due_time="07:00", frequency="Daily",  due_date=today))
buddy.add_task(Task("Breakfast",       10, "High",   "Feeding",    due_time="07:30", frequency="Daily",  due_date=today))
buddy.add_task(Task("Medication",       5, "High",   "Meds",       due_time="07:30", frequency="Daily",  due_date=today, notes="With food"))  # intentional conflict
buddy.add_task(Task("Puzzle toy",      20, "Medium", "Enrichment", frequency="Daily",  due_date=today))
buddy.add_task(Task("Evening walk",    30, "High",   "Walk",       due_time="18:00", frequency="Daily",  due_date=today))
buddy.add_task(Task("Dinner",          10, "High",   "Feeding",    due_time="18:30", frequency="Daily",  due_date=today))
buddy.add_task(Task("Brushing",        15, "Medium", "Grooming",   frequency="Weekly", due_date=today))
buddy.add_task(Task("Training: stay",  20, "Low",    "Enrichment", frequency="Once",   due_date=today, notes="5-min reps"))

# ── Pet 2: Luna (cat) ──────────────────────────────────────────────────────────
luna = Pet(name="Luna", species="Cat")
owner.add_pet(luna)

luna.add_task(Task("Feed Luna",   10, "High",   "Feeding",    due_time="08:00", frequency="Daily",  due_date=today))
luna.add_task(Task("Playtime",    15, "Medium", "Enrichment", frequency="Daily",  due_date=today))
luna.add_task(Task("Brush Luna",  10, "Low",    "Grooming",   frequency="Weekly", due_date=today))


scheduler = Scheduler()

# ── 1. All tasks sorted by time ────────────────────────────────────────────────
print(f"{BOLD}── All tasks (sorted by due_time) ──{RESET}")
for _, t in scheduler.sort_by_time(owner.get_all_tasks()):
    print_task(t)

# ── 2. Conflict detection ──────────────────────────────────────────────────────
print(f"\n{BOLD}── Conflict Detection ──{RESET}")
conflicts = scheduler.detect_conflicts(owner.get_all_tasks())
if conflicts:
    for c in conflicts:
        print(f"  ⚠️  {RED}CONFLICT{RESET}: {c}")
else:
    print("  ✅ No conflicts found.")

# ── 3. Build the daily plan ────────────────────────────────────────────────────
print(f"\n{BOLD}── Today's Schedule ──{RESET}")
plan = scheduler.build_daily_plan(owner, today)

SLOT_ICONS = {"Morning": "🌅", "Afternoon": "☀️", "Evening": "🌙"}
slot_map = {"Morning": [], "Afternoon": [], "Evening": []}

from pawpal_system import _SLOT_FOR_HOUR
for s in plan.scheduled_tasks:
    if s.start_time in slot_map:
        slot_map[s.start_time].append(s)
    else:
        try:
            h    = int(s.start_time.split(":")[0])
            slot = _SLOT_FOR_HOUR.get(h, "Morning")
        except (ValueError, IndexError):
            slot = "Morning"
        slot_map[slot].append(s)

for slot, items in slot_map.items():
    slot_min = sum(s.task.duration_minutes for s in items)
    print(f"\n  {SLOT_ICONS[slot]} {BOLD}{slot}{RESET}  ({slot_min} min)")
    sep(50)
    if items:
        for s in items:
            time_detail = f" [{s.start_time}→{s.end_time}]" if s.start_time not in slot_map else ""
            print_task(s.task, prefix="    ")
    else:
        print("    (no tasks)")

print(f"\n  {CYAN}Time used: {plan.total_minutes()} / {plan.owner.available_minutes} min{RESET}")

if plan.skipped_tasks:
    print(f"\n{BOLD}── Skipped ──{RESET}")
    for reason in plan.skipped_tasks:
        print(f"  ✗ {reason}")

# ── 4. Filter: High-priority pending tasks ────────────────────────────────────
print(f"\n{BOLD}── Filter: High-priority, pending ──{RESET}")
for _, t in scheduler.filter_tasks(owner.get_all_tasks(), completed=False):
    if t.priority == "High":
        print_task(t)

# ── 5. Filter: Buddy's tasks only ─────────────────────────────────────────────
print(f"\n{BOLD}── Filter: Buddy's tasks only ──{RESET}")
for _, t in scheduler.filter_tasks(owner.get_all_tasks(), pet_name="Buddy"):
    print_task(t)

# ── 6. Recurring task demonstration ───────────────────────────────────────────
print(f"\n{BOLD}── Recurring Task Demo (mark_task_complete) ──{RESET}")
print(f"  Task: '{buddy.tasks[0].title}'  |  due_date: {buddy.tasks[0].due_date}  |  completed: {buddy.tasks[0].completed}")

next_task = buddy.mark_task_complete(0)   # marks buddy.tasks[0] complete via Pet method
print(f"  After mark_task_complete(0) → completed: {buddy.tasks[0].completed}")

if next_task:
    buddy.add_task(next_task)
    print(
        f"  ✅ New recurrence queued: '{next_task.title}' "
        f"due {next_task.due_date}  (completed: {next_task.completed})"
    )
else:
    print("  One-off task — no recurrence created.")

# ── 7. Completed task filter ───────────────────────────────────────────────────
print(f"\n{BOLD}── Completed Tasks ──{RESET}")
done = scheduler.filter_tasks(owner.get_all_tasks(), completed=True)
if done:
    for _, t in done:
        print_task(t)
else:
    print("  (none)")

print(f"\n{BOLD}{'=' * 60}{RESET}")
print("  Demo complete! Run:  streamlit run app.py")
print(f"{BOLD}{'=' * 60}{RESET}\n")

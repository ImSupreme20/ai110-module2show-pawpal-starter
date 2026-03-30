# 🐾 PawPal+

> A smart daily pet care planner built with Python + Streamlit.

PawPal+ helps a busy pet owner stay consistent with their pet's care routine. It tracks tasks (walks, feeding, meds, enrichment, grooming), considers the owner's daily time budget and each task's priority, and generates an optimized daily schedule — with clear reasoning for every decision.

---

## 📸 Demo

<!-- Replace this with a screenshot after running the app -->
<a href="demo_screenshot.png" target="_blank">
  <img src="demo_screenshot.png" title="PawPal+ App" width="800" alt="PawPal+ App" />
</a>

---

## 🗂️ Project Structure

```
pawpal_system.py     ← Core logic: Owner, Pet, Task, Scheduler, DailyPlan
app.py               ← Streamlit UI (3 tabs: Owner & Pet / Tasks / Daily Plan)
main.py              ← CLI demo script (run to see all features in the terminal)
tests/
  test_pawpal.py     ← Automated test suite (50 tests, pytest)
README.md
reflection.md
```

---

## 🧩 System Architecture (UML)

```mermaid
classDiagram
    class Task {
        +title: str
        +due_time: str
        +duration_minutes: int
        +priority: str
        +category: str
        +frequency: str
        +due_date: date
        +completed: bool
        +priority_score() int
        +mark_complete() Task
    }
    class Pet {
        +name: str
        +species: str
        +tasks: list[Task]
        +add_task(task) None
        +remove_task(task_index) None
        +update_task(task_index, updated_task) None
        +mark_task_complete(task_index) Task
    }
    class Owner {
        +name: str
        +available_minutes: int
        +prefers_morning: bool
        +pets: list[Pet]
        +add_pet(pet) None
        +get_pet(pet_name) Pet
        +get_all_tasks() list[tuple[Pet, Task]]
    }
    class ScheduledTask {
        +pet_name: str
        +task: Task
        +start_time: str
        +end_time: str
        +reason: str
    }
    class DailyPlan {
        +owner: Owner
        +scheduled_tasks: list[ScheduledTask]
        +skipped_tasks: list[str]
        +conflicts: list[str]
        +total_minutes() int
    }
    class Scheduler {
        +sort_by_time(pet_tasks) list[tuple[Pet, Task]]
        +filter_tasks(pet_tasks, pet_name, completed) list[tuple[Pet, Task]]
        +detect_conflicts(pet_tasks) list[str]
        +build_daily_plan(owner, target_date) DailyPlan
        -_build_reason(task, pet, owner) str
    }
    Owner --> Pet
    Pet --> Task
    DailyPlan --> Owner
    DailyPlan --> ScheduledTask
    ScheduledTask --> Task
    Scheduler ..> Owner
    Scheduler ..> Pet
    Scheduler ..> Task
    Scheduler ..> DailyPlan
```

---

## ✨ Features

### Core
- **Owner & Pet profiles** — enter your name, available daily minutes, and your pet's details
- **Task management** — add, edit, and remove care tasks with duration, priority, category, preferred time slot, and optional scheduled time (HH:MM)
- **Daily plan generation** — generates a schedule and clearly explains every decision
- **Completed task tracking** — mark tasks as done from the schedule view

### Smarter Scheduling

| Feature | Description |
|---|---|
| **Priority-first scheduling** | Tasks are sorted High → Medium → Low before greedy inclusion. A High-priority 5-min medication is scheduled before a Low-priority 30-min training session. |
| **Sort by time** | `Scheduler.sort_by_time()` orders all tasks chronologically by their HH:MM attribute using a lambda key on the time string. |
| **Filtering** | `Scheduler.filter_tasks()` filters by completion status, priority level, or owning pet name. |
| **Conflict detection** | `Scheduler.detect_conflicts()` flags any two tasks sharing the same HH:MM scheduled time. Warnings appear in both the Tasks tab and the Daily Plan. |
| **Recurring tasks** | `Task.mark_complete()` returns a fresh copy of the task (not completed) for Daily and Weekly tasks. Clicking "✓ Done" in the app automatically queues the next occurrence. |
| **Balanced slot assignment** | "Anytime" tasks are assigned to the slot with the fewest accumulated minutes, spreading workload evenly across Morning / Afternoon / Evening. |

---

## 🚀 How to Run

### Streamlit App
```bash
streamlit run app.py
```

### CLI Demo
```bash
python main.py
```

### Tests
```bash
python -m pytest tests/ -v
```

---

## 🧪 Testing PawPal+

Run the full test suite:
```bash
python -m pytest tests/ -v
```

The suite covers:

| Category | What's tested |
|---|---|
| `Task.mark_complete()` | Once returns None; Daily/Weekly return a fresh copy with correct attributes |
| `Pet` task management | add_task, remove_task, edge cases |
| `Owner` multi-pet access | get_all_tasks flattens all pets correctly |
| Scheduling basics | Empty plan, single task, total_minutes accuracy |
| Priority ordering | High beats Medium beats Low when time is tight |
| Time slot assignment | Preferred slots respected; HH:MM overrides preferred_time |
| Skipping behavior | Tasks skipped when budget exhausted; zero-minute edge case |
| `sort_by_time` | Chronological order; untimed tasks last |
| `filter_tasks` | By status, priority, and pet name (including combined filters) |
| `detect_conflicts` | Same-time conflicts flagged; no false positives |
| `reasoning_summary` | Contains task names, time used, conflict warnings |

**Confidence level: ★★★★★ (5/5)**

50 tests, 0 failures. All core scheduling behaviors — including edge cases like zero available time, duplicate priorities, and recurring task generation — are verified.

---

## 📦 Dependencies

```
streamlit
pytest
```

Install with:
```bash
pip install streamlit pytest
```

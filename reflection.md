# PawPal+ — Reflection

## Phase 1: System Design

### Three Core User Actions
Before writing any code, I identified the three actions a pet owner must be able to perform:

1. **Add their pet** — enter the pet's name, species, age, and any special needs so the planner understands the animal it is working with.
2. **Add and manage care tasks** — describe each activity (e.g., "Morning walk") with a duration, priority level, preferred time of day, and optionally a specific HH:MM time. This gives the system the raw material it needs to build a schedule.
3. **Generate and view a daily care plan** — press one button to receive a prioritized, time-slot-organised schedule with a plain-English explanation of why each task was included or skipped.

---

### 1a. Initial Design

I identified four main classes:

| Class | Responsibility |
|---|---|
| `Task` | Represents a single care activity. Holds the data the scheduler needs: name, duration, priority, category, time, frequency, and completion status. Also responsible for producing its own next occurrence (`mark_complete`). |
| `Pet` | Stores pet metadata and owns the pet's task list. Responsible for adding and removing tasks — this keeps task management close to the pet it belongs to. |
| `Owner` | Aggregates all pets and exposes a flat task list (`get_all_tasks`). Holds the day's available time budget. |
| `Scheduler` | The system's "brain." Receives an `Owner`, reads all tasks, and exposes four operations: sorting, filtering, conflict detection, and plan generation. |

The key design decision was making `Pet` own its tasks (rather than a global task list) so that multi-pet households work naturally and filtering "tasks for pet X" is straightforward.

---

### 1b. Design Changes

During implementation I made three meaningful changes from the initial sketch:

1. **`Task` gained a `time` field (HH:MM string).** My original design only had a `preferred_time` slot (Morning / Afternoon / Evening). Adding a specific clock time was necessary for conflict detection (two tasks can't share `07:30`) and for `sort_by_time` to produce a useful chronological order.

2. **`Scheduler._assign_slot` respects the HH:MM time first.** I originally planned to only use `preferred_time`. Once `time` was added, I updated `_assign_slot` to derive the slot from the hour (e.g., hour 7 → Morning) before falling back to `preferred_time` or the least-loaded slot. This made the slot assignment more accurate without complicating the API.

3. **`DailyPlan` gained a `conflicts` field.** I initially planned to run conflict detection as a separate method call. Moving the result into the plan object made the Streamlit UI cleaner — the plan already contains everything needed to render all warnings in one place.

---

## Phase 4: Algorithmic Tradeoffs

### 2b. Tradeoffs

**Priority-first greedy scheduling vs. globally optimal packing**

The scheduler uses a greedy algorithm: sort by priority (then duration), then include tasks in order until the time budget is exhausted. This is simple, predictable, and fast — but it is not globally optimal. A bin-packing algorithm could sometimes fit more total tasks within the budget, but:

- It is significantly more complex to implement and explain.
- For pet care (typically 5–15 tasks per day), the greedy approach performs well in practice.
- The priority guarantee — High tasks always go in before Low — is more important to a pet owner than squeezing every last minute.

**Exact time-match conflict detection vs. overlap detection**

`detect_conflicts` flags tasks that share the *same* HH:MM start time, not tasks whose time windows *overlap*. For example, a 30-minute walk at 07:00 and a 10-minute feeding at 07:15 would not be flagged, even though they technically overlap.

- Overlap detection would require computing end times and checking interval intersections — more code and more user-facing complexity.
- In pet care, tasks are usually sequential (owner finishes one, starts the next), so exact-time conflicts (two tasks explicitly set to the same moment) are the most likely user error.
- This is documented as a known limitation: the scheduler assumes tasks are sequential within a slot.

**"Anytime" balancing strategy**

When a task has no time preference, the scheduler assigns it to the slot with the fewest accumulated minutes. This spreads tasks across the day, but it ignores natural clustering (e.g., a second walk might pair better with the first). A more sophisticated approach would consider task *type* when co-locating, but this would add complexity without a clear user benefit for most households.

---

## Phase 6: AI Strategy and Reflection

### Which Copilot / AI features were most effective?

The most valuable AI interactions fell into two categories:

1. **Design-phase brainstorming** — Asking the AI to generate a class skeleton from a plain-English description of the system surfaced attribute names and method stubs I hadn't fully thought through (e.g., `mark_complete` returning `Optional[Task]` for recurrence). This shortened the "blank page" phase considerably.

2. **Test generation** — Using the "Generate tests" action on a completed method gave a first draft of happy-path tests quickly. I then extended those drafts to cover edge cases (zero minutes available, duplicate priorities, HH:MM slot derivation) that the AI hadn't included. The AI gave me volume; I gave the tests meaning.

### One AI suggestion I rejected

When I asked for help implementing `detect_conflicts`, the AI suggested checking for overlapping durations (start time + duration > next task's start time). This was technically more correct than exact-match detection, but it required every task to have a set HH:MM time and introduced complex interval arithmetic. I rejected it in favour of the simpler exact-match approach and documented the tradeoff in section 2b. The AI's version was harder to test, harder to explain to a user, and solved a problem most users won't encounter.

### How did separate chat sessions help?

I used separate sessions for (1) initial class design, (2) scheduling algorithm, and (3) test generation. This prevented earlier context from polluting later decisions — the test-generation session didn't "know" about the design debates from session 1, so it generated tests against the *final* API rather than an intermediate one. It also made it easier to evaluate each AI suggestion in isolation.

### The role of the human architect

AI tools accelerated every phase of this project, but they did not replace judgment. The AI generated code; I decided *what to build* and *why*. The most important decisions — what tradeoffs to accept, what to leave out, how to structure the reasoning summary for a non-technical user — required understanding the scenario, not just the code. Working with AI effectively meant staying in the role of lead architect: setting the requirements, reviewing every suggestion critically, and taking ownership of the final design.

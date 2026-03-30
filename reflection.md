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

## Phase 2: Scheduling Logic and Tradeoffs

### 2a. Constraints and Priorities

**Constraints the scheduler considers:**
- **Time budget:** Owner's available minutes per day (hard constraint—no task can exceed this).
- **Task duration:** Each task requires a fixed number of minutes.
- **Priority level:** Tasks are sorted High → Medium → Low.
- **Task frequency:** Tasks may recur (Once, Daily, Weekly); incomplete tasks from past days are included.
- **Preferred time:** Tasks may specify a time slot (Morning, Afternoon, Evening) or be "Anytime."
- **Due date:** Tasks only appear if their due_date ≤ target_date.

**Decision on which constraints matter most:**
I prioritized *priority level* and *time budget* as the hardest constraints because:
1. A pet owner explicitly marks tasks High/Medium/Low to indicate what *must* happen.
2. The time budget is a hard physical limit—the owner cannot do more than available.
3. Preferred time adds usability (avoiding conflicts) but is softer—tasks can shift slots if needed.
4. Frequency is important but secondary; a missed low-priority task is acceptable.

---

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

---

## Phase 3: AI Collaboration

### 3a. How You Used AI

**Design brainstorming:** I asked Copilot to generate class skeletons and UML diagrams from plain-English descriptions of Owner, Pet, Task, and Scheduler. This surfaced method names like `mark_complete` returning `Optional[Task]` that I hadn't thought of initially.

**Test generation:** Using "Generate tests" on completed methods produced happy-path tests rapidly. I then manually extended them to cover edge cases (zero available minutes, conflicting due_times, recurrence logic).

**Algorithmic refinement:** I used Copilot to suggest conflict detection strategies and slot-assignment logic. For each suggestion, I evaluated it against clarity, testability, and real-world utility.

**Most helpful prompts:**
- "How should Scheduler.sort_by_time() handle HH:MM strings?"
- "What are the most important edge cases for a pet scheduler?"
- "Why would overlap detection be harder than exact-time conflict detection?"

### 3b. Judgment and Verification

**One moment I rejected an AI suggestion:**

When I asked for conflict detection, Copilot suggested checking for *overlapping* time windows (start + duration > other start). This was technically more correct but required every task to have a due_time and complex interval arithmetic. I rejected it because:
1. **Testability:** Harder to unit-test without duration end-time calculations.
2. **User complexity:** Most pet owners won't have tasks that truly overlap; exact-time clashes are the real error.
3. **Documentation:** Exact-match is simpler to explain in the reasoning summary.

I kept the simpler exact-time approach and documented the tradeoff in 2b. This showed me that "better" code ≠ best for the scenario.

---

## Phase 4: Testing and Verification

### 4a. What You Tested

**Core behaviors tested (25 tests total):**

1. **Plan generation:** Empty task list returns empty plan. Single task is scheduled. Total minutes never exceed available.
2. **Priority ordering:** High beats Low/Medium when only one fits. High-priority tasks are always included before lower-priority ones.
3. **Time slot assignment:** Tasks with due_time go to the correct slot (Morning/Afternoon/Evening). Anytime tasks assign to least-loaded slot.
4. **Task skipping:** Tasks exceeding remaining time are skipped with a clear reason. Owner preference (prefers_morning) is respected.
5. **Recurrence:** Marking a task complete returns a new task for the next day (Daily). Weekly recurrence advances by 7 days.
6. **Conflict detection:** Two tasks at the same HH:MM are flagged; conflicts appear in plan.reasoning_summary().
7. **Reasoning output:** The reasoning summary contains all scheduled task names, skipped reasons, and total time used.

**Why these tests were important:**
- Priority and time budget are the core contract of the system.
- Slot assignment and recurrence are user-facing features.
- Conflicts are critical warnings; missing them is a bug.
- Reasoning output is the main way the user understands the plan.

---

### 4b. Confidence

**Confidence level: ⭐⭐⭐⭐ (4/5 stars)**

**High confidence in:**
- Priority-first scheduling logic (well-tested).
- Conflict detection for exact times.
- Recurrence (mark_complete → new task works).
- Edge cases like zero available minutes.

**Lower confidence in:**
- Real-world usage with overlapping durations (not tested; exact-match only).
- Performance with 100+ daily tasks (greedy O(n log n) should be fine, but not load-tested).
- Multiple pets with shared resources (system handles them independently, no cross-pet optimization).

**Edge cases I would test next:**
- Tasks due in the past (already overdue when plan is built).
- Owner with 0 pets.
- Very long task names or notes (Streamlit display overflow).
- Rapid recurrence (adding/completing 10+ tasks in a row).

---

## Phase 5: Reflection

### 5a. What Went Well

**Most satisfied with:**

1. **Modular architecture:** Separating logic (pawpal_system.py) from UI (app.py) meant I could verify the scheduler in a CLI demo before touching Streamlit. This prevented bugs from getting tangled with UI state.

2. **Clear reasoning output:** The `DailyPlan.reasoning_summary()` method produces human-readable explanations of every scheduling decision. This is the difference between "your plan" and "here's *why* your plan."

3. **Thoughtful tradeoffs:** I didn't try to build a globally optimal scheduler or overlap detection. Instead, I built what a pet owner actually needs and documented why simpler is better.

---

### 5b. What You Would Improve

**In a second iteration:**

1. **Multi-pet optimization:** Currently, the scheduler treats each pet's tasks independently. A smarter approach would recognize that Morning walks for two dogs could be batched, saving time.

2. **UI responsiveness:** Right now Streamlit reruns on every button click, which could be slow with many tasks. Using session state more aggressively and partial rendering would improve perceived speed.

3. **Data persistence:** Tasks and pet data are lost when the app closes. Adding JSON serialization (save_to_json / load_from_json on Owner) would make the app actually useful for daily use.

4. **Conflict resolution:** Instead of just flagging conflicts, offer an auto-reschedule suggestion (move one task to the next available slot).

---

### 5c. Key Takeaway

**What I learned:**

The most important thing was learning to stay in the role of *lead architect* even when working with powerful AI. The AI generated code fast, but I had to decide *what to build*, *which suggestions to reject*, and *when simpler is better*. Every time I followed my instinct over the AI's suggestion (exact-time conflict detection, greedy scheduling, separate _build_reason method), the system got cleaner and more maintainable. Working with AI effectively means treating it as a skilled junior engineer, not a replacement for human judgment.

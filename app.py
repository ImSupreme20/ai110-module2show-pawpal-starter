"""PawPal+ — Streamlit UI  (app.py)"""

import streamlit as st
from datetime import date
from pawpal_system import (
    Owner, Pet, Task, Scheduler,
    TIME_SLOTS, TIME_RANGES, CATEGORY_ICONS,
)

st.set_page_config(page_title="PawPal+", page_icon="🐾", layout="wide")

# ── Session state defaults ─────────────────────────────────────────────────────
_DEFAULTS = {
    "owner_name":      "",
    "owner_minutes":   120,
    "prefers_morning": False,
    "pet_name":        "",
    "pet_species":     "Dog",
    "tasks":           [],    # list of dicts
    "plan":            None,  # DailyPlan | None
    "profile_saved":   False,
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ── Helpers ────────────────────────────────────────────────────────────────────

def dict_to_task(d: dict) -> Task:
    due = d.get("due_date", date.today())
    if isinstance(due, str):
        due = date.fromisoformat(due)
    return Task(
        title=d["title"],
        duration_minutes=d["duration_minutes"],
        priority=d["priority"],
        category=d["category"],
        due_time=d.get("due_time", ""),
        frequency=d.get("frequency", "Once"),
        due_date=due,
        notes=d.get("notes", ""),
        completed=d.get("completed", False),
    )


def build_owner_and_pet() -> tuple[Owner, Pet]:
    owner = Owner(
        name=st.session_state.owner_name,
        available_minutes=st.session_state.owner_minutes,
        prefers_morning=st.session_state.prefers_morning,
    )
    pet = Pet(
        name=st.session_state.pet_name,
        species=st.session_state.pet_species,
    )
    owner.add_pet(pet)
    for d in st.session_state.tasks:
        pet.add_task(dict_to_task(d))
    return owner, pet


PRIORITY_BADGE = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
FREQ_BADGE     = {"Once": "1×", "Daily": "📅", "Weekly": "🗓️"}
SLOT_ICON      = {"Morning": "🌅", "Afternoon": "☀️", "Evening": "🌙"}

# ── Page header ────────────────────────────────────────────────────────────────
st.title("🐾 PawPal+")
st.caption("A smart daily care planner for your pet")

tab1, tab2, tab3 = st.tabs(["👤 Owner & Pet", "📋 Tasks", "📅 Daily Plan"])


# ══════════════════════════════════════════════════════════════════════════════
# Tab 1 — Owner & Pet Info
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    col_owner, col_pet = st.columns(2, gap="large")

    with col_owner:
        st.subheader("Owner Info")
        with st.form("owner_form"):
            owner_name = st.text_input(
                "Your name", value=st.session_state.owner_name
            )
            owner_minutes = st.slider(
                "Time available for pet care today (minutes)",
                min_value=15, max_value=480, step=15,
                value=st.session_state.owner_minutes,
            )
            st.caption(f"≈ {owner_minutes // 60}h {owner_minutes % 60}m")
            prefers_morning = st.checkbox(
                "I prefer to do pet tasks in the morning",
                value=st.session_state.prefers_morning,
            )
            saved_owner = st.form_submit_button(
                "Save Owner Info", use_container_width=True
            )
        if saved_owner:
            st.session_state.owner_name      = owner_name
            st.session_state.owner_minutes   = owner_minutes
            st.session_state.prefers_morning = prefers_morning
            st.session_state.profile_saved   = True
            st.session_state.plan            = None
            st.success("Owner info saved!")

    with col_pet:
        st.subheader("Pet Info")
        _species = ["Dog", "Cat", "Bird", "Rabbit", "Reptile", "Other"]
        with st.form("pet_form"):
            pet_name    = st.text_input(
                "Pet's name", value=st.session_state.pet_name
            )
            pet_species = st.selectbox(
                "Species", _species,
                index=_species.index(st.session_state.pet_species),
            )
            saved_pet = st.form_submit_button(
                "Save Pet Info", use_container_width=True
            )
        if saved_pet:
            st.session_state.pet_name    = pet_name
            st.session_state.pet_species = pet_species
            st.session_state.profile_saved = True
            st.session_state.plan          = None
            st.success(f"{pet_name}'s info saved!")

    if (
        st.session_state.profile_saved
        and st.session_state.owner_name
        and st.session_state.pet_name
    ):
        morning_note = " (prefers morning tasks)" if st.session_state.prefers_morning else ""
        st.info(
            f"👋 Hi **{st.session_state.owner_name}**{morning_note}! "
            f"Planning care for **{st.session_state.pet_name}** "
            f"({st.session_state.pet_species}). "
            f"You have **{st.session_state.owner_minutes} minutes** today."
        )


# ══════════════════════════════════════════════════════════════════════════════
# Tab 2 — Task Management
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Manage Care Tasks")

    # ── Conflict warning ───────────────────────────────────────────────────────
    if st.session_state.owner_name and st.session_state.pet_name and st.session_state.tasks:
        owner, _pet = build_owner_and_pet()
        scheduler   = Scheduler()
        _conflicts  = scheduler.detect_conflicts(owner.get_all_tasks())
        if _conflicts:
            st.warning(
                f"⚠️ **{len(_conflicts)} time conflict(s) detected:**\n"
                + "\n".join(f"- {c}" for c in _conflicts)
            )

    # ── Add task form ──────────────────────────────────────────────────────────
    with st.expander("➕ Add a New Task", expanded=len(st.session_state.tasks) == 0):
        with st.form("add_task_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            task_title = c1.text_input("Task title", placeholder="e.g. Morning walk")
            task_cat   = c2.selectbox("Category", list(CATEGORY_ICONS.keys()))

            c3, c4, c5 = st.columns(3)
            task_dur   = c3.number_input(
                "Duration (min)", min_value=1, max_value=240, value=30
            )
            task_pri   = c4.selectbox("Priority", ["High", "Medium", "Low"])
            task_freq  = c5.selectbox("Frequency", ["Once", "Daily", "Weekly"])

            c6, c7 = st.columns(2)
            task_due_date = c6.date_input("Due date", value=date.today())
            use_time = c7.checkbox("Set specific time (HH:MM)?")

            task_due_time = ""
            if use_time:
                import datetime as _dt
                t_val = st.time_input("Scheduled time", value=_dt.time(8, 0))
                task_due_time = t_val.strftime("%H:%M")

            task_notes = st.text_input(
                "Notes (optional)", placeholder="e.g. Use harness, avoid stairs"
            )
            add_task = st.form_submit_button("Add Task", use_container_width=True)

        if add_task:
            if not task_title.strip():
                st.error("Please enter a task title.")
            else:
                st.session_state.tasks.append({
                    "title":            task_title.strip(),
                    "duration_minutes": int(task_dur),
                    "priority":         task_pri,
                    "category":         task_cat,
                    "due_time":         task_due_time,
                    "frequency":        task_freq,
                    "due_date":         task_due_date.isoformat(),
                    "notes":            task_notes.strip(),
                    "completed":        False,
                })
                st.session_state.plan = None
                st.success(f"Task **{task_title.strip()}** added!")

    # ── Sample tasks loader ────────────────────────────────────────────────────
    if not st.session_state.tasks:
        if st.button("📋 Load sample tasks (dog)"):
            today = date.today().isoformat()
            st.session_state.tasks = [
                {"title": "Morning walk",     "duration_minutes": 30, "priority": "High",   "category": "Walk",       "due_time": "07:00", "frequency": "Daily",  "due_date": today, "notes": "",               "completed": False},
                {"title": "Breakfast",        "duration_minutes": 10, "priority": "High",   "category": "Feeding",    "due_time": "07:30", "frequency": "Daily",  "due_date": today, "notes": "",               "completed": False},
                {"title": "Medication",       "duration_minutes":  5, "priority": "High",   "category": "Meds",       "due_time": "07:30", "frequency": "Daily",  "due_date": today, "notes": "With food",       "completed": False},
                {"title": "Puzzle toy",       "duration_minutes": 20, "priority": "Medium", "category": "Enrichment", "due_time": "",      "frequency": "Daily",  "due_date": today, "notes": "Rotate toys",    "completed": False},
                {"title": "Evening walk",     "duration_minutes": 30, "priority": "High",   "category": "Walk",       "due_time": "18:00", "frequency": "Daily",  "due_date": today, "notes": "",               "completed": False},
                {"title": "Dinner",           "duration_minutes": 10, "priority": "High",   "category": "Feeding",    "due_time": "18:30", "frequency": "Daily",  "due_date": today, "notes": "",               "completed": False},
                {"title": "Brushing",         "duration_minutes": 15, "priority": "Medium", "category": "Grooming",   "due_time": "",      "frequency": "Weekly", "due_date": today, "notes": "",               "completed": False},
                {"title": "Training session", "duration_minutes": 20, "priority": "Low",    "category": "Enrichment", "due_time": "",      "frequency": "Once",   "due_date": today, "notes": "Work on 'stay'", "completed": False},
            ]
            st.session_state.plan = None
            st.rerun()

    # ── Task list ──────────────────────────────────────────────────────────────
    if st.session_state.tasks:
        pending   = [t for t in st.session_state.tasks if not t.get("completed")]
        completed = [t for t in st.session_state.tasks if t.get("completed")]
        total_min = sum(t["duration_minutes"] for t in pending)

        st.markdown(
            f"**{len(pending)} pending task(s)** · {total_min} min needed · "
            f"{st.session_state.owner_minutes} min available"
            + (f" · ✅ {len(completed)} completed" if completed else "")
        )

        to_delete = None
        for i, t in enumerate(st.session_state.tasks):
            if t.get("completed"):
                continue
            icon  = CATEGORY_ICONS.get(t["category"], "📌")
            badge = PRIORITY_BADGE[t["priority"]]
            freq  = FREQ_BADGE.get(t.get("frequency", "Once"), "1×")
            with st.container(border=True):
                cols = st.columns([0.04, 0.30, 0.10, 0.12, 0.11, 0.11, 0.11, 0.11])
                cols[0].write(icon)
                label = f"**{t['title']}**"
                if t.get("notes"):
                    label += f"  \n_{t['notes']}_"
                cols[1].markdown(label)
                cols[2].write(f"{t['duration_minutes']} min")
                cols[3].write(f"{badge} {t['priority']}")
                cols[4].write(t["category"])
                cols[5].write(t.get("due_time") or "Flexible")
                cols[6].write(freq)
                if cols[7].button("🗑️", key=f"del_{i}", help="Remove task"):
                    to_delete = i

        if to_delete is not None:
            st.session_state.tasks.pop(to_delete)
            st.session_state.plan = None
            st.rerun()

        if completed:
            with st.expander(f"✅ {len(completed)} completed task(s)"):
                for t in completed:
                    icon = CATEGORY_ICONS.get(t["category"], "📌")
                    st.markdown(
                        f"- {icon} ~~{t['title']}~~ ({t['duration_minutes']} min)"
                    )
    else:
        st.info("No tasks yet — add one above or load the sample set.")


# ══════════════════════════════════════════════════════════════════════════════
# Tab 3 — Daily Plan
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Your Daily Care Plan")

    missing = []
    if not st.session_state.owner_name:
        missing.append("owner name (Tab 1)")
    if not st.session_state.pet_name:
        missing.append("pet name (Tab 1)")
    if not st.session_state.tasks:
        missing.append("at least one task (Tab 2)")

    if missing:
        st.warning(
            f"Complete the following before generating a plan: {', '.join(missing)}."
        )
    else:
        plan_date = st.date_input("Plan for date", value=date.today(), key="plan_date")

        if st.button("🗓️ Generate Daily Plan", type="primary", use_container_width=True):
            owner, _ = build_owner_and_pet()
            st.session_state.plan = Scheduler().build_daily_plan(owner, plan_date)

        plan = st.session_state.plan
        if plan is not None:

            # ── Conflict banner ────────────────────────────────────────────
            if plan.conflicts:
                st.warning(
                    f"⚠️ **{len(plan.conflicts)} scheduling conflict(s):**\n"
                    + "\n".join(f"- {c}" for c in plan.conflicts)
                    + "\n\nEdit task times in Tab 2 to resolve."
                )

            # ── Time budget metrics ────────────────────────────────────────
            used  = plan.total_minutes()
            avail = plan.owner.available_minutes
            c1, c2, c3 = st.columns(3)
            c1.metric("Scheduled",  f"{used} min")
            c2.metric("Available",  f"{avail} min")
            c3.metric("Remaining",  f"{avail - used} min")
            pct = min(used / avail, 1.0) if avail else 0
            st.progress(pct, text=f"{int(pct * 100)}% of daily time allocated")
            st.divider()

            # ── Schedule grouped by time slot ──────────────────────────────
            slot_map: dict = {s: [] for s in TIME_SLOTS}
            for s_item in plan.scheduled_tasks:
                slot_map[s_item.start_time].append(s_item)
                # Tasks with HH:MM start_time go in the derived slot
                if s_item.start_time not in TIME_SLOTS:
                    for slot in TIME_SLOTS:
                        if s_item.start_time < "12:00" and slot == "Morning":
                            slot_map[slot].append(s_item)
                            slot_map[s_item.start_time] = []
                            break
                        elif "12:00" <= s_item.start_time < "18:00" and slot == "Afternoon":
                            slot_map[slot].append(s_item)
                            slot_map[s_item.start_time] = []
                            break
                        elif s_item.start_time >= "18:00" and slot == "Evening":
                            slot_map[slot].append(s_item)
                            slot_map[s_item.start_time] = []
                            break

            # Rebuild slot_map cleanly using the slot assignment already in the plan
            slot_map = {s: [] for s in TIME_SLOTS}
            sched_obj = Scheduler()
            for s_item in plan.scheduled_tasks:
                # Determine display slot from start_time
                if s_item.start_time in TIME_SLOTS:
                    slot_map[s_item.start_time].append(s_item)
                else:
                    try:
                        h = int(s_item.start_time.split(":")[0])
                        from pawpal_system import _SLOT_FOR_HOUR
                        slot = _SLOT_FOR_HOUR.get(h, "Morning")
                    except (ValueError, IndexError):
                        slot = "Morning"
                    slot_map[slot].append(s_item)

            mark_done_target = None

            for slot in TIME_SLOTS:
                items     = slot_map[slot]
                slot_min  = sum(s.task.duration_minutes for s in items)
                header    = (
                    f"{SLOT_ICON[slot]} **{slot}** &nbsp; `{TIME_RANGES[slot]}`"
                    + (f"  —  {slot_min} min" if items else "")
                )
                st.markdown(header)

                if items:
                    for s in items:
                        icon  = CATEGORY_ICONS.get(s.task.category, "📌")
                        badge = PRIORITY_BADGE[s.task.priority]
                        freq  = FREQ_BADGE.get(s.task.frequency, "1×")
                        time_str = (
                            f" `{s.start_time}–{s.end_time}`"
                            if s.start_time not in TIME_SLOTS
                            else ""
                        )
                        with st.container(border=True):
                            left, right = st.columns([0.82, 0.18])
                            detail = (
                                f"{icon} **{s.task.title}** {badge} {freq}{time_str}  \n"
                                f"*{s.task.category}* · {s.task.duration_minutes} min"
                            )
                            if s.task.notes:
                                detail += f" · {s.task.notes}"
                            left.markdown(detail)
                            if right.button(
                                "✓ Done",
                                key=f"done_{s.task.title}_{slot}",
                                help="Mark as complete",
                            ):
                                mark_done_target = s.task.title
                else:
                    st.caption("_No tasks in this slot_")
                st.write("")

            # Process mark-complete outside render loop
            if mark_done_target:
                import copy
                for i, d in enumerate(st.session_state.tasks):
                    if d["title"] == mark_done_target and not d.get("completed"):
                        d["completed"] = True
                        if d.get("frequency") in ("Daily", "Weekly"):
                            new_d = copy.deepcopy(d)
                            new_d["completed"] = False
                            # Advance due_date
                            old_date = date.fromisoformat(d["due_date"])
                            days = 1 if d["frequency"] == "Daily" else 7
                            from datetime import timedelta
                            new_d["due_date"] = (old_date + timedelta(days=days)).isoformat()
                            st.session_state.tasks.append(new_d)
                        break
                st.session_state.plan = None
                st.rerun()

            # ── Skipped tasks ──────────────────────────────────────────────
            if plan.skipped_tasks:
                st.divider()
                with st.expander(
                    f"⚠️ {len(plan.skipped_tasks)} task(s) couldn't fit today"
                ):
                    for reason in plan.skipped_tasks:
                        st.markdown(f"- {reason}")
                    st.info(
                        "Increase your available time in Tab 1, "
                        "or remove lower-priority tasks to make room."
                    )

            # ── Reasoning ─────────────────────────────────────────────────
            st.divider()
            with st.expander("🧠 Why this plan? (Reasoning)"):
                st.markdown(plan.reasoning_summary())

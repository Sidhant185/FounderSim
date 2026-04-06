import random
from typing import Optional, Callable
from foundersim.state import (
    StartupState, Event, EventSeverity, Task, TaskStatus, TaskPriority, StartupPhase
)

# Phase-specific event pools
PHASE_EVENTS = {
    StartupPhase.MVP: [
        ("dev_delay", EventSeverity.MEDIUM,
         "A core feature is taking longer than expected. Sprint delayed.",
         {"progress_loss": 2.0}),
        ("cofounder_doubt", EventSeverity.LOW,
         "Co-founder is questioning the product direction. Team morale dipped.",
         {"morale_loss": 0.1}),
    ],
    StartupPhase.GROWTH: [
        ("user_complaints", EventSeverity.MEDIUM,
         "Users are flooding support with bug reports. Satisfaction dropping.",
         {"csat_loss": 0.1, "user_loss": 100}),
        ("server_crash", EventSeverity.CRITICAL,
         "Primary server crashed under increased load. Users experiencing downtime.",
         {"csat_loss": 0.15, "user_loss": 300}),
        ("competitor_launch", EventSeverity.HIGH,
         "A well-funded competitor just launched a similar product.",
         {"user_loss": 200, "growth_penalty": 0.005}),
    ],
    StartupPhase.SCALING: [
        ("hiring_crisis", EventSeverity.HIGH,
         "Top candidate rejected the offer. Talent acquisition stalled.",
         {"morale_loss": 0.05}),
        ("server_overload", EventSeverity.CRITICAL,
         "Infrastructure cannot handle current traffic. Emergency scaling needed.",
         {"csat_loss": 0.12, "user_loss": 500}),
        ("security_breach", EventSeverity.CRITICAL,
         "A data breach has been detected. Urgent response required.",
         {"csat_loss": 0.2, "user_loss": 1000, "budget_loss": 10000}),
    ],
    StartupPhase.HYPERGROWTH: [
        ("pr_crisis", EventSeverity.CRITICAL,
         "Negative press coverage is going viral. Brand reputation at stake.",
         {"csat_loss": 0.15, "user_loss": 5000}),
        ("investor_pressure", EventSeverity.HIGH,
         "Lead investors demanding aggressive revenue targets this quarter.",
         {"morale_loss": 0.1}),
        ("key_employee_quit", EventSeverity.HIGH,
         "A senior engineer just quit to join a competitor.",
         {"morale_loss": 0.15, "progress_loss": 3.0}),
        ("regulatory_inquiry", EventSeverity.MEDIUM,
         "Regulators are reviewing your data practices. Legal costs ahead.",
         {"budget_loss": 15000}),
    ],
}

# Universal events that can fire in any phase
UNIVERSAL_EVENTS = [
    ("employee_unavailable", EventSeverity.MEDIUM,
     "A team member called in sick unexpectedly.",
     {"absent_emp": True}),
    ("marketing_failure", EventSeverity.LOW,
     "A marketing campaign underperformed expectations.",
     {"revenue_loss": 500}),
    ("urgent_client_request", EventSeverity.HIGH,
     "A major client demands a custom feature immediately.",
     {"new_task": True}),
]


def generate_daily_event(state: StartupState) -> Optional[Event]:
    """Generates a phase-aware deterministic event based on seed + day."""
    rng = random.Random(state.random_seed + state.current_day)

    # Event probability scales with phase intensity
    base_chance = {
        StartupPhase.MVP: 0.10,
        StartupPhase.GROWTH: 0.18,
        StartupPhase.SCALING: 0.25,
        StartupPhase.HYPERGROWTH: 0.30,
    }.get(state.current_phase, 0.15)

    # Budget pressure raises chaos
    if state.company_state.budget < 20000:
        base_chance += 0.10

    if rng.random() > base_chance:
        return None

    # Build candidate pool: phase-specific + universal
    phase_pool = PHASE_EVENTS.get(state.current_phase, [])
    candidates = phase_pool + UNIVERSAL_EVENTS
    chosen = rng.choice(candidates)
    event_type, severity, description, impact = chosen

    # Resolve dynamic impacts
    resolved_impact = dict(impact)
    if resolved_impact.get("absent_emp"):
        members = list(state.team_members.keys())
        if members:
            resolved_impact["absent_emp"] = rng.choice(members)
        else:
            resolved_impact.pop("absent_emp")

    event_id = f"evt_{state.current_day}_{rng.randint(1000,9999)}"
    return Event(
        id=event_id,
        type=event_type,
        description=description,
        severity=severity,
        impact_on_state=resolved_impact,
    )


def apply_event_effects(state: StartupState, event: Event, id_gen: Callable[[str], str] = None) -> StartupState:
    """Applies event consequences to the simulation state."""
    cs = state.company_state
    impact = event.impact_on_state

    # Customer satisfaction loss
    cs.customer_satisfaction = max(0.0, cs.customer_satisfaction - impact.get("csat_loss", 0))

    # User loss
    cs.users = max(0, cs.users - impact.get("user_loss", 0))

    # Morale loss
    cs.team_morale = max(0.0, cs.team_morale - impact.get("morale_loss", 0))

    # Product progress loss
    cs.product_progress = max(0.0, cs.product_progress - impact.get("progress_loss", 0))

    # Budget loss
    cs.budget -= impact.get("budget_loss", 0)

    # Revenue loss
    cs.daily_revenue = max(0.0, cs.daily_revenue - impact.get("revenue_loss", 0))

    # Growth rate penalty
    cs.growth_rate = max(0.0, cs.growth_rate - impact.get("growth_penalty", 0))

    # Server crash blocks active tasks
    if event.type in ("server_crash", "server_overload"):
        for task in state.tasks.values():
            if task.status == TaskStatus.IN_PROGRESS:
                task.status = TaskStatus.BLOCKED

    # Employee unavailable
    if "absent_emp" in impact and isinstance(impact["absent_emp"], str):
        emp_id = impact["absent_emp"]
        if emp_id in state.team_members:
            state.team_members[emp_id].availability = "unavailable"
            for task in state.tasks.values():
                if task.assigned_to == emp_id:
                    task.assigned_to = None
                    task.status = TaskStatus.PENDING

    # Inject tasks based on event type
    if event.type == "server_crash":
        new_id = id_gen("crisis") if id_gen else f"crisis_srv_{state.current_day}"
        state.tasks[new_id] = Task(
            id=new_id, name="[CRISIS] Fix Server Outage", priority=TaskPriority.CRITICAL,
            deadline=state.current_day + 3, dependencies=[],
            impact={"customer_satisfaction": 0.05}, status=TaskStatus.PENDING,
            effort_points=80, progress_points=0.0
        )
    elif event.type == "server_overload":
        new_id = id_gen("crisis") if id_gen else f"crisis_ovr_{state.current_day}"
        state.tasks[new_id] = Task(
            id=new_id, name="[CRISIS] Emergency Scaling", priority=TaskPriority.CRITICAL,
            deadline=state.current_day + 5, dependencies=[],
            impact={"customer_satisfaction": 0.05}, status=TaskStatus.PENDING,
            effort_points=120, progress_points=0.0
        )
    elif event.type == "security_breach":
        new_id = id_gen("crisis") if id_gen else f"crisis_sec_{state.current_day}"
        state.tasks[new_id] = Task(
            id=new_id, name="[CRISIS] Patch Security Vulnerability", priority=TaskPriority.CRITICAL,
            deadline=state.current_day + 5, dependencies=[],
            impact={"customer_satisfaction": 0.08}, status=TaskStatus.PENDING,
            effort_points=150, progress_points=0.0
        )
    elif event.type == "user_complaints":
        new_id = id_gen("fix") if id_gen else f"fix_bug_{state.current_day}"
        state.tasks[new_id] = Task(
            id=new_id, name="[FIX] Resolve Bug Reports", priority=TaskPriority.HIGH,
            deadline=state.current_day + 7, dependencies=[],
            impact={"customer_satisfaction": 0.1}, status=TaskStatus.PENDING,
            effort_points=60, progress_points=0.0
        )
    elif impact.get("new_task") or event.type == "urgent_client_request":
        new_id = id_gen("urgent") if id_gen else f"urgent_{state.current_day}"
        state.tasks[new_id] = Task(
            id=new_id,
            name="[URGENT] Custom Client Integration",
            priority=TaskPriority.CRITICAL,
            deadline=state.current_day + 5,
            dependencies=[],
            impact={"revenue": 8000, "users": 500, "customer_satisfaction": 0.05},
            status=TaskStatus.PENDING,
            effort_points=100, progress_points=0.0
        )

    return state

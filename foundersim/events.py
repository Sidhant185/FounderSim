import random
import uuid
from typing import Optional
from foundersim.state import StartupState, Event, EventSeverity, Task, TaskStatus, TaskPriority

def generate_daily_event(state: StartupState) -> Optional[Event]:
    """
    Deterministically evaluates and potentially generates a disruptive scenario
    for a given simulation step using a hash of the master seed and current day.
    Matches randomness explicitly preventing drift across varying agent strategies.
    """
    # Deterministic local PRNG to preserve global scope alignment
    rng = random.Random(state.random_seed + state.current_day)
    
    # Calculate baseline probability based on constraints (synthetic difficulty)
    event_chance = 0.15
    if state.company_state.budget <= 25000:
        event_chance = 0.35  # Extreme budget pressure yields significantly more chaotic anomalies
        
    if rng.random() > event_chance:
        return None
        
    # Stochastic Type Selection
    event_types = [
        "server_crash", 
        "employee_unavailable", 
        "urgent_client_request", 
        "feature_change", 
        "marketing_failure"
    ]
    chosen_type = rng.choice(event_types)
    event_id = f"evt_{uuid.uuid4().hex[:8]}"
    
    # Native Event Construction
    severity = EventSeverity.MEDIUM
    desc = "A generic disruption has occurred within the timeline."
    impact = {}
    
    if chosen_type == "server_crash":
        severity = EventSeverity.CRITICAL
        desc = "CRITICAL: Primary databases completely crashed! Production is entirely offline."
        impact = {"csat_loss": 0.15}
        
    elif chosen_type == "employee_unavailable":
        severity = EventSeverity.MEDIUM
        desc = "A key team member has called in sick today unexpectedly."
        # Pick a deterministic random active team member
        available_members = list(state.team_members.keys())
        if available_members:
            impact = {"absent_emp": rng.choice(available_members)}
            
    elif chosen_type == "urgent_client_request":
        severity = EventSeverity.HIGH
        desc = "An enterprise whale client is threatening to churn immediately unless a custom integration is built."
        impact = {"new_task": True}
        
    elif chosen_type == "feature_change":
        severity = EventSeverity.HIGH
        desc = "Management pivoted a core feature requirement late in the pipeline, completely invalidating recent design progress."
        active_tasks = [t for t in state.tasks.values() if t.status == TaskStatus.IN_PROGRESS]
        if active_tasks:
            impact = {"reset_task": rng.choice(active_tasks).id}
            
    elif chosen_type == "marketing_failure":
        severity = EventSeverity.LOW
        desc = "A major targeted marketing campaign was blocked due to backend platform policy violations."
        impact = {"revenue_loss": 500.0}
        
    return Event(
        id=event_id,
        type=chosen_type,
        description=desc,
        severity=severity,
        impact_on_state=impact
    )


def apply_event_effects(state: StartupState, event: Event) -> StartupState:
    """
    Injects the operational consequences of the generated chaotic event directly 
    into the master state simulation.
    """
    # 1. Critical Technical Outage
    if event.type == "server_crash":
        loss = event.impact_on_state.get("csat_loss", 0.0)
        state.company_state.customer_satisfaction = max(
            0.0, state.company_state.customer_satisfaction - loss
        )
        # Force block all currently active tasks reflecting total systemic outage
        for task in state.tasks.values():
            if task.status == TaskStatus.IN_PROGRESS:
                task.status = TaskStatus.BLOCKED
                
    # 2. Team Operations Gap
    elif event.type == "employee_unavailable":
        emp_id = event.impact_on_state.get("absent_emp")
        if emp_id and emp_id in state.team_members:
            emp = state.team_members[emp_id]
            emp.availability = "unavailable"
            # Unbind explicitly active dependencies
            for task in state.tasks.values():
                if task.assigned_to == emp_id:
                    task.assigned_to = None
                    task.status = TaskStatus.PENDING
                    
    # 3. Product Roadmap Pivot
    elif event.type == "urgent_client_request":
        if event.impact_on_state.get("new_task"):
            new_id = f"task_{uuid.uuid4().hex[:6]}"
            state.tasks[new_id] = Task(
                id=new_id,
                name="[URGENT] Build Custom Client Integration",
                priority=TaskPriority.CRITICAL,
                deadline=state.current_day + 3,
                dependencies=[],
                # High stress offset by massive cash injections
                impact={"revenue": 5000.0, "customer_satisfaction": 0.1},
                status=TaskStatus.PENDING,
                assigned_to=None
            )
            
    # 4. Burnout Inducing Scopt Creep
    elif event.type == "feature_change":
        task_id = event.impact_on_state.get("reset_task")
        if task_id and task_id in state.tasks:
            # Bleed out accrued mathematical product progress
            state.company_state.product_progress = max(
                0.0, state.company_state.product_progress - 2.0
            )
            # Revert states fully to pend
            state.tasks[task_id].assigned_to = None
            state.tasks[task_id].status = TaskStatus.PENDING
            
    # 5. Pipeline Choking
    elif event.type == "marketing_failure":
        loss = event.impact_on_state.get("revenue_loss", 0.0)
        state.company_state.revenue = max(0.0, state.company_state.revenue - loss)

    return state

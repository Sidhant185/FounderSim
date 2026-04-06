from typing import Callable, Dict, Any

from foundersim.state import StartupState, TeamMember, TaskStatus
from foundersim.action import Action, ActionType


def apply_action_effects(state: StartupState, action: Action, id_gen: Callable[[str], str] = None) -> StartupState:
    """Applies the operational consequences of an AI CEO action to the state."""
    if action is None:
        return state
    if action.parameters is None:
        action.parameters = {}

    cs = state.company_state

    if action.action_type == ActionType.ASSIGN_TASK:
        task_id = action.target_id
        emp_id = action.secondary_id
        if task_id in state.tasks and emp_id in state.team_members:
            task = state.tasks[task_id]
            emp = state.team_members[emp_id]

            # Validate: task must be PENDING, deps met, employee available
            deps_met = all(
                state.tasks.get(d) and state.tasks[d].status == TaskStatus.COMPLETED
                for d in task.dependencies
            )
            if (task.status == TaskStatus.PENDING
                    and deps_met
                    and emp.availability == "available"):
                task.assigned_to = emp_id
                task.status = TaskStatus.IN_PROGRESS
                emp.current_load += task.effort_points

    elif action.action_type == ActionType.REASSIGN_TASK:
        task_id = action.target_id
        new_emp_id = action.secondary_id
        if task_id in state.tasks and new_emp_id in state.team_members:
            task = state.tasks[task_id]
            new_emp = state.team_members[new_emp_id]
            if task.status == TaskStatus.IN_PROGRESS and new_emp.availability == "available":
                # Free old employee
                if task.assigned_to and task.assigned_to in state.team_members:
                    old_emp = state.team_members[task.assigned_to]
                    old_emp.current_load = max(0, old_emp.current_load - task.effort_points)
                # Assign to new
                task.assigned_to = new_emp_id
                new_emp.current_load += task.effort_points

    elif action.action_type == ActionType.HIRE_FULL_TIME:
        cost = action.parameters.get("cost", 8000.0)
        if cs.budget >= cost:
            new_id = id_gen("hire") if id_gen else f"hire_{state.current_day}"
            role = action.parameters.get("role", "developer")
            new_member = TeamMember(
                id=new_id,
                name=f"New {role.title()} ({new_id[-4:]})",
                role=role,
                skill=55,
                capacity=50,
                current_load=0,
                reliability=0.7,
                health=1.0,
                mental_state=1.0,
                personality_traits=[],
                availability="available",
            )
            state.team_members[new_id] = new_member
            cs.budget -= cost
            cs.burn_rate += 500
            cs.team_morale = max(0.0, cs.team_morale - 0.02)

    elif action.action_type == ActionType.HIRE_FREELANCER:
        cost = action.parameters.get("cost", 3000.0)
        if cs.budget >= cost:
            new_id = id_gen("free") if id_gen else f"free_{state.current_day}"
            new_member = TeamMember(
                id=new_id,
                name=f"Freelancer ({new_id[-4:]})",
                role=action.parameters.get("role", "developer"),
                skill=50,
                capacity=45,
                current_load=0,
                reliability=0.65,
                health=1.0,
                mental_state=1.0,
                personality_traits=["Short-term"],
                availability="available",
            )
            state.team_members[new_id] = new_member
            cs.budget -= cost

    elif action.action_type == ActionType.FIRE_EMPLOYEE:
        emp_id = action.target_id
        if emp_id in state.team_members:
            for task in state.tasks.values():
                if task.assigned_to == emp_id:
                    task.assigned_to = None
                    task.status = TaskStatus.PENDING
            del state.team_members[emp_id]
            cs.burn_rate = max(0.0, cs.burn_rate - 500)
            cs.team_morale = max(0.0, cs.team_morale - 0.15)

    elif action.action_type == ActionType.DELAY_TASK:
        task_id = action.target_id
        if task_id in state.tasks:
            task = state.tasks[task_id]
            if task.deadline is not None:
                task.deadline += action.parameters.get("days", 5)
            cs.customer_satisfaction = max(0.0, cs.customer_satisfaction - 0.03)

    elif action.action_type == ActionType.CHANGE_TASK_PRIORITY:
        task_id = action.target_id
        new_priority = action.parameters.get("priority", "medium")
        if task_id in state.tasks:
            from foundersim.state import TaskPriority
            try:
                state.tasks[task_id].priority = TaskPriority(new_priority)
            except ValueError:
                pass

    elif action.action_type == ActionType.TOGGLE_SPEED_FOCUS:
        cs.product_progress += 3.0
        cs.customer_satisfaction = max(0.0, cs.customer_satisfaction - 0.08)
        cs.team_morale = max(0.0, cs.team_morale - 0.05)

    elif action.action_type == ActionType.TOGGLE_REVENUE_FOCUS:
        cs.daily_revenue += 200
        cs.growth_rate += 0.003
        cs.product_progress = max(0.0, cs.product_progress - 1.0)

    elif action.action_type == ActionType.ALLOCATE_BUDGET:
        dept = action.parameters.get("department", "engineering")
        amount = action.parameters.get("amount", 5000)
        if cs.budget >= amount:
            cs.budget -= amount
            if dept == "marketing":
                cs.users += int(amount * 0.08)
                cs.growth_rate += 0.002
            elif dept == "engineering":
                cs.product_progress += amount * 0.001
            elif dept == "sales":
                cs.daily_revenue += amount * 0.15

    elif action.action_type == ActionType.REDISTRIBUTE_WORKLOAD:
        members = [m for m in state.team_members.values() if m.availability == "available"]
        if members:
            total_load = sum(m.current_load for m in members)
            avg = total_load // len(members)
            remainder = total_load - avg * len(members)
            for i, m in enumerate(members):
                m.current_load = avg + (1 if i < remainder else 0)
            cs.team_morale = min(1.0, cs.team_morale + 0.05)

    elif action.action_type == ActionType.CONTROL_BURN_RATE:
        cs.burn_rate = max(100.0, cs.burn_rate * 0.90)
        cs.team_morale = max(0.0, cs.team_morale - 0.02)

    elif action.action_type == ActionType.PAUSE_NON_CRITICAL_WORK:
        for task in state.tasks.values():
            if (task.status == TaskStatus.IN_PROGRESS
                    and task.priority.value in ("low", "medium")):
                if task.assigned_to and task.assigned_to in state.team_members:
                    emp = state.team_members[task.assigned_to]
                    emp.current_load = max(0, emp.current_load - task.effort_points)
                task.assigned_to = None
                task.status = TaskStatus.PENDING
        cs.team_morale = min(1.0, cs.team_morale + 0.03)

    elif action.action_type == ActionType.RESPOND_TO_EVENT:
        # Boost progress on any crisis task by 20%
        for task in state.tasks.values():
            if task.name.startswith("[CRISIS]") and task.status == TaskStatus.IN_PROGRESS:
                task.progress_points += task.effort_points * 0.2

    return state


def calculate_step_reward(prev_state: StartupState, new_state: StartupState) -> float:
    """Continuous reward signal bounded to [-1.0, 1.0]."""
    reward = 0.0
    prev_cs = prev_state.company_state
    new_cs = new_state.company_state

    # Progress delta
    progress_d = new_cs.product_progress - prev_cs.product_progress
    if progress_d > 0:
        reward += min(0.2, progress_d * 0.03)

    # Revenue delta
    revenue_d = new_cs.daily_revenue - prev_cs.daily_revenue
    if revenue_d > 0:
        reward += min(0.2, (revenue_d / 2000.0) * 0.1)

    # User growth delta
    user_d = new_cs.users - prev_cs.users
    if user_d > 0:
        reward += min(0.2, (user_d / 1000.0) * 0.05)

    # Valuation growth
    val_d = new_cs.valuation - prev_cs.valuation
    if val_d > 0:
        reward += min(0.3, (val_d / 1_000_000.0) * 0.1)

    # Satisfaction changes
    csat_d = new_cs.customer_satisfaction - prev_cs.customer_satisfaction
    reward += csat_d * 0.3

    # Morale changes
    morale_d = new_cs.team_morale - prev_cs.team_morale
    reward += morale_d * 0.2

    # Task completion rewards (priority-scaled)
    priority_bonus = {"critical": 0.4, "high": 0.3, "medium": 0.2, "low": 0.1}
    for tid, task in new_state.tasks.items():
        if task.status == TaskStatus.COMPLETED:
            prev_task = prev_state.tasks.get(tid)
            if prev_task and prev_task.status != TaskStatus.COMPLETED:
                reward += priority_bonus.get(task.priority.value, 0.15)

    # Missed deadline penalties
    for task in new_state.tasks.values():
        if task.status != TaskStatus.COMPLETED and task.deadline is not None:
            if new_state.current_day > task.deadline:
                reward -= 0.05

    # Overload penalties
    for emp in new_state.team_members.values():
        if emp.current_load > emp.capacity * 1.2:
            reward -= 0.03

    # Bankruptcy
    if new_cs.budget <= 0:
        reward -= 1.0

    # Unicorn bonus
    if new_cs.valuation >= 1_000_000_000:
        reward += 1.0

    # Memory-based penalties and bonuses
    if new_state.memory:
        pat = new_state.memory.patterns
        if pat.consecutive_same >= 3:
            reward -= 0.05 * (pat.consecutive_same - 2)

        if pat.overload_incidents > 5:
            reward -= 0.02
            
        if pat.improvement_trend > 0.2:
            reward += 0.05
            
        if pat.idle_steps > 0 and pat.idle_steps % 3 == 0:
            reward -= 0.03

    return max(-1.0, min(1.0, float(reward)))

from typing import Callable
from typing import Dict, Any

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

            # Check dependency resolution
            deps_met = all(
                state.tasks.get(d) and state.tasks[d].status == TaskStatus.COMPLETED
                for d in task.dependencies
            )
            if deps_met and emp.availability != "unavailable":
                task.assigned_to = emp_id
                task.status = TaskStatus.IN_PROGRESS
                emp.current_workload += 0.25

                # Immediate progress proportional to employee skill
                progress = (emp.skill_level / 100.0) * emp.work_speed * 1.5
                cs.product_progress += progress

                # Users gained from task impact
                cs.users += int(task.impact.get("users", 0) * 0.1)
                cs.growth_rate += 0.002

    elif action.action_type == ActionType.HIRE_FULL_TIME:
        new_id = id_gen("hire") if id_gen else f"hire_{state.current_day}"
        role = action.parameters.get("role", "developer")
        cost = action.parameters.get("cost", 8000.0)
        new_member = TeamMember(
            id=new_id,
            name=f"New {role.title()} ({new_id[-4:]})",
            role=role,
            skill_level=65,
            work_speed=1.0,
            reliability=0.75,
            personality_traits=[],
            availability="available",
            current_workload=0.0,
        )
        state.team_members[new_id] = new_member
        cs.budget -= cost
        cs.burn_rate += 500  # Ongoing salary cost increase
        cs.team_morale = max(0.0, cs.team_morale - 0.03)

    elif action.action_type == ActionType.HIRE_FREELANCER:
        new_id = id_gen("free") if id_gen else f"free_{state.current_day}"
        cost = action.parameters.get("cost", 3000.0)
        new_member = TeamMember(
            id=new_id,
            name=f"Freelancer ({new_id[-4:]})",
            role=action.parameters.get("role", "developer"),
            skill_level=60,
            work_speed=1.2,
            reliability=0.65,
            personality_traits=["Short-term"],
            availability="available",
            current_workload=0.0,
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

    elif action.action_type == ActionType.TOGGLE_SPEED_FOCUS:
        cs.product_progress += 3.0
        cs.customer_satisfaction = max(0.0, cs.customer_satisfaction - 0.08)
        cs.team_morale = max(0.0, cs.team_morale - 0.05)

    elif action.action_type == ActionType.TOGGLE_REVENUE_FOCUS:
        cs.revenue += 1000
        cs.growth_rate += 0.005
        cs.product_progress = max(0.0, cs.product_progress - 1.0)

    elif action.action_type == ActionType.ALLOCATE_BUDGET:
        dept = action.parameters.get("department", "engineering")
        amount = action.parameters.get("amount", 5000)
        cs.budget -= amount
        if dept == "marketing":
            cs.users += int(amount * 0.1)
            cs.growth_rate += 0.003
        elif dept == "engineering":
            cs.product_progress += amount * 0.001
        elif dept == "sales":
            cs.revenue += amount * 0.3

    elif action.action_type == ActionType.REDISTRIBUTE_WORKLOAD:
        members = list(state.team_members.values())
        if members:
            avg = sum(m.current_workload for m in members) / len(members)
            for m in members:
                m.current_workload = avg
            cs.team_morale = min(1.0, cs.team_morale + 0.05)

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
    revenue_d = new_cs.revenue - prev_cs.revenue
    if revenue_d > 0:
        reward += min(0.2, (revenue_d / 5000.0) * 0.1)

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

    # Task completion rewards
    for tid, task in new_state.tasks.items():
        if task.status == TaskStatus.COMPLETED:
            prev_task = prev_state.tasks.get(tid)
            if prev_task and prev_task.status != TaskStatus.COMPLETED:
                reward += 0.3  # Big bonus for completing a task

    # Missed deadline penalties
    for task in new_state.tasks.values():
        if task.status != TaskStatus.COMPLETED and task.deadline is not None:
            if new_state.current_day > task.deadline:
                reward -= 0.05

    # Overload penalties
    for emp in new_state.team_members.values():
        if emp.current_workload > 1.0:
            reward -= 0.03

    # Bankruptcy
    if new_cs.budget <= 0:
        reward -= 1.0

    # Unicorn bonus
    if new_cs.valuation >= 1_000_000_000:
        reward += 1.0

    return max(-1.0, min(1.0, float(reward)))

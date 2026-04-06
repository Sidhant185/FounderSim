import uuid
from typing import Dict, Any

from foundersim.state import StartupState, TeamMember, TaskStatus
from foundersim.action import Action, ActionType

def apply_action_effects(state: StartupState, action: Action) -> StartupState:
    """
    Applies the direct operational consequence of an action to the environment state.
    Modifies the state in-place but returns it for chaining logic.
    """
    if action is None:
        return state
        
    if action.parameters is None:
        action.parameters = {}

    if action.action_type == ActionType.ASSIGN_TASK:
        task_id = action.target_id
        emp_id = action.secondary_id
        if task_id in state.tasks and emp_id in state.team_members:
            task = state.tasks[task_id]
            emp = state.team_members[emp_id]
            
            task.assigned_to = emp_id
            task.status = TaskStatus.IN_PROGRESS
            emp.current_workload += 0.2  # Flat baseline workload injection

            # Directly simulate an immediate incremental progress based on speed
            progress_gain = 1.0 * emp.work_speed
            state.company_state.product_progress += progress_gain

    elif action.action_type == ActionType.HIRE_FULL_TIME:
        # Resolves an immediate dummy addition. Over time this can be expanded heavily.
        new_id = f"hire_{uuid.uuid4().hex[:6]}"
        new_member = TeamMember(
            id=new_id,
            name=f"New Hire {new_id}",
            role=action.parameters.get("role", "developer"),
            skill_level=70,  # Baseline
            work_speed=1.0,
            reliability=0.8,
            personality_traits=[],
            availability="available",
            current_workload=0.0
        )
        state.team_members[new_id] = new_member
        
        # Heavy financial penalty
        state.company_state.budget -= action.parameters.get("cost", 8000.0)
        
        # Onboarding naturally drags down company morale slightly
        state.company_state.team_morale = max(0.0, state.company_state.team_morale - 0.05)
        
    elif action.action_type == ActionType.FIRE_EMPLOYEE:
        emp_id = action.target_id
        if emp_id in state.team_members:
            # Structurally wipe active tasks assigned to the terminee
            for task in state.tasks.values():
                if task.assigned_to == emp_id:
                    task.assigned_to = None
                    task.status = TaskStatus.PENDING
                    
            # Safely pop employee object
            del state.team_members[emp_id]
            
            # Massive morale shock but frees up financial bandwidth
            state.company_state.burn_rate = max(0.0, state.company_state.burn_rate - 2000.0)
            state.company_state.team_morale = max(0.0, state.company_state.team_morale - 0.2)

    elif action.action_type == ActionType.DELAY_TASK:
        task_id = action.target_id
        if task_id in state.tasks:
            task = state.tasks[task_id]
            if task.deadline is not None:
                task.deadline += action.parameters.get("days", 3)
                
            # Slipping deadlines causes direct customer distress
            state.company_state.customer_satisfaction = max(0.0, state.company_state.customer_satisfaction - 0.05)

    elif action.action_type == ActionType.TOGGLE_SPEED_FOCUS:
        # Artificially jumpstarts launch progress explicitly at the severe cost of quality
        state.company_state.product_progress += 2.0
        state.company_state.customer_satisfaction = max(0.0, state.company_state.customer_satisfaction - 0.1)

    return state


def calculate_step_reward(prev_state: StartupState, new_state: StartupState) -> float:
    """
    Renders a continuous dense gradient reward strictly bound between -1.0 and 1.0 
    based on delta shifts in chronological state transitions.
    """
    reward = 0.0
    
    # 1. Product Progress Metric (+ Reward)
    progress_delta = new_state.company_state.product_progress - prev_state.company_state.product_progress
    if progress_delta > 0:
        reward += min(0.3, progress_delta * 0.05)  
        
    # 2. Daily Revenue Flow (+ Reward)
    revenue_delta = new_state.company_state.revenue - prev_state.company_state.revenue
    if revenue_delta > 0:
        reward += min(0.4, (revenue_delta / 1000.0) * 0.1)
        
    # 3. Customer Satisfaction Fluctuations (+ or - Reward depending on delta)
    csat_delta = new_state.company_state.customer_satisfaction - prev_state.company_state.customer_satisfaction
    reward += (csat_delta * 0.5)

    # 4. Deadlines Failure State (- Penalty)
    for task in new_state.tasks.values():
        if task.status != TaskStatus.COMPLETED and task.deadline is not None:
            if new_state.current_day > task.deadline:
                reward -= 0.1  # Persistent daily penalty the longer it is left unaddressed

    # 5. Overload Risk Calculation (- Penalty)
    for emp in new_state.team_members.values():
        if emp.current_workload > 1.0 or emp.availability == "overloaded":
            reward -= 0.05

    # 6. Burn Rate Proximity (- Penalty)
    if new_state.company_state.budget <= 0:
        reward -= 1.0

    # Ensure scalar bounds
    return max(-1.0, min(1.0, float(reward)))

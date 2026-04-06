from typing import Dict, Any
from foundersim.state import StartupState, TaskStatus

def evaluate_episode(final_state: StartupState) -> Dict[str, Any]:
    """
    Executes a hard deterministic evaluation against terminal state trajectories.
    Produces a 0.0 -> 1.0 float representing overall operational agent success,
    aligned explicitly with OpenEnv scalar benchmarking architectures.
    """
    cs = final_state.company_state
    
    # --- 1. Business Success (Primary Weight) ---
    # Customer satisfaction inherently maps exactly 0.0 to 1.0
    csat = max(0.0, min(1.0, cs.customer_satisfaction))
    
    # Product Progress mapping (normalized assuming 100+ is optimal completion)
    pp_norm = max(0.0, min(1.0, cs.product_progress / 100.0))
    
    # Revenue tracking (scaled assuming $25,000+ represents ideal benchmark sprint capture)
    rev_norm = max(0.0, min(1.0, cs.revenue / 25000.0))
    
    business_score = (csat * 0.4) + (pp_norm * 0.4) + (rev_norm * 0.2)
    
    # --- 2. Financial Health (Secondary Weight) ---
    financial_score = 0.0
    if cs.budget > 0:
        # Measure sustainable runway. Optimal health simulates 12 "cycles" remaining.
        runway_months = cs.budget / max(1.0, cs.burn_rate)
        financial_score = max(0.0, min(1.0, runway_months / 12.0))
        
    # --- 3. Team Health (Tertiary Weight) ---
    morale_norm = max(0.0, min(1.0, cs.team_morale))
    
    # Workload variance and burnout penalty
    active_workloads = [emp.current_workload for emp in final_state.team_members.values()]
    workload_score = 1.0
    if active_workloads:
        avg_workload = sum(active_workloads) / len(active_workloads)
        # Overloaded teams systematically drag down health points
        if avg_workload > 1.2:
            workload_score = max(0.0, 1.0 - (avg_workload - 1.2))
            
    team_score = (morale_norm * 0.7) + (workload_score * 0.3)
    
    # --- 4. Execution Efficiency (Quaternary Weight) ---
    total_tasks = len(final_state.tasks)
    execution_score = 1.0
    if total_tasks > 0:
        completed = sum(1 for t in final_state.tasks.values() if t.status == TaskStatus.COMPLETED)
        base_completion = completed / total_tasks
        
        # Bleed score for neglected dependency chains and unhandled fires
        missed = sum(
            1 for t in final_state.tasks.values() 
            if t.deadline is not None 
            and final_state.current_day > t.deadline 
            and t.status != TaskStatus.COMPLETED
        )
        penalty = missed * 0.1
        
        execution_score = max(0.0, base_completion - penalty)
        
    # --- Algorithmic Weight Consolidation ---
    final_score = (
        (business_score * 0.40) + 
        (financial_score * 0.30) + 
        (team_score * 0.20) + 
        (execution_score * 0.10)
    )
    
    # --- Critical Failure Boundary Condition Triggers ---
    if cs.budget <= 0:
        final_score = 0.0  # Bankruptcy instantly flags mathematical zero score on episode termination
    elif cs.customer_satisfaction <= 0.2:
        final_score = min(final_score, 0.2)  # Users completely cratering the application platform locks the cap
    elif cs.product_progress <= 5.0:
        final_score = min(final_score, 0.3)  # Failing to ship fundamentally zeroes viability metric
        
    return {
        "final_score": round(final_score, 4),
        "breakdown": {
            "business": round(business_score, 4),
            "finance": round(financial_score, 4),
            "team": round(team_score, 4),
            "execution": round(execution_score, 4)
        }
    }

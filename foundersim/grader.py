from typing import Dict, Any
from foundersim.state import StartupState, TaskStatus

UNICORN_VALUATION = 1_000_000_000


def evaluate_episode(final_state: StartupState) -> Dict[str, Any]:
    """Produces a 0.0-1.0 evaluation score with breakdown and outcome label."""
    cs = final_state.company_state

    # --- 1. Business Success (40%) ---
    csat = max(0.0, min(1.0, cs.customer_satisfaction))
    pp_norm = max(0.0, min(1.0, cs.product_progress / 100.0))
    rev_norm = max(0.0, min(1.0, cs.revenue / 100_000.0))
    val_norm = max(0.0, min(1.0, cs.valuation / UNICORN_VALUATION))
    user_norm = max(0.0, min(1.0, cs.users / 500_000.0))

    business_score = (val_norm * 0.30) + (user_norm * 0.25) + (rev_norm * 0.20) + (csat * 0.15) + (pp_norm * 0.10)

    # --- 2. Financial Health (25%) ---
    financial_score = 0.0
    if cs.budget > 0:
        runway = cs.budget / max(1.0, cs.burn_rate)
        financial_score = max(0.0, min(1.0, runway / 60.0))

    # --- 3. Team Health (20%) ---
    morale_norm = max(0.0, min(1.0, cs.team_morale))
    workloads = [e.current_workload for e in final_state.team_members.values()]
    workload_score = 1.0
    if workloads:
        avg_wl = sum(workloads) / len(workloads)
        if avg_wl > 1.0:
            workload_score = max(0.0, 1.0 - (avg_wl - 1.0))
    team_score = (morale_norm * 0.6) + (workload_score * 0.4)

    # --- 4. Execution (15%) ---
    total = len(final_state.tasks)
    execution_score = 1.0
    if total > 0:
        completed = sum(1 for t in final_state.tasks.values() if t.status == TaskStatus.COMPLETED)
        missed = sum(
            1 for t in final_state.tasks.values()
            if t.deadline and final_state.current_day > t.deadline and t.status != TaskStatus.COMPLETED
        )
        execution_score = max(0.0, (completed / total) - (missed * 0.08))

    # --- Weighted Final ---
    final_score = (
        (business_score * 0.40)
        + (financial_score * 0.25)
        + (team_score * 0.20)
        + (execution_score * 0.15)
    )

    # --- Hard Failures ---
    if cs.budget <= 0:
        final_score = 0.0
        outcome = "bankrupt"
    elif cs.valuation >= UNICORN_VALUATION:
        final_score = max(final_score, 0.90)
        outcome = "unicorn"
    elif cs.customer_satisfaction <= 0.15:
        final_score = min(final_score, 0.15)
        outcome = "reputation_collapse"
    elif cs.product_progress <= 5.0 and final_state.current_day > 50:
        final_score = min(final_score, 0.20)
        outcome = "stalled"
    else:
        outcome = "survived"

    return {
        "final_score": round(final_score, 4),
        "outcome": outcome,
        "breakdown": {
            "business": round(business_score, 4),
            "finance": round(financial_score, 4),
            "team": round(team_score, 4),
            "execution": round(execution_score, 4),
        },
        "stats": {
            "valuation": cs.valuation,
            "users": cs.users,
            "revenue": cs.revenue,
            "days": final_state.current_day,
        },
    }

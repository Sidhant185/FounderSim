from typing import Dict, Any, Optional
from foundersim.state import StartupState, TaskStatus
from foundersim.analysis import DecisionMetrics

UNICORN_VALUATION = 1_000_000_000


def evaluate_episode(final_state: StartupState, metrics: Optional[DecisionMetrics] = None) -> Dict[str, Any]:
    """Produces a 0.0-1.0 evaluation score with breakdown and outcome label."""
    cs = final_state.company_state
    
    if metrics is None:
        from foundersim.analysis import DecisionMetrics
        metrics = DecisionMetrics()

    # --- 1. Business Success (35%) ---
    csat = max(0.0, min(1.0, cs.customer_satisfaction))
    pp_norm = max(0.0, min(1.0, cs.product_progress / 100.0))
    rev_norm = max(0.0, min(1.0, cs.daily_revenue / 10_000.0))  # Tuned for daily flow
    val_norm = max(0.0, min(1.0, cs.valuation / UNICORN_VALUATION))
    user_norm = max(0.0, min(1.0, cs.users / 500_000.0))

    business_score = (val_norm * 0.35) + (user_norm * 0.25) + (rev_norm * 0.20) + (csat * 0.10) + (pp_norm * 0.10)

    # --- 2. Financial Health (20%) ---
    financial_score = 0.0
    if cs.budget > 0:
        runway = cs.budget / max(1.0, cs.burn_rate)
        financial_score = max(0.0, min(1.0, runway / 60.0))

    # --- 3. Team Health (15%) ---
    morale_norm = max(0.0, min(1.0, cs.team_morale))
    loads = [e.current_load / max(1, e.capacity) for e in final_state.team_members.values()]
    workload_score = 1.0
    if loads:
        avg_wl = sum(loads) / len(loads)
        if avg_wl > 1.0:
            workload_score = max(0.0, 1.0 - (avg_wl - 1.0))
            
    health_score = metrics.avg_team_health * metrics.avg_team_mental
    team_score = (morale_norm * 0.4) + (workload_score * 0.4) + (health_score * 0.2)

    # --- 4. Execution (15%) ---
    execution_score = 0.0
    total = len(final_state.tasks)
    if total > 0:
        completed = metrics.tasks_completed
        missed = metrics.tasks_missed_deadline
        execution_score = max(0.0, (completed / total) - (missed * 0.08))

    # --- 5. Decision Quality (10%) ---
    dq_score = metrics.decision_quality

    # --- Weighted Final ---
    final_score = (
        (business_score * 0.35)
        + (financial_score * 0.20)
        + (team_score * 0.15)
        + (execution_score * 0.15)
        + (dq_score * 0.10)
    )

    # --- Bonuses and Penalties ---
    # Play Style Bonus (5%)
    style_bonuses = {"balanced": 0.05, "conservative": 0.03, "aggressive": 0.02, "chaotic": 0.0}
    final_score += style_bonuses.get(metrics.play_style, 0.0)

    # Milestone Bonuses
    milestone_bonus = 0.0
    if final_state.memory:
        ms_names = [m.description for m in final_state.memory.long_term.milestones()]
        if "Reached 1,000 users" in ms_names: milestone_bonus += 0.02
        if "Valuation hit $10M" in ms_names: milestone_bonus += 0.02
        if final_state.current_phase.value in ("growth", "scaling", "hypergrowth"):
            milestone_bonus += 0.02
        if final_state.current_phase.value in ("scaling", "hypergrowth"):
            milestone_bonus += 0.03
    final_score += milestone_bonus
    
    # Dynamic Mode Soft Penalty
    if final_state.mode == "dynamic" and final_state.current_day > 150:
        time_penalty = (final_state.current_day - 150) * 0.001
        final_score -= time_penalty

    # Hard Win / Lose Modifiers
    outcome = "Survival"
    if cs.valuation >= UNICORN_VALUATION:
        final_score = 1.0  # Perfect score for winning condition
        outcome = "Unicorn"
    elif cs.budget <= 0:
        final_score = 0.0  # Zero for bankruptcy
        outcome = "Bankruptcy"

    # Clamp Score
    final_score = max(0.0, min(1.0, final_score))

    return {
        "final_score": round(final_score, 4),
        "outcome": outcome,
        "breakdown": {
            "business": round(business_score, 4),
            "finance": round(financial_score, 4),
            "team": round(team_score, 4),
            "execution": round(execution_score, 4),
            "decision_quality": round(dq_score, 4)
        },
        "play_style": metrics.play_style
    }

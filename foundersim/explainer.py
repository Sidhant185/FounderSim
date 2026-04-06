from typing import Dict, Any

def _generate_summary(state, metrics) -> str:
    """Generate a high-level summary based on final metrics and play style."""
    cs = state.company_state
    if metrics.play_style == "aggressive":
        val_term = "unicorn" if cs.valuation >= 1_000_000_000 else f"valuation of ${int(cs.valuation)}"
        return f"The AI employed an aggressive growth strategy, focusing on rapid hiring and spending. It reached a {val_term} but risked team stability."
    elif metrics.play_style == "conservative":
        runway_term = "slower but stable" if cs.budget > 100_000 else "eventually unsustainable"
        return f"The AI took a conservative approach, maximizing runway and protecting the team from burnout, resulting in {runway_term} growth."
    elif metrics.play_style == "balanced":
        val_term = "unicorn valuation smoothly" if cs.valuation >= 1_000_000_000 else "respectable outcome"
        return f"The AI maintained a balanced approach, juggling team health with steady growth, achieving a {val_term}."
    else:
        return "The AI's decision-making pattern was chaotic, struggling to maintain consistent focus on either growth or stability."


def explain_episode(state, metrics) -> Dict[str, Any]:
    """Generates a structured, causal explanation of the entire episode based on memory and metrics."""
    chains = []
    mem = state.memory
    pat = mem.patterns

    # Build causal chains from pattern data
    if pat.overload_incidents > 5:
        chains.append("Overloaded team → health dropped → execution slowed → missed deadlines → CSAT dropped")
    
    if pat.missed_deadlines > 3 and state.company_state.customer_satisfaction < 0.5:
        chains.append("Multiple missed deadlines → customer frustration → satisfaction crashed → user churn")
    
    if pat.tasks_completed > len(state.tasks) * 0.7:
        chains.append("Strong task execution → product progress → user growth → revenue scaling")

    if mem.patterns.idle_steps > 15:
        chains.append("High idle time → no progress → burn rate consumed budget → runway decreased without corresponding growth")

    # Identify turning points from long-term memory
    turning_points = [e for e in mem.long_term.entries if e.impact >= 0.7]

    # Strengths / weaknesses from metrics
    strengths, weaknesses = [], []
    
    if metrics.decision_quality > 0.7:
        strengths.append("High-quality strategic decisions with good balance")
    elif metrics.decision_quality < 0.4:
        weaknesses.append("Poor strategic decision making")

    if pat.overload_incidents <= 3:
        strengths.append("Good team workload management")
    else:
        weaknesses.append("Ignored team health and burnout risks")

    if pat.missed_deadlines > 2:
        weaknesses.append("Poor deadline management")
    else:
        strengths.append("Excellent execution and deadline adherence")
        
    if metrics.play_style == "chaotic":
        weaknesses.append("Inconsistent and chaotic decision-making pattern")

    return {
        "summary": _generate_summary(state, metrics),
        "causal_chains": chains,
        "turning_points": [{"day": e.day, "event": e.description} for e in turning_points],
        "strengths": strengths,
        "weaknesses": weaknesses,
    }

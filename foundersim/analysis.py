from dataclasses import dataclass, field
from typing import Dict


@dataclass
class DecisionMetrics:
    total_actions: int = 0
    action_distribution: Dict[str, int] = field(default_factory=dict)
    tasks_completed: int = 0
    tasks_missed_deadline: int = 0
    hires_made: int = 0
    fires_made: int = 0
    budget_spent: Dict[str, float] = field(default_factory=dict)
    avg_team_health: float = 1.0
    avg_team_mental: float = 1.0
    play_style: str = "unknown"
    decision_quality: float = 0.5


def compute_play_style(metrics: DecisionMetrics) -> str:
    """Determine the prevalent pattern of actions."""
    dist = metrics.action_distribution
    total = max(1, metrics.total_actions)
    
    growth_actions = sum(dist.get(a, 0) for a in [
        "hire_full_time", "hire_freelancer", "allocate_budget", 
        "toggle_speed_focus", "toggle_revenue_focus"
    ])
    
    conservative_actions = sum(dist.get(a, 0) for a in [
        "delay_task", "redistribute_workload", "control_burn_rate", 
        "pause_non_critical_work"
    ])

    if growth_actions / total > 0.40:
        return "aggressive"
    if conservative_actions / total > 0.40:
        return "conservative"
    if max(dist.values(), default=0) / total < 0.30:
        return "balanced"
    return "chaotic"


def compute_decision_quality(metrics: DecisionMetrics, total_tasks: int) -> float:
    """Calculates a score [0.0, 1.0] representing the overall quality of agent decisions."""
    efficiency = metrics.tasks_completed / max(1, total_tasks)
    timing = max(0.0, 1.0 - (metrics.tasks_missed_deadline / max(1, total_tasks)))
    risk_mgmt = metrics.avg_team_health * metrics.avg_team_mental
    
    max_count = max(metrics.action_distribution.values(), default=0)
    max_pct = max_count / max(1, metrics.total_actions)
    diversity = max(0.0, 1.0 - max(0.0, max_pct - 0.3) / 0.7)

    # Weights: Efficiency (35%), Timing (25%), Risk Mgmt (25%), Diversity (15%)
    score = (efficiency * 0.35) + (timing * 0.25) + (risk_mgmt * 0.25) + (diversity * 0.15)
    return round(score, 4)

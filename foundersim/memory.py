"""Cognitive Memory System for the FounderSim AI agent."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class MemoryEntry:
    """Single memory record from one simulation step."""
    day: int
    action_type: str
    target_id: Optional[str]
    event_type: Optional[str]
    reward: float
    key_changes: Dict[str, float]


@dataclass
class ShortTermMemory:
    """Rolling window of last N steps."""
    capacity: int = 5
    entries: List[MemoryEntry] = field(default_factory=list)

    def record(self, entry: MemoryEntry):
        self.entries.append(entry)
        if len(self.entries) > self.capacity:
            self.entries.pop(0)

    def recent_actions(self) -> List[str]:
        return [e.action_type for e in self.entries]

    def recent_rewards(self) -> List[float]:
        return [e.reward for e in self.entries]


@dataclass
class LongTermEntry:
    """A significant event worth remembering permanently."""
    day: int
    category: str       # "milestone", "crisis", "decision", "failure"
    description: str
    impact: float       # How significant (0.0-1.0)


@dataclass
class LongTermMemory:
    """Stores important milestones, crises, and turning points. Bounded."""
    max_entries: int = 50
    entries: List[LongTermEntry] = field(default_factory=list)

    def record(self, entry: LongTermEntry):
        self.entries.append(entry)
        if len(self.entries) > self.max_entries:
            self.entries.sort(key=lambda e: e.impact, reverse=True)
            self.entries = self.entries[:self.max_entries]

    def milestones(self) -> List[LongTermEntry]:
        return [e for e in self.entries if e.category == "milestone"]

    def crises(self) -> List[LongTermEntry]:
        return [e for e in self.entries if e.category == "crisis"]


@dataclass
class PatternMemory:
    """Tracks behavioral patterns and recurring issues."""
    action_counts: Dict[str, int] = field(default_factory=dict)
    consecutive_same: int = 0
    last_action: str = ""
    overload_incidents: int = 0
    missed_deadlines: int = 0
    tasks_completed: int = 0
    idle_steps: int = 0
    improvement_trend: float = 0.0
    _recent_rewards: List[float] = field(default_factory=list)

    def update_action(self, action_type: str):
        self.action_counts[action_type] = self.action_counts.get(action_type, 0) + 1
        if action_type == self.last_action:
            self.consecutive_same += 1
        else:
            self.consecutive_same = 0
        self.last_action = action_type

    def update_trend(self, reward: float):
        self._recent_rewards.append(reward)
        if len(self._recent_rewards) > 10:
            self._recent_rewards.pop(0)
        if len(self._recent_rewards) >= 4:
            mid = len(self._recent_rewards) // 2
            first_half = sum(self._recent_rewards[:mid]) / mid
            second_half = sum(self._recent_rewards[mid:]) / (len(self._recent_rewards) - mid)
            self.improvement_trend = round(second_half - first_half, 4)

    def dominant_action(self) -> Optional[str]:
        if not self.action_counts:
            return None
        return max(self.action_counts, key=self.action_counts.get)

    def action_diversity(self) -> float:
        """0.0 = one action only, 1.0 = perfectly spread."""
        if not self.action_counts:
            return 0.0
        total = sum(self.action_counts.values())
        if total == 0:
            return 0.0
        max_pct = max(self.action_counts.values()) / total
        return round(1.0 - max_pct, 4)


@dataclass
class MemorySystem:
    """Complete cognitive memory for the AI agent."""
    short_term: ShortTermMemory = field(default_factory=ShortTermMemory)
    long_term: LongTermMemory = field(default_factory=LongTermMemory)
    patterns: PatternMemory = field(default_factory=PatternMemory)

    def generate_insights(self) -> List[str]:
        """Generate human-readable memory insights for observation."""
        insights = []
        pat = self.patterns

        if pat.consecutive_same >= 3:
            insights.append(f"Warning: repeating '{pat.last_action}' {pat.consecutive_same + 1} times in a row")
        if pat.overload_incidents > 3:
            insights.append("Team has been repeatedly overloaded — burnout risk is high")
        if pat.missed_deadlines > 0:
            insights.append(f"{pat.missed_deadlines} deadline(s) missed so far")
        if pat.improvement_trend > 0.1:
            insights.append("Performance is trending upward — good decisions recently")
        elif pat.improvement_trend < -0.1:
            insights.append("Performance is declining — consider changing strategy")
        if pat.idle_steps > 5:
            insights.append("Many recent steps had no meaningful impact — take action")
        if pat.tasks_completed > 0:
            insights.append(f"{pat.tasks_completed} task(s) completed so far")

        dom = pat.dominant_action()
        total = sum(pat.action_counts.values())
        if dom and total > 5:
            pct = pat.action_counts[dom] / total
            if pct > 0.5:
                insights.append(f"Over-relying on '{dom}' ({pct:.0%} of actions)")

        return insights

    def generate_pattern_warnings(self) -> List[str]:
        """Generate urgent warnings based on detected patterns."""
        warnings = []
        pat = self.patterns
        if pat.overload_incidents > 5:
            warnings.append("CRITICAL: Chronic team overload detected")
        if pat.missed_deadlines > 3:
            warnings.append("CRITICAL: Multiple missed deadlines")
        if pat.consecutive_same >= 5:
            warnings.append(f"WARNING: Stuck in loop — '{pat.last_action}' repeated {pat.consecutive_same + 1}x")
        return warnings

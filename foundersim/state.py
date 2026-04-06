from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from foundersim.memory import MemorySystem
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class EventSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class StartupPhase(str, Enum):
    MVP = "mvp"
    GROWTH = "growth"
    SCALING = "scaling"
    HYPERGROWTH = "hypergrowth"


@dataclass
class TeamMember:
    """An employee with realistic capacity, health, and mental state."""
    id: str
    name: str
    role: str              # 'developer', 'designer', 'marketer', 'salesperson', 'support'
    skill: int             # Work output points per day (40-80)
    capacity: int          # Max load before overload penalties (40-80)
    current_load: int      # Sum of effort_points from assigned tasks
    reliability: float     # 0.0-1.0, affects output quality
    health: float          # 0.0-1.0, degrades under overload, recovers when rested
    mental_state: float    # 0.0-1.0, degrades under sustained pressure
    personality_traits: List[str]
    availability: str      # 'available', 'unavailable', 'burned_out'


@dataclass
class Task:
    """A unit of work with effort-based completion tracking."""
    id: str
    name: str
    priority: TaskPriority
    deadline: Optional[int]
    dependencies: List[str]
    impact: Dict[str, float]   # Applied on completion: product_progress, users, revenue, etc.
    status: TaskStatus
    effort_points: int = 100        # Total work required to complete
    progress_points: float = 0.0    # Work done so far (completes when >= effort_points)
    assigned_to: Optional[str] = None


@dataclass
class CompanyState:
    """Core business metrics with separated daily/cumulative revenue."""
    budget: float
    burn_rate: float
    daily_revenue: float           # Income generated per day (flow)
    total_revenue: float = 0.0     # Cumulative revenue (stock, for grading)
    product_progress: float = 0.0
    customer_satisfaction: float = 0.7
    team_morale: float = 0.8
    valuation: float = 500_000.0
    users: int = 0
    growth_rate: float = 0.0


@dataclass
class Event:
    """An external disruption event."""
    id: str
    type: str
    description: str
    severity: EventSeverity
    impact_on_state: Dict[str, Any]


@dataclass
class StartupState:
    """Master snapshot of the entire simulation."""
    team_members: Dict[str, TeamMember]
    tasks: Dict[str, Task]
    company_state: CompanyState
    events: Dict[str, Event]
    current_day: int
    max_days: int
    random_seed: int
    current_phase: StartupPhase = StartupPhase.MVP
    mode: str = "fixed"
    memory: MemorySystem = field(default_factory=MemorySystem)

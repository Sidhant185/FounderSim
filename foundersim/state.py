from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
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
    """Represents an employee or freelancer within the startup."""
    id: str
    name: str
    role: str  # 'developer', 'designer', 'marketer', 'salesperson', 'support'
    skill_level: int  # 1-100
    work_speed: float
    reliability: float
    personality_traits: List[str]
    availability: str  # 'available', 'unavailable', 'overloaded'
    current_workload: float

@dataclass
class Task:
    """Represents an actionable unit of work."""
    id: str
    name: str
    priority: TaskPriority
    deadline: Optional[int]
    dependencies: List[str]
    impact: Dict[str, float]  # e.g. {'product_progress': 10, 'users': 500, 'revenue': 2000}
    status: TaskStatus
    assigned_to: Optional[str] = None

@dataclass
class CompanyState:
    """Core business telemetry for the startup."""
    budget: float
    burn_rate: float
    revenue: float
    product_progress: float
    customer_satisfaction: float  # 0.0 - 1.0
    team_morale: float  # 0.0 - 1.0
    valuation: float = 500_000.0  # Pre-seed starting valuation
    users: int = 0
    growth_rate: float = 0.0  # Percentage daily user growth

@dataclass
class Event:
    """Represents an external disruption event."""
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
    max_days: int  # 0 = dynamic mode (run until win/lose)
    random_seed: int
    current_phase: StartupPhase = StartupPhase.MVP
    mode: str = "fixed"  # "fixed" or "dynamic"

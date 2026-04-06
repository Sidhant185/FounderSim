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

@dataclass
class TeamMember:
    """Represents an employee or freelancer within the startup."""
    id: str  # Unique identifier for the team member
    name: str  # Display name
    role: str  # e.g., 'developer', 'designer', 'marketer', 'salesperson'
    skill_level: int  # Numeric representation of competence (e.g., 1-100)
    work_speed: float  # Multiplier dictating task completion velocity
    reliability: float  # Probability of output quality and bug introduction
    personality_traits: List[str]  # Behavioral modifiers e.g., ["Fast but Careless", "Prone to Burnout"]
    availability: str  # Tracking capacity status e.g., 'available', 'unavailable', 'overloaded'
    current_workload: float  # Quantifiable measure of current concurrent capacity overhead

@dataclass
class Task:
    """Represents an actionable unit of work for the product/company sprint."""
    id: str  # Unique identifier for the task
    name: str  # Short descriptive action (e.g., 'Build Landing Page')
    priority: TaskPriority  # Urgency categorization
    deadline: Optional[int]  # Hard or soft constraint step integer, None if no deadline restricts completion
    dependencies: List[str]  # List of Task IDs that must reach COMPLETED status before this begins
    impact: Dict[str, float]  # Downstream business metric adjustments (e.g., {'product_progress': 1.5, 'revenue': 0.5})
    status: TaskStatus  # Current progression state
    assigned_to: Optional[str] = None  # Bound TeamMember ID. None if unassigned

@dataclass
class CompanyState:
    """Represents the global telemetry tracking the startup's operational runway and momentum."""
    budget: float  # Liquid capital on hand; if 0, simulation terminates via bankruptcy
    burn_rate: float  # Daily operational and payroll cost expenditure
    revenue: float  # Current MRR or immediate capital flux
    product_progress: float  # Launch readiness scaling metric
    customer_satisfaction: float  # Market satisfaction elasticity (normalized score limiting revenue multiplier)
    team_morale: float  # Aggregate workforce health modifier controlling bug rates and turnover

@dataclass
class Event:
    """Represents a stochastic disruption that stresses the environment."""
    id: str  # Unique event identifier
    type: str  # Classification string e.g., 'server_crash', 'team_absence', 'urgent_client'
    description: str  # Contextual prompt for the AI CEO observation
    severity: EventSeverity  # Strategic difficulty matrix marker
    impact_on_state: Dict[str, Any]  # Targeted dictionary mapping state variable penalties/adjustments

@dataclass
class StartupState:
    """The master root configuration representing the exhaustive snapshot of the environment."""
    team_members: Dict[str, TeamMember]  # Addressable dictionary mapped by member ID
    tasks: Dict[str, Task]  # Dict of tracked workflow objects mapped by task ID
    company_state: CompanyState  # The operational health tracking object
    events: Dict[str, Event]  # Active and pending external disruptions affecting the timeline
    current_day: int  # Current physical step execution of the environment
    max_days: int  # Terminal boundary step triggering end-of-episode grader
    random_seed: int  # Fixed PRNG seed guaranteeing systemic trajectory determinism

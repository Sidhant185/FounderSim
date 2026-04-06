import json
import os
import random
import copy
from typing import Dict, Any, Tuple
from foundersim.state import (
    StartupState, CompanyState, TeamMember, Task, Event,
    TaskStatus, TaskPriority, EventSeverity
)
from foundersim.action import Action
from foundersim.reward import apply_action_effects, calculate_step_reward
from foundersim.events import generate_daily_event, apply_event_effects

class FounderSimEnv:
    """
    Core execution loop engine for the FounderSim environment.
    Follows a strict standard OpenEnv interface methodology.
    """
    
    def __init__(self):
        self._state: StartupState = None
        self.history = []
        self.max_days = 30  # Default episodic sprint horizon
        # Target execution directory mapping to dynamically locate task configs
        self._base_path = os.path.dirname(os.path.abspath(__file__))
        
    def _parse_task_config(self, task_name: str) -> Dict[str, Any]:
        """Loads and rigorously validates deterministic JSON task configurations."""
        task_file = os.path.join(self._base_path, "tasks", f"{task_name}.json")
        if not os.path.exists(task_file):
            raise FileNotFoundError(f"Missing task initialization state. Configuration {task_name}.json not found at {task_file}.")
            
        with open(task_file, "r") as f:
            data = json.load(f)
            
        # Hard Structural Validation ensuring JSON schemas map directly to active State objects
        required_keys = ["team_members", "tasks", "company_state", "events"]
        for key in required_keys:
            if key not in data:
                raise ValueError(f"CRITICAL PARSE ERROR: Invalid JSON state map. Missing required key: {key}")
                
        return data

    def reset(self, task_name: str = "easy", seed: int = 42) -> Dict[str, Any]:
        """
        Resets the environment to an immutable initial start state dynamically parsing JSON limits.
        
        Args:
            task_name (str): Difficulty selector ('easy', 'medium', 'hard') loading specific JSON bounds.
            seed (int): Fixed PRNG seed strictly enforcing physical determinism throughout iteration.
            
        Returns:
            Observation dictionary detailing the startup status upon strict initialization.
        """
        # Inject deterministic seed into the core Python random module mapping all subsequent stochastic triggers
        random.seed(seed)
        
        # Load structured parameters matching chosen difficulty string
        raw_data = self._parse_task_config(task_name)
        
        # Exhaustively parse and strictly type cast elements into memory objects
        team_members = {}
        for emp_id, emp_data in raw_data["team_members"].items():
            team_members[emp_id] = TeamMember(**emp_data)
            
        tasks = {}
        for task_id, task_data in raw_data["tasks"].items():
            # Native manual enum conversions since JSON natively casts strings
            task_data["priority"] = TaskPriority(task_data["priority"])
            task_data["status"] = TaskStatus(task_data["status"])
            tasks[task_id] = Task(**task_data)
            
        events = {}
        for evt_id, evt_data in raw_data["events"].items():
            evt_data["severity"] = EventSeverity(evt_data["severity"])
            events[evt_id] = Event(**evt_data)
            
        company_state = CompanyState(**raw_data["company_state"])
        
        # Override runtime max_days horizon if natively specified in JSON bounds, otherwise inherit defaults
        self.max_days = raw_data.get("max_days", 30)
        
        self._state = StartupState(
            team_members=team_members,
            tasks=tasks,
            company_state=company_state,
            events=events,
            current_day=0,
            max_days=self.max_days,
            random_seed=seed
        )
        
        # Obliterate operational history telemetry
        self.history = []
        
        return self._get_observation()
        
    def step(self, action: Action) -> Tuple[Dict[str, Any], float, bool, Dict[str, Any]]:
        """
        Advances the mathematical simulation by evaluating an AI CEO's action layer.
        
        Args:
            action (Action): A structurally parsed executive directive.
            
        Returns:
            Tuple containing:
            - formatted observation dictionary
            - reward (float) for continuous gradient step processing
            - done (bool) trigger for terminal boundary logic
            - info (dict) holding structural metadata tracking 
        """
        if not self._state:
            raise RuntimeError("Environment step() invoked iteratively before executing reset(). Initialization aborted.")
            
        # Log action chronologically
        self.history.append(action)
        
        # Isolate previous state to mathematically calculate delta shifts over execution sequence
        prev_state = copy.deepcopy(self._state)
        
        # 1. Determine external deterministic chaotic interference prior to action processing
        active_event = generate_daily_event(self._state)
        if active_event:
            self._state.events[active_event.id] = active_event
            self._state = apply_event_effects(self._state, active_event)
        
        # 2. Inject Agent's operational physical consequences directly to environment loop
        self._state = apply_action_effects(self._state, action)
        
        # Burn rate physically truncates capital payload constantly
        self._state.company_state.budget -= self._state.company_state.burn_rate
        
        # 3. Advance time 
        self._state.current_day += 1
        
        # 4. Assess chronological step reward constraints cleanly off previous parameters mapping
        reward = calculate_step_reward(prev_state, self._state)
        
        # 5. Trigger Binary terminal conditions preventing mathematically broken trajectories
        done = False
        termination_status = "running"
        
        if self._state.current_day >= self._state.max_days:
            done = True
            termination_status = "completed"
        elif self._state.company_state.budget <= 0:
            done = True
            termination_status = "bankrupt"
            
        info = {
            "current_day": self._state.current_day,
            "status": termination_status,
            "event": active_event.type if active_event else None
        }
        
        return self._get_observation(), float(reward), done, info
        
    def state(self) -> StartupState:
        """
        Returns the absolute transparent, fundamental telemetry structure.
        Crucial for grader modules calculating endgame boundaries.
        """
        return self._state
        
    def _get_observation(self) -> Dict[str, Any]:
        """
        Encodes specific fields from massive unified state variables into a 
        narrowed, comprehensible text-mapping optimized for LLM comprehension.
        """
        if not self._state:
            return {}
            
        return {
            "day_metrics": {
                "day": self._state.current_day,
                "days_remaining": self._state.max_days - self._state.current_day,
            },
            "financial_metrics": {
                "budget": round(self._state.company_state.budget, 2),
                "burn_rate": round(self._state.company_state.burn_rate, 2),
                "revenue": round(self._state.company_state.revenue, 2),
            },
            "health_metrics": {
                "product_progress": round(self._state.company_state.product_progress, 2),
                "customer_satisfaction": round(self._state.company_state.customer_satisfaction, 2),
                "team_morale": round(self._state.company_state.team_morale, 2),
            },
            "operational_status": {
                "team_count": len(self._state.team_members),
                "active_tasks": len(self._state.tasks),
                "active_crises": len(self._state.events)
            }
        }

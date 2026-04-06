import random
from typing import Dict, Any, Tuple
from foundersim.state import StartupState, CompanyState
from foundersim.action import Action

class FounderSimEnv:
    """
    Core execution loop engine for the FounderSim environment.
    Follows a strict standard OpenEnv interface methodology.
    """
    
    def __init__(self):
        self._state: StartupState = None
        self.history = []
        self.max_days = 30  # Default episodic sprint horizon
        
    def reset(self, task_name: str = "easy", seed: int = 42) -> Dict[str, Any]:
        """
        Resets the environment to an immutable initial start state.
        
        Args:
            task_name (str): Difficulty selector ('easy', 'medium', 'hard') loading specific JSON limits.
            seed (int): Fixed PRNG seed strictly enforcing trajectory determinism.
            
        Returns:
            Observation dictionary detailing the startup status upon initialization.
        """
        # Inject deterministic seed into the core Python random module mapping future events
        random.seed(seed)
        
        # TODO: Replace explicit stub with a JSON task configurator loader for the designated task_name
        dummy_company = CompanyState(
            budget=100000.0,
            burn_rate=5000.0,
            revenue=0.0,
            product_progress=0.0,
            customer_satisfaction=1.0,
            team_morale=1.0
        )
        
        self._state = StartupState(
            team_members={},
            tasks={},
            company_state=dummy_company,
            events={},
            current_day=1,
            max_days=self.max_days,
            random_seed=seed
        )
        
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
            raise RuntimeError("Environment step() invoked iteratively before executing reset().")
            
        # Log action chronologically
        self.history.append(action)
        
        # === START OF DAILY LOGIC ENGINE IMPLEMENTATION PLACEHOLDER ===
        # Future architecture mapping:
        # 1. Parse and apply `action` effects altering states / tasks / team morale.
        # 2. Trigger probabilistic Event engine driven by PRNG.
        # 3. Calculate dense operational task progression / decay.
        # === END LOGIC ===
        
        # Advance temporal resolution
        self._state.current_day += 1
        
        # Resolve simplified baseline financial drain placeholder
        self._state.company_state.budget -= self._state.company_state.burn_rate
        
        # Establish binary terminal boundaries determining Episode completion
        done = False
        if self._state.current_day > self._state.max_days:
            done = True
        elif self._state.company_state.budget <= 0:
            done = True  # Hard bankruptcy termination condition
            
        # Dummy evaluators pending grader.py implementation
        reward = 0.0
        info = {
            "current_day": self._state.current_day,
            "actions_executed": len(self.history),
            "budget_remaining": self._state.company_state.budget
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

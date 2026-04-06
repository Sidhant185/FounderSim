import json
import os
import random
import copy
from typing import Dict, Any, Tuple
from foundersim.state import (
    StartupState, CompanyState, TeamMember, Task, Event,
    TaskStatus, TaskPriority, EventSeverity, StartupPhase
)
from foundersim.action import Action
from foundersim.reward import apply_action_effects, calculate_step_reward
from foundersim.events import generate_daily_event, apply_event_effects

# Phase thresholds
PHASE_THRESHOLDS = {
    StartupPhase.MVP:         {"valuation": 0,           "users": 0},
    StartupPhase.GROWTH:      {"valuation": 2_000_000,   "users": 1_000},
    StartupPhase.SCALING:     {"valuation": 50_000_000,  "users": 50_000},
    StartupPhase.HYPERGROWTH: {"valuation": 250_000_000, "users": 250_000},
}

UNICORN_VALUATION = 1_000_000_000
MAX_SAFETY_STEPS = 500  # Hard ceiling to prevent runaway dynamic episodes


class FounderSimEnv:
    """Core simulation engine for the FounderSim OpenEnv environment."""

    def __init__(self):
        self._state: StartupState = None
        self.history = []
        self._id_counter = 0
        self._base_path = os.path.dirname(os.path.abspath(__file__))

    def _next_id(self, prefix: str) -> str:
        """Generates a deterministic, sequential ID."""
        self._id_counter += 1
        return f"{prefix}_{self._id_counter:04d}"

    # ── Config Loading ──

    def _parse_task_config(self, task_name: str) -> Dict[str, Any]:
        task_file = os.path.join(self._base_path, "tasks", f"{task_name}.json")
        if not os.path.exists(task_file):
            raise FileNotFoundError(f"Task config '{task_name}.json' not found at {task_file}")
        with open(task_file, "r") as f:
            data = json.load(f)
        for key in ["team_members", "tasks", "company_state", "events"]:
            if key not in data:
                raise ValueError(f"Invalid task config: missing '{key}'")
        return data

    # ── Phase Detection ──

    @staticmethod
    def _determine_phase(cs: CompanyState) -> StartupPhase:
        """Determines startup phase based on valuation and users."""
        phase = StartupPhase.MVP
        for p in [StartupPhase.GROWTH, StartupPhase.SCALING, StartupPhase.HYPERGROWTH]:
            thresh = PHASE_THRESHOLDS[p]
            if cs.valuation >= thresh["valuation"] and cs.users >= thresh["users"]:
                phase = p
        return phase

    # ── Growth Economics ──

    @staticmethod
    def _apply_daily_economics(state: StartupState):
        """Applies organic daily user growth, revenue generation, and valuation update."""
        cs = state.company_state

        # 1. Organic user growth: base rate * satisfaction modifier
        if cs.users > 0 and cs.growth_rate > 0:
            new_users = int(cs.users * cs.growth_rate * cs.customer_satisfaction)
            cs.users += max(0, new_users)

        # 2. Revenue scales with users and product quality
        daily_revenue = (cs.users * 0.05) * (cs.product_progress / 100.0) * cs.customer_satisfaction
        cs.revenue += round(daily_revenue, 2)

        # 3. Revenue offsets burn
        cs.budget += cs.revenue

        # 4. Burn rate
        cs.budget -= cs.burn_rate

        # 5. Valuation = revenue multiple + user multiple, phase-adjusted
        revenue_multiple = cs.revenue * 12  # Annualised revenue x1
        user_value = cs.users * 50  # $50 per user base
        raw_valuation = revenue_multiple + user_value
        # Valuation only ratchets upward (down-rounds are rare in sim)
        cs.valuation = max(cs.valuation, raw_valuation)

        # 6. Growth rate slowly decays without marketing/product effort
        cs.growth_rate = max(0.0, cs.growth_rate * 0.998)

    # ── Core Interface ──

    def reset(self, task_name: str = "easy", seed: int = 42, mode: str = None) -> Dict[str, Any]:
        """Initialises environment from a task JSON config."""
        random.seed(seed)
        raw = copy.deepcopy(self._parse_task_config(task_name))

        team = {eid: TeamMember(**ed) for eid, ed in raw["team_members"].items()}
        tasks = {}
        for tid, td in raw["tasks"].items():
            td["priority"] = TaskPriority(td["priority"])
            td["status"] = TaskStatus(td["status"])
            tasks[tid] = Task(**td)
        events = {}
        for evid, evd in raw["events"].items():
            evd["severity"] = EventSeverity(evd["severity"])
            events[evid] = Event(**evd)
        cs = CompanyState(**raw["company_state"])

        config_mode = mode or raw.get("mode", "fixed")
        max_days = raw.get("max_days", 150)
        if config_mode == "dynamic":
            max_days = MAX_SAFETY_STEPS

        self._state = StartupState(
            team_members=team,
            tasks=tasks,
            company_state=cs,
            events=events,
            current_day=0,
            max_days=max_days,
            random_seed=seed,
            current_phase=self._determine_phase(cs),
            mode=config_mode,
        )
        self.history = []
        self._id_counter = 0
        return self._get_observation()

    def step(self, action: Action) -> Tuple[Dict[str, Any], float, bool, Dict[str, Any]]:
        """Executes one simulation day."""
        if not self._state:
            raise RuntimeError("Call reset() before step().")

        self.history.append(action)
        prev_state = copy.deepcopy(self._state)

        # 1. Events
        event = generate_daily_event(self._state)
        if event:
            self._state.events[event.id] = event
            self._state = apply_event_effects(self._state, event, id_gen=self._next_id)

        # 2. Agent action
        self._state = apply_action_effects(self._state, action, id_gen=self._next_id)

        # 3. Daily economics (growth, revenue, valuation, burn)
        self._apply_daily_economics(self._state)

        # 4. Advance time
        self._state.current_day += 1

        # 5. Update phase
        self._state.current_phase = self._determine_phase(self._state.company_state)

        # 6. Reward
        reward = calculate_step_reward(prev_state, self._state)

        # 7. Terminal conditions
        done = False
        status = "running"
        cs = self._state.company_state

        if cs.valuation >= UNICORN_VALUATION:
            done = True
            status = "unicorn"
        elif cs.budget <= 0:
            done = True
            status = "bankrupt"
        elif self._state.mode == "fixed" and self._state.current_day >= self._state.max_days:
            done = True
            status = "completed"
        elif self._state.current_day >= MAX_SAFETY_STEPS:
            done = True
            status = "timeout"

        info = {
            "current_day": self._state.current_day,
            "status": status,
            "phase": self._state.current_phase.value,
            "event": event.type if event else None,
        }
        return self._get_observation(), float(reward), done, info

    def state(self) -> StartupState:
        return self._state

    # ── Observation ──

    def _get_observation(self) -> Dict[str, Any]:
        if not self._state:
            return {}
        cs = self._state.company_state
        days_left = self._state.max_days - self._state.current_day if self._state.mode == "fixed" else "∞"
        return {
            "day_metrics": {
                "day": self._state.current_day,
                "days_remaining": days_left,
                "phase": self._state.current_phase.value,
            },
            "financial_metrics": {
                "budget": round(cs.budget, 2),
                "burn_rate": round(cs.burn_rate, 2),
                "revenue": round(cs.revenue, 2),
                "valuation": round(cs.valuation, 2),
            },
            "growth_metrics": {
                "users": cs.users,
                "growth_rate": round(cs.growth_rate, 4),
            },
            "health_metrics": {
                "product_progress": round(cs.product_progress, 2),
                "customer_satisfaction": round(cs.customer_satisfaction, 2),
                "team_morale": round(cs.team_morale, 2),
            },
            "operational_status": {
                "team_count": len(self._state.team_members),
                "active_tasks": len(self._state.tasks),
                "active_crises": len(self._state.events),
            },
        }

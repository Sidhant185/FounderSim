import json
import os
import random
import copy
from typing import Dict, Any, Tuple, List
from foundersim.state import (
    StartupState, CompanyState, TeamMember, Task, Event,
    TaskStatus, TaskPriority, EventSeverity, StartupPhase
)
from foundersim.action import Action
from foundersim.reward import apply_action_effects, calculate_step_reward
from foundersim.events import generate_daily_event, apply_event_effects
from foundersim.memory import MemoryEntry, LongTermEntry
from foundersim.analysis import DecisionMetrics, compute_play_style, compute_decision_quality

# Phase thresholds
PHASE_THRESHOLDS = {
    StartupPhase.MVP:         {"valuation": 0,           "users": 0},
    StartupPhase.GROWTH:      {"valuation": 2_000_000,   "users": 1_000},
    StartupPhase.SCALING:     {"valuation": 50_000_000,  "users": 50_000},
    StartupPhase.HYPERGROWTH: {"valuation": 250_000_000, "users": 250_000},
}

UNICORN_VALUATION = 1_000_000_000
MAX_SAFETY_STEPS = 500


class FounderSimEnv:
    """Core simulation engine for the FounderSim OpenEnv environment."""

    def __init__(self):
        self._state: StartupState = None
        self.history = []
        self._id_counter = 0
        self.metrics = DecisionMetrics()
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
        phase = StartupPhase.MVP
        for p in [StartupPhase.GROWTH, StartupPhase.SCALING, StartupPhase.HYPERGROWTH]:
            thresh = PHASE_THRESHOLDS[p]
            if cs.valuation >= thresh["valuation"] and cs.users >= thresh["users"]:
                phase = p
        return phase

    # ── Economics ──

    @staticmethod
    def _apply_daily_economics(state: StartupState):
        """Daily revenue (flow), cash flow, and valuation update."""
        cs = state.company_state

        # 1. Organic user growth
        if cs.users > 0 and cs.growth_rate > 0:
            new_users = int(cs.users * cs.growth_rate * cs.customer_satisfaction)
            cs.users += max(0, new_users)

        # 2. Daily revenue (recalculated, not accumulated)
        cs.daily_revenue = round(
            (cs.users * 0.05) * (cs.product_progress / 100.0) * cs.customer_satisfaction, 2
        )
        cs.total_revenue += cs.daily_revenue

        # 3. Cash flow
        cs.budget += cs.daily_revenue
        cs.budget -= cs.burn_rate

        # 4. Valuation (ARR-based with growth premium)
        arr = cs.daily_revenue * 365
        revenue_component = arr * 8
        user_component = cs.users * 30
        growth_premium = cs.growth_rate * cs.valuation * 2
        raw_val = revenue_component + user_component + growth_premium
        cs.valuation = max(cs.valuation, raw_val)

        # 5. Growth decay
        cs.growth_rate = max(0.0, cs.growth_rate * 0.997)

    # ── Task Lifecycle ──

    def _advance_tasks(self):
        """Progress all in-progress tasks based on assigned employee output."""
        completed_this_step = []

        for tid, task in self._state.tasks.items():
            if task.status != TaskStatus.IN_PROGRESS or not task.assigned_to:
                continue
            emp = self._state.team_members.get(task.assigned_to)
            if not emp or emp.availability != "available":
                continue

            # Multi-factor output
            load_ratio = emp.capacity / max(1, emp.current_load)
            workload_penalty = min(1.0, load_ratio)
            effective_output = (
                emp.skill * emp.health * emp.mental_state
                * workload_penalty * emp.reliability
            )

            task.progress_points += effective_output

            if task.progress_points >= task.effort_points:
                task.status = TaskStatus.COMPLETED
                completed_this_step.append(tid)

        # Apply completion effects
        cs = self._state.company_state
        for tid in completed_this_step:
            task = self._state.tasks[tid]
            cs.product_progress += task.impact.get("product_progress", 0)
            cs.users += int(task.impact.get("users", 0))
            cs.daily_revenue += task.impact.get("revenue", 0)
            cs.customer_satisfaction = min(
                1.0, cs.customer_satisfaction + task.impact.get("customer_satisfaction", 0)
            )
            cs.growth_rate += task.impact.get("growth_rate", 0)

            # Free employee load
            if task.assigned_to and task.assigned_to in self._state.team_members:
                emp = self._state.team_members[task.assigned_to]
                emp.current_load = max(0, emp.current_load - task.effort_points)
            task.assigned_to = None

        # Unlock blocked tasks whose dependencies are now met
        for task in self._state.tasks.values():
            if task.status == TaskStatus.BLOCKED:
                if not task.dependencies or all(
                    self._state.tasks.get(d) and self._state.tasks[d].status == TaskStatus.COMPLETED
                    for d in task.dependencies
                ):
                    task.status = TaskStatus.PENDING

    # ── Employee Physics ──

    def _update_employee_physics(self):
        """Daily health/mental_state updates based on workload."""
        for emp in self._state.team_members.values():
            if emp.availability == "burned_out":
                emp.health = min(1.0, emp.health + 0.02)
                emp.mental_state = min(1.0, emp.mental_state + 0.03)
                if emp.health >= 0.5 and emp.mental_state >= 0.5:
                    emp.availability = "available"
                continue

            if emp.availability == "unavailable":
                emp.health = min(1.0, emp.health + 0.05)
                if emp.health >= 0.7:
                    emp.availability = "available"
                continue

            # Active employee
            if emp.current_load > emp.capacity:
                overload_ratio = emp.current_load / max(1, emp.capacity)
                emp.health = max(0.0, emp.health - 0.02 * overload_ratio)
                emp.mental_state = max(0.0, emp.mental_state - 0.03 * overload_ratio)
            else:
                emp.health = min(1.0, emp.health + 0.01)
                emp.mental_state = min(1.0, emp.mental_state + 0.02)

            # Burnout collapse
            if emp.health < 0.15 or emp.mental_state < 0.1:
                emp.availability = "burned_out"
                for task in self._state.tasks.values():
                    if task.assigned_to == emp.id:
                        task.assigned_to = None
                        task.status = TaskStatus.PENDING
                        emp.current_load = max(0, emp.current_load - task.effort_points)

        # Aggregate morale impact from team health
        healths = [e.health for e in self._state.team_members.values()]
        if healths:
            avg_health = sum(healths) / len(healths)
            if avg_health < 0.5:
                self._state.company_state.team_morale = max(
                    0.0, self._state.company_state.team_morale - 0.01
                )

    # ── Memory Integration ──

    def _update_memory(self, action: Action, event: Event, reward: float, prev_state: StartupState):
        mem = self._state.memory
        cs = self._state.company_state
        prev_cs = prev_state.company_state

        # Short-Term
        key_changes = {
            "budget": round(cs.budget - prev_cs.budget, 2),
            "users": cs.users - prev_cs.users,
            "daily_revenue": round(cs.daily_revenue - prev_cs.daily_revenue, 2),
            "valuation": round(cs.valuation - prev_cs.valuation, 2),
        }
        mem.short_term.record(MemoryEntry(
            day=self._state.current_day,
            action_type=action.action_type.value,
            target_id=action.target_id,
            event_type=event.type if event else None,
            reward=round(reward, 4),
            key_changes=key_changes,
        ))

        # Pattern Memory
        act_type = action.action_type.value
        mem.patterns.update_action(act_type)

        # Detect overload
        for emp in self._state.team_members.values():
            if emp.current_load > emp.capacity * 1.2:
                mem.patterns.overload_incidents += 1
                break

        # Detect idle (no meaningful state change)
        if abs(sum(key_changes.values())) < 1.0:
            mem.patterns.idle_steps += 1

        # Track completions
        for tid, task in self._state.tasks.items():
            prev_task = prev_state.tasks.get(tid)
            if task.status == TaskStatus.COMPLETED and prev_task and prev_task.status != TaskStatus.COMPLETED:
                mem.patterns.tasks_completed += 1

        # Track missed deadlines
        for task in self._state.tasks.values():
            if (task.deadline and self._state.current_day == task.deadline + 1
                    and task.status != TaskStatus.COMPLETED):
                mem.patterns.missed_deadlines += 1

        mem.patterns.update_trend(reward)

        # Long-Term Memory
        milestones = [
            (cs.users >= 1000 and prev_cs.users < 1000, "milestone", "Reached 1,000 users", 0.5),
            (cs.users >= 10000 and prev_cs.users < 10000, "milestone", "Reached 10,000 users", 0.7),
            (cs.users >= 100000 and prev_cs.users < 100000, "milestone", "Reached 100,000 users", 0.9),
            (cs.valuation >= 10_000_000 and prev_cs.valuation < 10_000_000, "milestone", "Valuation hit $10M", 0.7),
            (cs.valuation >= 100_000_000 and prev_cs.valuation < 100_000_000, "milestone", "Valuation hit $100M", 0.9),
            (cs.budget < 5000 and prev_cs.budget >= 5000, "crisis", "Budget critically low", 0.8),
            (cs.team_morale < 0.3 and prev_cs.team_morale >= 0.3, "crisis", "Team morale collapsed", 0.7),
        ]
        for condition, category, desc, impact in milestones:
            if condition:
                mem.long_term.record(LongTermEntry(
                    day=self._state.current_day, category=category,
                    description=desc, impact=impact,
                ))

        if event and event.severity.value in ("critical", "high"):
            mem.long_term.record(LongTermEntry(
                day=self._state.current_day, category="crisis",
                description=event.description, impact=0.6,
            ))

    # ── Core Interface ──

    def reset(self, task_name: str = "easy", seed: int = 42, mode: str = None) -> Dict[str, Any]:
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
        self.metrics = DecisionMetrics()
        return self._get_observation()

    def _update_metrics(self, action: Action):
        self.metrics.total_actions += 1
        act = action.action_type.value
        self.metrics.action_distribution[act] = self.metrics.action_distribution.get(act, 0) + 1
        
        if act in ("hire_full_time", "hire_freelancer"):
            self.metrics.hires_made += 1
        elif act == "fire_employee":
            self.metrics.fires_made += 1
        elif act == "allocate_budget":
            dept = action.parameters.get("department", "general")
            amt = action.parameters.get("amount", 0)
            self.metrics.budget_spent[dept] = self.metrics.budget_spent.get(dept, 0) + amt

        self.metrics.tasks_completed = sum(1 for t in self._state.tasks.values() if t.status == TaskStatus.COMPLETED)
        self.metrics.tasks_missed_deadline = sum(1 for t in self._state.tasks.values() 
                                                 if t.deadline and self._state.current_day > t.deadline and t.status != TaskStatus.COMPLETED)
                                                 
        healths = [e.health for e in self._state.team_members.values()]
        mentals = [e.mental_state for e in self._state.team_members.values()]
        self.metrics.avg_team_health = sum(healths) / len(healths) if healths else 1.0
        self.metrics.avg_team_mental = sum(mentals) / len(mentals) if mentals else 1.0

        self.metrics.play_style = compute_play_style(self.metrics)
        self.metrics.decision_quality = compute_decision_quality(self.metrics, len(self._state.tasks))

    def step(self, action: Action) -> Tuple[Dict[str, Any], float, bool, Dict[str, Any]]:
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

        # 3. Task lifecycle (progress + completion)
        self._advance_tasks()

        # 4. Daily economics
        self._apply_daily_economics(self._state)

        # 5. Employee physics (health/mental degradation or recovery)
        self._update_employee_physics()

        # 6. Advance time
        self._state.current_day += 1

        # 7. Update phase
        self._state.current_phase = self._determine_phase(self._state.company_state)

        # 8. Reward
        reward = calculate_step_reward(prev_state, self._state)

        # 8b. Update Memory
        self._update_memory(action, event, reward, prev_state)
        
        # 8c. Update Metrics
        self._update_metrics(action)

        # 9. Terminal conditions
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
            "metrics": self.metrics,
        }
        return self._get_observation(), float(reward), done, info

    def state(self) -> StartupState:
        return self._state

    # ── Observation ──

    def _get_observation(self) -> Dict[str, Any]:
        if not self._state:
            return {}
        cs = self._state.company_state
        days_left = self._state.max_days - self._state.current_day if self._state.mode == "fixed" else "unlimited"

        return {
            "day": self._state.current_day,
            "days_remaining": days_left,
            "phase": self._state.current_phase.value,
            "budget": round(cs.budget, 2),
            "burn_rate": round(cs.burn_rate, 2),
            "daily_revenue": round(cs.daily_revenue, 2),
            "valuation": round(cs.valuation, 2),
            "users": cs.users,
            "growth_rate": round(cs.growth_rate, 4),
            "product_progress": round(cs.product_progress, 2),
            "customer_satisfaction": round(cs.customer_satisfaction, 2),
            "team_morale": round(cs.team_morale, 2),
            "team": {
                eid: {
                    "name": emp.name,
                    "role": emp.role,
                    "skill": emp.skill,
                    "capacity": emp.capacity,
                    "current_load": emp.current_load,
                    "health": round(emp.health, 2),
                    "mental_state": round(emp.mental_state, 2),
                    "availability": emp.availability,
                }
                for eid, emp in self._state.team_members.items()
            },
            "tasks": {
                tid: {
                    "name": task.name,
                    "priority": task.priority.value,
                    "status": task.status.value,
                    "effort": task.effort_points,
                    "progress": round(task.progress_points, 1),
                    "deadline": task.deadline,
                    "assigned_to": task.assigned_to,
                    "dependencies": task.dependencies,
                    "deps_met": all(
                        self._state.tasks.get(d) and self._state.tasks[d].status == TaskStatus.COMPLETED
                        for d in task.dependencies
                    ) if task.dependencies else True,
                }
                for tid, task in self._state.tasks.items()
            },
            "memory": {
                "recent_actions": self._state.memory.short_term.recent_actions()[-3:],
                "recent_events": [e.event_type for e in self._state.memory.short_term.entries if e.event_type][-3:],
                "insights": self._state.memory.generate_insights(),
                "pattern_warnings": self._state.memory.generate_pattern_warnings(),
            }
        }

"""Baseline LLM agent for FounderSim using OpenAI GPT-4o."""

import os
import json
import time
from typing import Dict, Any
from dotenv import load_dotenv
from openai import OpenAI

from foundersim.env import FounderSimEnv
from foundersim.action import Action, ActionType
from foundersim.grader import evaluate_episode

load_dotenv()

# Setup OpenAI Client
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    print("❌ ERROR: OPENAI_API_KEY is missing from .env. The agent cannot run without it.")
    exit(1)

client = OpenAI(api_key=api_key)

SYSTEM_PROMPT = """You are the AI CEO of a startup. Your goal is to reach a $1,000,000,000 valuation (unicorn) without running out of budget.

You will receive an observation JSON detailing the current state:
- Current Phase, Day, Budget, Revenue, Valuation, Users, Growth.
- Tasks: Check progress, effort, priorities, deadlines, and dependencies.
- Team: Check skill, capacity, load, health, and availability. Prevent burnout!
- Memory: Read insights and follow warnings to fix mistakes.

Available Action Types:
- assign_task (target_id: task_id, secondary_id: emp_id)
- reassign_task (target_id: task_id, secondary_id: new_emp_id)
- hire_full_time (parameters: {"role": "developer/designer/marketer/salesperson", "cost": 8000})
- hire_freelancer (parameters: {"role": "developer/etc", "cost": 3000})
- fire_employee (target_id: emp_id)
- delay_task (target_id: task_id)
- change_task_priority (target_id: task_id, parameters: {"priority": "low/medium/high/critical"})
- toggle_speed_focus (boosts progress, drops quality/morale)
- toggle_revenue_focus (boosts daily revenue, drops progress)
- allocate_budget (parameters: {"department": "engineering/marketing/sales", "amount": 5000})
- redistribute_workload (balances all team members uniformly)
- control_burn_rate (reduces burn rate by 10%, drops morale)
- pause_non_critical_work (unassigns all low/medium priority tasks to rest the team)
- respond_to_event (boosts progress on an active CRISIS task)

Important Rules:
1. Ensure a task passes all dependencies before assigning.
2. Ensure you have sufficient budget before hiring or allocating budget.
3. If an employee's `current_load` exceeds `capacity`, their health drops and they will burn out.
4. Heed memory warnings (e.g., if you are repeating actions too much, try something else).
5. If there is a CRISIS task, prioritize it immediately.

You must output a single, raw JSON object matching this schema exactly (no markdown formatting, no code blocks):
{
  "thought": "Your reasoning based on team health, active tasks, budget, and memories",
  "action_type": "<action_type>",
  "target_id": "<ID or null>",
  "secondary_id": "<ID or null>",
  "parameters": <dict or {}>
}"""

def fallback_parser(response_text: str) -> Action:
    """Attempts to clean up markdown or malformed JSON."""
    clean = response_text.strip()
    if clean.startswith("```json"):
        clean = clean[7:]
    if clean.startswith("```"):
        clean = clean[3:]
    if clean.endswith("```"):
        clean = clean[:-3]
    try:
        data = json.loads(clean.strip())
        act_type = ActionType(data["action_type"])
        return Action(
            action_type=act_type,
            target_id=data.get("target_id"),
            secondary_id=data.get("secondary_id"),
            parameters=data.get("parameters", {})
        )
    except Exception as e:
        print(f"  [Parse Error]: {e}. Fallback to redistribution.")
        return Action(action_type=ActionType.REDISTRIBUTE_WORKLOAD)

def run_agent_on_scenario(scenario_name: str, seed: int = 42):
    env = FounderSimEnv()
    obs = env.reset(scenario_name, seed=seed)
    
    print(f"\n==============================")
    print(f"🚀 SCENARIO: {scenario_name.upper()} (Seed: {seed})")
    print(f"==============================\n")
    
    done = False
    step = 0
    max_steps = 200 # prevent infinite loops

    while not done and step < max_steps:
        # Prepare observation prompt
        obs_json = json.dumps(obs, indent=2)
        
        # Prepare messages
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Current Observation:\n{obs_json}\nDecide on your next action (Raw JSON only):"}
        ]
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.2, # Low temperature for consistency
                max_tokens=400
            )
            
            raw_output = response.choices[0].message.content
            action = fallback_parser(raw_output)
            
        except Exception as e:
            print(f"  [API Error]: {e}. Agent pausing.")
            time.sleep(2)
            action = Action(action_type=ActionType.PAUSE_NON_CRITICAL_WORK)

        # Step the environment
        obs, reward, done, info = env.step(action)
        step += 1
        
        # Print progress
        target_str = str(action.target_id) if action.target_id else "None"
        status_line = f"Day {info['current_day']:<3} | Action: {action.action_type.value:<22} target: {target_str:<10} | "
        status_line += f"Health: {obs['team'].get('emp_01', {}).get('health', 0):.2f} | Val: ${int(obs['valuation']):,} | R: {reward:+.3f}"
        if info.get("event"):
            status_line += f"  ⚠️ Event: {info['event']}"
            
        print(status_line)
        
    print(f"\n🔚 Simulation Ended! Reason: {info['status']}")
    
    # Final Evaluation
    res = evaluate_episode(env._state, env.metrics)
    print(f"\n=== FINAL SCORES ===")
    print(f"Outcome:       {res['outcome']}")
    print(f"Total Score:   {res['final_score']}")
    print(f"Play Style:    {res['play_style']}")
    print("\n--- Breakdown ---")
    for k, v in res["breakdown"].items():
        print(f"  {k.title():<16}: {v}")
    print("==============================\n")


if __name__ == "__main__":
    for scenario in ["easy", "medium", "hard"]:
        run_agent_on_scenario(scenario)

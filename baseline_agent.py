import os
import sys
import json
from dotenv import load_dotenv
from openai import OpenAI
from foundersim.env import FounderSimEnv
from foundersim.action import Action, ActionType
from foundersim.grader import evaluate_episode


def get_action_from_model(client: OpenAI, observation: dict) -> Action:
    """Sends observation to GPT and parses the response into an Action."""
    prompt = f"""You are the CEO of a SaaS startup. Your goal: reach a $1B valuation (unicorn) without going bankrupt.

Current Status:
{json.dumps(observation, indent=2)}

Available actions (pick exactly one):
- assign_task: target_id=task_id, secondary_id=employee_id
- hire_full_time: parameters={{"cost": 8000, "role": "developer|marketer|salesperson"}}
- hire_freelancer: parameters={{"cost": 3000, "role": "developer"}}
- fire_employee: target_id=employee_id
- delay_task: target_id=task_id
- toggle_speed_focus: push product faster (hurts quality)
- toggle_revenue_focus: push revenue (slows product)
- allocate_budget: parameters={{"department": "marketing|engineering|sales", "amount": 5000}}
- redistribute_workload: balance team workload

Respond ONLY with JSON:
{{
  "action_type": "...",
  "target_id": null,
  "secondary_id": null,
  "parameters": {{}}
}}"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            response_format={"type": "json_object"},
            timeout=20.0,
        )
        data = json.loads(response.choices[0].message.content)
        try:
            action_type = ActionType(data.get("action_type", "").lower())
        except ValueError:
            action_type = ActionType.DELAY_TASK
        return Action(
            action_type=action_type,
            target_id=data.get("target_id"),
            secondary_id=data.get("secondary_id"),
            parameters=data.get("parameters", {}),
        )
    except Exception:
        return Action(action_type=ActionType.TOGGLE_SPEED_FOCUS)


def main():
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("ERROR: Set OPENAI_API_KEY in .env file.")
        sys.exit(1)

    client = OpenAI(api_key=api_key)
    env = FounderSimEnv()
    tasks = ["easy", "medium", "hard"]
    summary = {}

    for task_name in tasks:
        obs = env.reset(task_name=task_name, seed=42)
        done = False
        step = 0
        max_steps = 50

        print(f"\n{'='*40}")
        print(f"Starting: {task_name.upper()}")
        print(f"{'='*40}")

        while not done and step < max_steps:
            step += 1
            print(f"Step {step}/{max_steps}", flush=True)
            action = get_action_from_model(client, obs)
            obs, reward, done, info = env.step(action)

        ev = evaluate_episode(env.state())
        summary[task_name] = ev

        print(f"\n{'='*30}")
        print(f"Task: {task_name}")
        print(f"Outcome: {ev['outcome'].upper()}")
        print(f"Score: {ev['final_score']}")
        print(f"Valuation: ${ev['stats']['valuation']:,.0f}")
        print(f"Users: {ev['stats']['users']:,}")
        print(f"Revenue: ${ev['stats']['revenue']:,.0f}")
        print(f"Days: {ev['stats']['days']}")
        bd = ev["breakdown"]
        print(f"  Business: {bd['business']:.2f}")
        print(f"  Finance:  {bd['finance']:.2f}")
        print(f"  Team:     {bd['team']:.2f}")
        print(f"  Execution:{bd['execution']:.2f}")
        print(f"{'='*30}")

    print(f"\n{'='*30}")
    print("FINAL SUMMARY")
    print(f"{'='*30}")
    for t, ev in summary.items():
        print(f"{t.capitalize():8s} → {ev['outcome']:20s} Score: {ev['final_score']:.2f}  Val: ${ev['stats']['valuation']:>14,.0f}")
    print(f"{'='*30}\n")


if __name__ == "__main__":
    main()

import os
import sys
import json
from dotenv import load_dotenv
from openai import OpenAI
from foundersim.env import FounderSimEnv
from foundersim.action import Action, ActionType
from foundersim.grader import evaluate_episode

def get_action_from_model(client: OpenAI, observation: dict) -> Action:
    """
    Interfaces directly with the OpenAI API strictly generating a JSON formatted
    Action object leveraging the advanced reasoning of the 4o model iteration.
    """
    prompt = f"""
You are a startup CEO. Choose the best action to maximize business success. Respond ONLY in JSON format.

Current Status:
{json.dumps(observation, indent=2)}

Available Actions (choose action_type exactly from this list):
- assign_task (requires target_id, secondary_id)
- hire_full_time (requires parameters={{"cost": 8000, "role": "developer"}})
- fire_employee (requires target_id)
- delay_task (requires target_id)
- toggle_speed_focus

Output Format:
{{
  "action_type": "...",
  "target_id": "...",
  "secondary_id": "...",
  "parameters": {{}}
}}
"""
    try:
        # Utilize the flagship reasoning algorithm for stronger benchmark outcomes
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2, # Low temperature ensuring strict deterministic mappings
            response_format={"type": "json_object"},
            timeout=20.0
        )
        
        data = json.loads(response.choices[0].message.content)
        raw_type = data.get("action_type", "").lower()
        
        try:
            action_type = ActionType(raw_type)
        except ValueError:
            # Revert to safe delay flag bypassing LLM structural errors
            action_type = ActionType.DELAY_TASK
            
        return Action(
            action_type=action_type,
            target_id=data.get("target_id"),
            secondary_id=data.get("secondary_id"),
            parameters=data.get("parameters", {})
        )
        
    except Exception:
        # Failsafe ensures loop completion
        return Action(action_type=ActionType.DELAY_TASK)


def main():
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key or api_key == "your_api_key_here":
        print("CRITICAL ERROR: OPENAI_API_KEY explicitly missing from environment.")
        sys.exit(1)
        
    client = OpenAI(api_key=api_key)
    env = FounderSimEnv()
    
    tasks = ["easy", "medium", "hard"]
    summary_scores = {}
    
    for task_name in tasks:
        obs = env.reset(task_name=task_name, seed=42)
        done = False
        step_counter = 0
        max_steps = 20
        
        print(f"Starting Task: {task_name}")
        
        while not done and step_counter < max_steps:
            step_counter += 1
            print(f"Step {step_counter} / {max_steps}", flush=True)
            
            action = get_action_from_model(client, obs)
            obs, reward, done, info = env.step(action)
            
        # Execute Endgame Validation Logic
        final_eval = evaluate_episode(env.state())
        final_score = final_eval['final_score']
        breakdown = final_eval['breakdown']
        
        summary_scores[task_name.capitalize()] = final_score
        
        print("\n" + "="*30)
        print(f"Task: {task_name}")
        print(f"Final Score: {final_score}")
        print("\nBreakdown:")
        print(f"- Business: {breakdown['business']}")
        print(f"- Finance: {breakdown['finance']}")
        print(f"- Team: {breakdown['team']}")
        print(f"- Execution: {breakdown['execution']}")
        print("="*30 + "\n")
        
    # Flush Final Terminal Leaderboard Output
    print("======== FINAL SUMMARY ========")
    for task_name, score in summary_scores.items():
        print(f"{task_name}:\t{score}")
    print("==============================\n")


if __name__ == "__main__":
    main()

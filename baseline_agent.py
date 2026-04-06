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
    Interfaces directly with the OpenAI LLM endpoint, feeding it the structured 
    environmental observation payload and strictly parsing its JSON completion 
    outward into a formalized FounderSim Action object.
    """
    prompt = f"""
You are the AI CEO of a SaaS startup managing daily operations.
Your objective is to maximize customer satisfaction, product progress, and revenue while avoiding bankruptcy.

Current Operational Telemetry:
{json.dumps(observation, indent=2)}

Available actions (choose one mapping directly to operational priorities):
1. 'assign_task' (Requires target_id=task_id, secondary_id=employee_id)
2. 'hire_full_time' (Requires parameters={{"cost": 8000, "role": "developer"}})
3. 'fire_employee' (Requires target_id=employee_id)
4. 'delay_task' (Requires target_id=task_id)
5. 'toggle_speed_focus' (Burns quality for speed)

Output ONLY a raw JSON mapping specifying your exact execution strategy. Do not output markdown, pleasantries, or explanations.
Format exactly like this:
{{
  "action_type": "assign_task",
  "target_id": "optional_string_or_null",
  "secondary_id": "optional_string_or_null",
  "parameters": {{}}
}}
"""
    try:
        response = client.chat.completions.create(
            # Utilizing mini to drive efficient loops
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        data = json.loads(response.choices[0].message.content)
        
        raw_type = data.get("action_type", "").lower()
        
        # Soft validation ensuring we don't crash on LLM hallucinations
        try:
            action_type = ActionType(raw_type)
        except ValueError:
            # Revert to safe penalty default if parsed type fails bindings
            action_type = ActionType.DELAY_TASK
            
        return Action(
            action_type=action_type,
            target_id=data.get("target_id"),
            secondary_id=data.get("secondary_id"),
            parameters=data.get("parameters", {})
        )
        
    except Exception as e:
        # Fallback to delay task (slows pipeline down, ensures 100% loop completion organically)
        return Action(action_type=ActionType.DELAY_TASK)

def main():
    # Load standardized configuration
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("CRITICAL ERROR: OPENAI_API_KEY explicitly missing from environment.")
        print("Execution safely aborted. Please configure your API key to continue.")
        sys.exit(1)
        
    client = OpenAI(api_key=api_key)
    env = FounderSimEnv()
    
    # Chronological Evaluation Benchmark
    tasks = ["easy", "medium", "hard"]
    
    print("Initiating FounderSim OpenEnv Framework Execution...\n" + "="*50)
    
    for task_name in tasks:
        # Strictly lock PRNG configurations internally
        obs = env.reset(task_name=task_name, seed=42)
        done = False
        
        while not done:
            # 1. Feed LLM State
            action = get_action_from_model(client, obs)
            # 2. Iterate Physical Matrix
            obs, reward, done, info = env.step(action)
            
        # Compile execution boundaries
        final_eval = evaluate_episode(env.state())
        
        print(f"Task: {task_name} -> Score: {final_eval['final_score']}")
        print("Breakdown:")
        print(json.dumps(final_eval['breakdown'], indent=2))
        print("=" * 50)

if __name__ == "__main__":
    main()

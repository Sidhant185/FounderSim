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
    # Track massive observation loads explicitly
    print(f"\n[DEBUG] Observation payload formatted. Byte string length: {len(json.dumps(observation))}", flush=True)
    print(f"[DEBUG] Calling OpenAI API 'gpt-4o-mini' directly...", flush=True)
    
    try:
        # Enforcing aggressive 15 second request timeouts to protect loop stalls
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            response_format={"type": "json_object"},
            timeout=15.0
        )
        
        raw_content = response.choices[0].message.content
        print(f"[DEBUG] Received successful OpenAI response node payload: {raw_content}", flush=True)
        data = json.loads(raw_content)
        
        raw_type = data.get("action_type", "").lower()
        
        # Soft validation ensuring we don't crash on LLM hallucinations
        try:
            action_type = ActionType(raw_type)
        except ValueError:
            print(f"[DEBUG] Exception: Model generated non-compliant ActionType enum: '{raw_type}'. Firing safe Delay fallback.", flush=True)
            action_type = ActionType.DELAY_TASK
            
        return Action(
            action_type=action_type,
            target_id=data.get("target_id"),
            secondary_id=data.get("secondary_id"),
            parameters=data.get("parameters", {})
        )
        
    except Exception as e:
        # Prevent entire loop architecture breakdown if LLM errors or timeout crashes occur
        print(f"[DEBUG] Exception Handler Triggered over GPT Request: {str(e)}. Running deterministic delay injection.", flush=True)
        return Action(action_type=ActionType.DELAY_TASK)


def main():
    print("[DEBUG] Booting Baseline Agent sequence...", flush=True)
    
    # Load standardized configuration
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("[DEBUG] CRITICAL ERROR: OPENAI_API_KEY explicitly missing from environment.", flush=True)
        print("Execution safely aborted. Please configure your API key to continue.", flush=True)
        sys.exit(1)
        
    print("[DEBUG] API key loaded successfully.", flush=True)
        
    client = OpenAI(api_key=api_key)
    
    print("[DEBUG] Initializing base environmental logic engine...", flush=True)
    env = FounderSimEnv()
    
    # Chronological Evaluation Benchmark Array
    tasks = ["easy", "medium", "hard"]
    
    print("\nInitiating FounderSim OpenEnv Framework Execution...\n" + "="*50, flush=True)
    
    for task_name in tasks:
        print(f"[DEBUG] Triggering internal reset state for JSON mapping parameter: '{task_name}'...", flush=True)
        
        # Strictly lock PRNG configurations internally
        obs = env.reset(task_name=task_name, seed=42)
        done = False
        step_counter = 0
        
        while not done:
            step_counter += 1
            print(f"\n[DEBUG] --- Iteration Execution Pulse: Day / Step {step_counter} ---", flush=True)
            
            # Anti-Infinite Execution block ensuring endpoint stability
            if step_counter > 50:
                print(f"[DEBUG] HALT OVERRIDE: Process exceeded maximum threshold (50 logical steps) manually breaking out bounds.", flush=True)
                break
                
            # 1. Feed LLM State
            action = get_action_from_model(client, obs)
            
            # 2. Iterate Physical Matrix
            print(f"[DEBUG] Pushing mapped structural action into physics envelope logic: {action.action_type}", flush=True)
            obs, reward, done, info = env.step(action)
            print(f"[DEBUG] Physics engine successfully digested environment step payload. Termination Flag Status: {done}. Final Info telemetry log: {info}", flush=True)
            
        print(f"\n[DEBUG] Execution bounds organically triggered for {task_name}. Firing evaluation algorithms...", flush=True)
        # Compile execution boundaries
        final_eval = evaluate_episode(env.state())
        
        print(f"Task: {task_name} -> Score: {final_eval['final_score']}", flush=True)
        print("Breakdown:", flush=True)
        print(json.dumps(final_eval['breakdown'], indent=2), flush=True)
        print("=" * 50, flush=True)


if __name__ == "__main__":
    main()

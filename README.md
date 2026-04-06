# FounderSim
**AI CEO Benchmark Environment**

FounderSim is a realistic OpenEnv-compliant simulation where an AI agent acts as a startup CEO, navigating the path from a garage MVP to a $1B Unicorn, or facing bankruptcy along the way.

## Overview
The simulation requires the AI agent to manage tasks, team health, budget, runway, users, and valuation while responding to dynamic crises. 

### Why Another Benchmark?
Many AI benchmarks focus on executing single technical tasks (e.g., coding, browsing). FounderSim evaluates **long-term strategic thinking, resource allocation, and risk management**.

## 10-Layer Architecture

1. **Core Simulation**: Handles determinism, step cycles, and initialization.
2. **Business Economics**: Computes daily revenue flow, ARR logic, user growth, and firm valuation.
3. **Task Lifecycle**: A multi-factor worker output simulation. Completion requires skill, mental state, health, and a realistic workload penalty.
4. **Event Engine**: Phase-aware disruptive events that create real crisis tasks.
5. **Reward System**: Bounded continuous variables tracking growth alongside task completion, penalizing repetitive behaviors and team overloading.
6. **Decision Analysis System**: Tracks user actions to deduce Play Style (Aggressive, Conservative, Balanced, Chaotic) and Decision Quality.
7. **Grader**: Investor-grade review combining Business, Finance, Team Health, Execution, and strategic milestones into a final score (0 to 1).
8. **Cognitive Memory System**: A three-tier memory architecture (Short-term, Long-term, Pattern tracking) empowering the AI to avoid past mistakes and learn during the episode.
9. **Explainability**: Post-game causal chain breakdown of decisions making it easy to see *why* the AI succeeded or failed.
10. **Cinematic Dashboard**: A Streamlit interface to visualize the state, memories, decisions, and outcomes in real-time.

## The Cognitive Memory System
Included in the agent's observation is information from the memory system:
* **Short-Term Memory**: Rolls data from the last 5 steps to establish context.
* **Long-Term Memory**: Secure record of milestones and prior crises.
* **Pattern Memory**: Automatically detects workload abuse, missed deadlines, task completion trends, and idle runs. Provide direct insight prompts to the LLM observation window.

## Running the Dashboard
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running the Baseline Agent
Test a GPT-4o agent against the simulation:
```bash
python baseline_agent.py
```
*(Requires `OPENAI_API_KEY` to be defined in `.env`)*

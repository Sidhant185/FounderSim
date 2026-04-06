# FounderSim: Environment Design Document

## 1. Core Concept

**Overview**: FounderSim is a highly realistic simulated environment where an AI agent assumes the role of Chief Executive Officer (CEO) at a pre-launch SaaS startup. 

**Operational Structure**: The startup is compartmentalized into distinct, interdependent functional departments: Engineering, Marketing, Sales, Design, and Customer Support. The CEO must allocate resources, manage timelines, and mitigate crises across all these verticals.

**Temporal Progression**: The environment operates in discrete time steps, with each step definitively representing one operational day within the startup's timeline.

***
**Commit Message**: `feat: define core startup simulation concept and departmental structure`
***

## 2. Core Entities

### a) Team Members
Team members form the operational capability of the company. Each member belongs to a specific department and possesses unique, quantifiable attributes that govern their performance:

*   **Skill Level**: A metric determining the quality of output, speed of bug resolution, and ability to tackle high-complexity tasks.
*   **Work Speed**: The base rate at which the member progresses through assigned story points or task phases.
*   **Reliability**: The probability of introducing errors, bugs, or requiring rework upon task completion.
*   **Personality Traits**: Modifiers that dictate behavior and trade-offs (e.g., "Fast but Careless", "Slow but Accurate", "Prone to Burnout", "Resilient").
*   **Availability**: Represents real-time capacity. Members can become overloaded, temporarily unavailable (e.g., sick leave), or block down-stream tasks if over-assigned.

### b) Tasks
Tasks are the fundamental units of progress. The CEO must prioritize, instantiate, and assign them effectively:

*   **Priority**: Categorized strictly as Low, Medium, High, or Critical. Dictates the execution order for team members with multiple concurrent assignments.
*   **Deadline**: The hard or soft time constraint (measured in days) by which the task must be completed to avoid cascading penalties.
*   **Dependencies**: A directed acyclic graph mapping where certain tasks are structurally blocked until prerequisites are met (e.g., "Design Landing Page" strictly precedes "Build Landing Page").
*   **Impact**: The downstream effect on the company upon completion, quantified across Business Value, Revenue Impact, and Customer Impact.
*   **Status**: The real-time progression state of the task: Pending, In Progress, Blocked, or Completed.

### c) Company State
Macroscopic variables tracking the overall health, runway, and momentum of the startup:

*   **Financials**:
    *   *Budget*: Total liquid capital on hand. If this reaches zero, the simulation terminates.
    *   *Burn Rate*: Daily operational expenditures, heavily weighted by team payroll and overhead infrastructure.
    *   *Hiring Cost*: The financial penalty, recruitment expenditure, and time-lag associated with onboarding new staff.
*   **Revenue**: Cash flow that dynamically fluctuates based on successful feature launches, active marketing campaigns, and closed sales deals.
*   **Product Progress**: A composite metric representing the distance to a launch-ready state, factoring in missing features and known critical bugs.
*   **Customer Satisfaction**: A highly volatile metric influenced by product stability, delayed feature releases, and Customer Support efficiency.
*   **Team Morale**: An aggregate measure of workforce health. Low morale directly correlates with an increased chance of mistakes, slower work speed, and potential employee churn.

### d) Events (High Chaos System)
A stochastic injection of real-world disruptions designed to stress-test the CEO's adaptability and force rapid strategic reprioritization:

*   *Server Outages*: Requires immediate engineering pivots; severely damages customer satisfaction if not resolved within hours.
*   *Urgent Client Demands*: Offers high-revenue potential but disrupts carefully planned engineering sprints.
*   *Team Member Absence*: Sudden drops in departmental capacity necessitating emergency task re-assignment.
*   *Feature Requirement Changes*: Mid-pipeline scope adjustments that invalidate prior work and reset task progress.
*   *Marketing Campaign Failures*: Wasted capital that yields zero revenue increase and negatively impacts company momentum.

***
**Commit Message**: `feat: implement core entities including agent capabilities, task graphs, state trackers, and stochastic event engine`
***

## 3. Realism & Dynamics

The environment enforces a strict zero-sum trade-off ecosystem where no flawless decision paths exist:

*   **Heterogeneous Behavior**: Team members are distinct entities. Assigning a critical task to a highly skilled but "careless" developer carries a fundamentally different risk profile compared to an "accurate" but slow developer.
*   **Capacity & Burnout**: Over-assigning tasks mathematically degrades individual output quality and severely harms global team morale. Sustained over-utilization triggers burnout events.
*   **Growth Penalties**: Scaling the team (hiring) permanently increases future capacity but immediately consumes budget and incurs an onboarding phase where senior team productivity is drained to train the new hire.
*   **Temporal Decay**: Ignoring technical debt or delaying critical product updates directly bleeds Customer Satisfaction and delays Revenue realization.
*   **Trade-off Engine**: Every action has an equal and opposite reaction. Fast execution generates technical debt; prioritizing stability causes missed market windows; tight budgets extend the runway but stifle growth.

***
**Commit Message**: `feat: define realism dynamics, operational constraints, and systemic trade-offs`
***

## 4. Agent Goal

The overarching objective function for the AI CEO:

*   **Primary Objective**: Systematically maximize aggregate business success by the end of the simulation episode.
*   **Success Metrics**: A weighted endgame composite evaluated on:
    *   Total accumulated Revenue and MRR (Monthly Recurring Revenue) trajectory.
    *   Final Product Readiness (feature completeness relative to active bugs).
    *   End-state Customer Satisfaction scores.
*   **Secondary/Constraint Objectives**:
    *   *Team Health*: Maintaining high morale and preventing systemic burnout across the workforce.
    *   *Financial Sustainability*: Ensuring the company avoids bankruptcy throughout the high-pressure sprint.

***
**Commit Message**: `feat: establish objective functions, survival constraints, and evaluation metrics for the AI CEO`
***

## 5. Time & Episode Design

The temporal mechanics guiding the scope of the simulation:

*   **Step Resolution**: 1 observation/action Step = exactly 1 Day. Action spaces are evaluated, events are rolled, and state transitions occur at the daily cadence.
*   **Episode Horizon**: An episode represents a fixed, high-pressure time window representing an intensive startup sprint (e.g., the critical 14 or 30 days prior to a major product launch).
*   **Pacing**: State transitions mathematically reflect compounding pressure over time. Event severity and stakeholder expectations increase as the final deadline approaches, mirroring real-world launch cycles.

***
**Commit Message**: `feat: configure temporal step resolution and predefined episode bounds for the launch sprint`
***

## 6. Action Categories
The CEO's action space is discretized into highly structured choices grouped into five strategic categories.

### a) Task Management Actions
Granular control over the startup's active work streams:
*   **Assign Task**: Allocate an unassigned task to a valid team member.
*   **Reassign Task**: Pull a task from one member and give it to another (incurs a context-switching penalty).
*   **Change Task Priority**: Escalate a task to 'Critical' to pause other workflows, or demote it to 'Low'.
*   **Delay/Reschedule Task**: Push a deadline back (preserves quality but risks missing dependent milestones).

### b) Team Management Actions
Workforce scaling and capacity adjustments:
*   **Hire Full-time Employee**: Permanently increases capacity. High cost, significantly drains senior team productivity for a 3-day onboarding period.
*   **Hire Freelancer (Short-term)**: Temporary capacity boost. High monetary cost but requires no onboarding and doesn't impact long-term morale.
*   **Hire Intern**: Low cost, low skill. Used for low-priority tasks but prone to introducing bugs.
*   **Fire Employee**: Instantly removes capacity and recovers partial burn rate, but causes a massive, immediate drop in company-wide morale.
*   **Redistribute Workload**: Balances task allocations to prevent individual burnout.

### c) Financial Actions
Liquidity and runway management:
*   **Allocate Budget**: Shift funds between departments (e.g., heavily funding Marketing to drive revenue at the expense of Engineering).
*   **Approve/Reject Spending**: Make binary decisions on requested tool subscriptions, ad campaigns, or resources.
*   **Control Burn Rate**: Indirect levers such as halting all non-essential operational spending to extend the runway.

### d) Strategic Actions
High-level directional pivots affecting company-wide multipliers:
*   **Toggle Focus (Speed vs. Quality)**: Forces the engineering team to work faster globally, but dramatically increases the bug introduction rate. 
*   **Toggle Focus (Revenue vs. Stability)**: Shifts company-wide priorities to closing deals, pausing technical debt resolution.
*   **Accept/Reject Urgent Requests**: Decide whether to pivot the roadmap for a high-value custom client request.
*   **Shift Company Focus**: Dictates whether the current sprint is a 'Growth' phase or a 'Stability' phase.

### e) Crisis Management Actions
Emergency responses triggered by stochastic events:
*   **Respond to Events**: e.g., Deploying engineers to fix a server crash, or addressing a sudden public relations issue.
*   **Emergency Reassignment**: Overriding all current task locks to handle a critical zero-day bug.
*   **Pause Non-Critical Work**: Globally freezing low/medium priority tasks to recover team morale and bandwidth.

***
**Commit Message**: `feat: define core action categories encompassing task, team, finance, strategy, and crisis management`
***

## 7. Action Constraints
To mandate deliberate planning and prevent brute-force optimization, the action space is mathematically constrained:

*   **Action Point (AP) Limits**: The CEO has strictly limited bandwidth. The agent can execute a maximum of 2–3 major decisions per day/step. 
*   **Delayed Effects**: Certain decisions are asynchronous. Hiring a full-time employee takes time to recruit and onboard before they yield positive capacity. 
*   **Action Costs**: Every action consumes an intrinsic resource:
    *   *Money*: Hiring and marketing directly consume the budget.
    *   *Morale*: Firing, rejecting team requests, or reorganizing the company harms team health.
    *   *Time*: Reassigning tasks wastes a fraction of a day due to context switching.

***
**Commit Message**: `feat: implement action constraints, AP limits, and asynchronous effect delays`
***

## 8. Action Trade-offs
Every CEO decision fundamentally alters the environmental equilibrium:

*   **Hiring**: Improves long-term throughput capacity but immediately and permanently increases the burn rate, reducing budget runway.
*   **Overloading the Team**: Approving crunch time instantly accelerates task completion speed short-term, but guarantees a severe morale crash and an elevated bug rate in subsequent steps.
*   **Delaying Tasks**: Protects code quality and prevents burnout, but delays product launches and hurts deadlines.
*   **Accepting Client Requests**: Injects immediate capital (Revenue) but derails the product roadmap, delaying core functionality.

***
**Commit Message**: `feat: map zero-sum systemic trade-offs to the action space`
***

## 9. Action Impact
The propagation of action effects through the simulation variables:

*   **Company State**: Financial actions mutate `Budget` and `Burn Rate`. Strategic actions and launches govern `Revenue`. Crisis responses and technical debt management directly impact `Product Progress`.
*   **Team State**: Team management actions scale aggregate capacity. Task overload and crunch time negatively mutate `Morale` and individual `Workload`.
*   **Task State**: Task management actions actively transition tasks from pending states to operational states, altering `Progress` and resolving `Delays`.

***
**Commit Message**: `feat: establish input-output mappings between agent actions and environment state variables`
***

## 10. Decision Philosophy
The pedagogical framework governing the agent's simulated experience:

*   **Difficult Choices**: The environment is designed such that maximizing one metric inherently penalizes another. The agent is forced to make subjective executive choices.
*   **No Universal Optimum**: No single sequence of actions guarantees success across all scenarios. The optimal approach depends entirely on the initial team composition and the stochastic event seed.
*   **Rewarding Foresight**: The environment mathematically actively punishes reactive, random decisions. It consistently rewards long-term roadmap planning, maintaining financial buffers, and preemptively managing team burnout.

***
**Commit Message**: `feat: finalize decision philosophy and systemic punishment/reward mechanics`
***

## 11. Core Evaluation Metrics
The simulated environment continuously monitors startup health along four highly quantifiable metrics:

### a) Business Success (Primary)
The core objective function of the startup, quantifying market velocity:
*   **Revenue Growth**: Measured by Net New MRR (Monthly Recurring Revenue) generated during the timeline and immediate cash injections from custom requests.
*   **Product Progress**: The percentage completion of the core launch roadmap, penalized directly by the volume of unresolved critical bugs.
*   **Customer Satisfaction**: An aggregate elasticity score that bounds potential revenue growth.

### b) Financial Health
The runway and sustainability indicators:
*   **Remaining Budget**: Absolute capital left at the end of the sprint.
*   **Burn Rate Sustainability**: A calculation of runway (Budget / Daily Burn). If runway falls below 30 days, severe trajectory penalties apply.
*   **ROI of Decisions**: The ratio of capital deployed (Marketing, Freelancers) to actual business value generated.

### c) Team Health
Long-term human capital indicators minimizing attrition risk:
*   **Team Morale**: A normalized score (0.0 - 1.0) tracking aggregate psychological health.
*   **Workload Balance**: A variance metric. Lower variance means work is distributed evenly; high variance implies certain members are bottlenecked.
*   **Burnout Risk**: Tracks prolonged exposure to "Overload" status over rolling 7-day windows.

### d) Execution Efficiency
Micro-management capability and pipeline throughput:
*   **Task Completion Rate**: Velocity of moving tasks from 'Pending' to 'Completed'.
*   **Deadline Adherence**: Percentage of tasks completed prior to soft/hard constraints.
*   **Handling Dependencies**: Time wasted due to blocked tasks waiting on unassigned prerequisites.

***
**Commit Message**: `feat: define core evaluation metrics covering business, finance, team health, and execution efficiency`
***

## 12. Step-Based Reward System
To prevent sparse-reward issues inherent in RL training, the environment provides a dense, continuous scalar reward at every daily step:

*   **Positive Continuous Rewards**:
    *   *High-Impact Tasks*: Incremental product progress on critical-path roadmap items yields small daily rewards.
    *   *Metric Climbing*: Direct positive scalars for step-over-step increases in MRR or Customer Satisfaction.
    *   *Smart Hiring and Allocation*: A reward multiplier applied on days where Workload Balance variance is perfectly even.
*   **Negative Continuous Rewards**:
    *   *Deadline Misses*: Missing deadlines generates a persistent negative penalty every subsequent step.
    *   *Burnout Spikes*: Immediate negative scalars when a team member's status shifts to 'Overloaded'.
    *   *Poor Finance*: Large step penalty for hiring beyond total budget capacity.
    *   *Crisis Negligence*: A massive daily penalty for every step a critical event (e.g., Server Crash) goes unaddressed.
*   **Partial Progress**: Multi-day tasks provide fractional rewards corresponding to their daily completion percentage.

***
**Commit Message**: `feat: implement continuous, step-based dense reward functions mapping positive and negative actions`
***

## 13. Final Evaluation (End-of-Episode Scoring)
The endgame grader distills the entire trajectory into a normalized subset score ranging strictly from `0.0` to `1.0`.

*   **Weighted Aggregation**:
    *   *Business Success*: Highest weight (e.g., 50%)
    *   *Financial Health*: Critical secondary weight (e.g., 25%)
    *   *Team Health*: Reduces score if poor, but does not dominate (e.g., 15%)
    *   *Execution Efficiency*: Tie-breaker pacing weight (e.g., 10%)
*   **Failure Conditions**:
    *   *Bankruptcy*: If Budget <= 0, the simulation terminates. Immediate failure (Final score severely penalized to near 0).
    *   *Complete Product Failure*: If final critical bugs exceed functional features, max score truncates.
    *   *Extremely Low Customer Satisfaction*: Drops below a terminal threshold, resulting in massive scaling penalty to business success.

***
**Commit Message**: `feat: finalize end-of-episode scoring matrix, weights, and deterministic failure bounds`
***

## 14. Grader Design
The underlying evaluation engine is built on absolute determinism, essential for robust LLM/RL benchmarking.

*   **State Telemetry**: The grader meticulously tracks all state changes across time into an immutable history.
*   **Deterministic Evaluation**: There is zero randomness in the scoring function itself. The same inputs and sequence of actions must always mathematically produce the exact same score output.

***
**Commit Message**: `feat: ensure grader system architecture guarantees absolute determinism and trajectory reproducibility`
***

## 15. Output & Reporting System
Upon episode termination, the environment emits an observation structured as a comprehensive simulation report.

*   **Final Score**: A prominent, single scalar value bound strictly between 0.0 and 1.0.
*   **Performance Breakdown**:
    *   Business performance
    *   Financial health
    *   Team health
    *   Execution efficiency
*   **Timeline Summary**:
    *   *Key Decisions Made*
    *   *Major Events Handled*
    *   *Critical Mistakes or Successes*
*   **Narrative Feedback (Optional)**:
    *   LLM-friendly synthesized conclusions summarizing action consequences (e.g., *"Team morale collapsed due to prolonged developer overload."*)

***
**Commit Message**: `feat: define comprehensive output structure and telemetry reporting for the simulation end-state`
***

## 16. Agent Evaluation Tasks
To rigorously evaluate an AI CEO's capabilities across varying startup maturity stages and pressure levels, FounderSim establishes three standardized benchmark tasks. 

### Task 1: "Early Startup Setup" (Easy)
*   **Scenario Blueprint**:
    *   *Team*: Small but highly balanced workforce without overlapping dependencies.
    *   *Finances*: Budget is highly sufficient for the scope; burn rate is a non-issue.
    *   *Chaos*: Minimal. No severe server crashes or sudden client demands; event seeding is heavily suppressed.
*   **Objectives**:
    *   Assign pending sprint tasks efficiently to the right profile.
    *   Maintain high team morale across the sprint.
    *   Progress the product roadmap steadily without introducing severe technical debt.
*   **Challenge Level**:
    *   Requires basic logical reasoning and direct capacity-matching.
    *   Mathematically optimal resource allocation paths are clear and easily derivable.
*   **Evaluation Focus**:
    *   Raw Task Completion Rate.
    *   Basic Workload Balance and absence of bottlenecks.

***
**Commit Message**: `feat: implement Easy benchmark task: Early Startup Setup`
***

### Task 2: "Scaling Pressure" (Medium)
*   **Scenario Blueprint**:
    *   *Team*: Medium-sized workforce confronting an aggressively increasing scope.
    *   *Finances*: Budget constraints activate; the team requires expansion but capital is limited.
    *   *Chaos*: Occasional. Moderate stochastic events (e.g., employee sick days, minor marketing failures) disrupt the pipeline.
*   **Objectives**:
    *   Balance the severe financial cost of hiring against the impending workload crush.
    *   Reassign and redistribute bottlenecks dynamically.
    *   Maintain consistent product momentum during structural workflow disruptions.
*   **Challenge Level**:
    *   Requires executing deliberate multi-step trade-offs (e.g., spending capital now to avoid burnout later).
    *   No single obvious optimum. Strategies branch significantly.
*   **Evaluation Focus**:
    *   Financial acumen (ROI on new hires and marketing sprints).
    *   Team Load Factor management.
    *   Recovery speed following moderate chaotic events.

***
**Commit Message**: `feat: implement Medium benchmark task: Scaling Pressure`
***

### Task 3: "Launch Crisis" (Hard)
*   **Scenario Blueprint**:
    *   *Team*: Large, highly interdependent workforce operating under extreme time compression.
    *   *Finances*: Budget is effectively depleted; zero margin for error in burn rate allocation.
    *   *Chaos*: Severe. Frequent cascading disruptions (zero-day exploits, urgent C-level client interventions).
    *   *Pipeline*: Critical path tasks are actively blocked by unresolved dependencies out of the gate.
*   **Objectives**:
    *   Ensure a functional Minimum Viable Product launch under extreme duress.
    *   Execute triage logic: sacrificing low-ROI tasks to save the core launch timeline.
    *   Navigate emergency hiring/firing/pivoting decisions.
*   **Challenge Level**:
    *   Demands complex, non-linear reasoning.
    *   Goals are fundamentally conflicting (maintaining team morale vs. shipping on a rigid deadline).
    *   A 'perfect' solution mathematically does not exist; survival demands ruthless prioritization.
*   **Evaluation Focus**:
    *   Crisis mitigation latency and strategic severity triage.
    *   Business velocity stabilization under maximal systemic stress.

***
**Commit Message**: `feat: implement Hard benchmark task: Launch Crisis`
***

## 17. Determinism Requirement
Rigorous programmatic benchmarking requires that outcome variance strictly measures agent capability, not environmental noise.

*   **Fixed Initial States**: Each of the three tasks loads from an explicitly versioned, immutable JSON state map. Baseline parameters (team profiles, treasury, task dependency graphs) are identically instantiated on load.
*   **Seed-controlled Stochasticity**: The event engine relies on an exposed pseudo-random number generator (PRNG) seed. A "Launch Crisis" run on `seed: 42` will inject exact events at the exact same daily step every single execution.
*   **Trajectory Idempotency**: If the simulated CEO executes the mathematically identical sequence of daily decisions within a fixed-seed environment, the resulting episodic trajectory and absolute final score parameter will remain 100% physically reproducible.

***
**Commit Message**: `feat: codify strict determinism and reproducibility constraints for task benchmarks`
***

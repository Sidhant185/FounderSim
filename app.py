import streamlit as st
import time
import copy
from foundersim.env import FounderSimEnv
from foundersim.action import ActionType, Action
from foundersim.grader import evaluate_episode
from foundersim.explainer import explain_episode

st.set_page_config(page_title="FounderSim Dashboard", layout="wide", initial_sidebar_state="expanded")

# Initialize Session State
if "env" not in st.session_state:
    st.session_state.env = FounderSimEnv()
    st.session_state.obs = None
    st.session_state.history = []
    st.session_state.log_feed = []

def log_event(msg: str):
    st.session_state.log_feed.insert(0, msg)

def ui_action_handler():
    env = st.session_state.env
    
    # Check if simulation is already over
    if st.session_state.obs and st.session_state.obs.get("status") in ["unicorn", "bankrupt", "completed", "timeout"]:
        st.warning("Simulation is complete. Reset to start a new episode.")
        return

    # Extract action
    act_val = st.session_state.selected_action
    param_val = st.session_state.action_param
    target_val = st.session_state.action_target
    sec_val = st.session_state.action_secondary
    
    act_type = ActionType(act_val)
    params = {}
    if param_val:
        params["amount"] = param_val
        params["cost"] = param_val
    
    a = Action(action_type=act_type, target_id=target_val if target_val != "None" else None, 
               secondary_id=sec_val if sec_val != "None" else None, parameters=params)
    
    # Step
    old_obs = copy.deepcopy(st.session_state.obs) if st.session_state.obs else None
    st.session_state.obs, r, d, info = env.step(a)
    
    # Add logs
    event_str = f" [Event: {info['event']}]" if info.get("event") else ""
    log_event(f"Day {info['current_day']}: Executed {act_type.value}{event_str}. Reward: {r:.2f}")

def reset_env():
    scenario = st.session_state.scenario_select
    seed = st.session_state.seed_input
    mode = "dynamic" if st.session_state.mode_select == "Dynamic (Hard Only)" else "fixed"
    st.session_state.obs = st.session_state.env.reset(scenario, seed=seed, mode=mode)
    st.session_state.log_feed = [f"Simulation initialized. Scenario: {scenario}, Seed: {seed}"]

# --- Sidebar ---
with st.sidebar:
    st.title("🎯 FounderSim Controls")
    st.selectbox("Scenario", ["easy", "medium", "hard"], key="scenario_select")
    st.selectbox("Mode", ["Fixed (Steps)", "Dynamic (Hard Only)"], key="mode_select")
    st.number_input("Random Seed", value=42, key="seed_input")
    
    if st.button("Initialize / Reset Simulation", type="primary", use_container_width=True):
        reset_env()
        
    st.divider()
    
    if st.session_state.obs:
        st.subheader("Manual Action")
        actions = [e.value for e in ActionType]
        st.selectbox("Action", actions, key="selected_action")
        st.text_input("Target ID (Optional)", "None", key="action_target")
        st.text_input("Secondary ID (Optional)", "None", key="action_secondary")
        st.number_input("Parameter (Cost/Amount)", value=0, key="action_param")
        
        st.button("Execute Step", on_click=ui_action_handler, use_container_width=True)

# --- Main Dashboard ---
st.title("🚀 FounderSim Dashboard")

if not st.session_state.obs:
    st.info("👈 Initialize the simulation from the sidebar to begin.")
    st.stop()

obs = st.session_state.obs
env = st.session_state.env

# Terminal Modifiers
status = obs.get("status", "running")
if status in ["unicorn", "bankrupt", "completed", "timeout"]:
    st.success("🎉 UNICORN ACHIEVED!") if status == "unicorn" else st.error(f"☠️ SIMULATION ENDED: {status.upper()}")
    
    # Explainer & Grader
    res = evaluate_episode(env._state, env.metrics)
    exp = explain_episode(env._state, env.metrics)
    
    st.header(f"Final Score: {res['final_score']} ({res['outcome']})")
    
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Scores")
        st.json(res["breakdown"])
        st.write(f"**Play Style:** {res['play_style']}")
    with c2:
        st.subheader("Executive Summary")
        st.write(exp["summary"])
        st.write("**Causal Chains:**")
        for c in exp["causal_chains"]:
            st.write(f"- {c}")
    st.stop()

# --- Live Simulation Metrics ---
metrics = info["metrics"] if "info" in locals() and "metrics" in info else env.metrics

# Top row metrics
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Current Day", f"{obs['day']} / {obs['days_remaining']}")
col2.metric("Valuation", f"${int(obs['valuation']):,}")
col3.metric("Budget", f"${int(obs['budget']):,}", f"-${int(obs['burn_rate'])}/day")
col4.metric("Users", f"{obs['users']:,}", f"+{obs['growth_rate']:.1%}")
col5.metric("Phase", obs['phase'].upper())

st.divider()

# Left Column (Team & Memory) & Right Column (Tasks & Metrics)
left, right = st.columns([1, 1])

with left:
    st.subheader("🧠 Cognitive Memory & Analysis")
    
    m_col1, m_col2 = st.columns(2)
    m_col1.metric("Decision Quality", f"{metrics.decision_quality:.2f}", 
                  help="0.0-1.0 score based on efficiency, timing, risk, and action diversity.")
    m_col2.metric("Play Style", metrics.play_style.title())
    
    if obs["memory"]["pattern_warnings"]:
        for w in obs["memory"]["pattern_warnings"]:
            st.error(w)
            
    if obs["memory"]["insights"]:
        st.write("**Insights:**")
        for ins in obs["memory"]["insights"]:
            st.info(ins)
            
    # Milestones
    ms = env._state.memory.long_term.milestones()
    if ms:
        st.write("**Milestones Achieved:**")
        for m in ms:
            st.write(f"🏆 Day {m.day}: {m.description}")

    st.subheader("👥 Team Status")
    for eid, emp in obs["team"].items():
        color = "🟢" if emp["availability"] == "available" else "🔴"
        st.text(f"{color} {emp['name']} ({emp['role']}) | ID: {eid}")
        st.progress(emp["health"], text=f"Health: {emp['health']:.1f}")
        st.progress(emp["mental_state"], text=f"Mental: {emp['mental_state']:.1f}")
        st.write(f"Load: {emp['current_load']} / {emp['capacity']}")

with right:
    st.subheader("📋 Active Tasks")
    pend = sum(1 for t in obs["tasks"].values() if t["status"] == "pending")
    prog = sum(1 for t in obs["tasks"].values() if t["status"] == "in_progress")
    comp = sum(1 for t in obs["tasks"].values() if t["status"] == "completed")
    
    st.write(f"Pending: {pend} | In Progress: {prog} | Completed: {comp}")
    
    for tid, task in obs["tasks"].items():
        if task["status"] != "completed":
            st.markdown(f"**{task['name']}** [{task['priority']}] `ID: {tid}`")
            st.write(f"Status: {task['status']} | Assigned: {task['assigned_to']}")
            pct = min(1.0, task["progress"] / max(1, task["effort"]))
            st.progress(pct, text=f"Progress: {task['progress']:.1f} / {task['effort']}")
            
    st.subheader("📜 Event Log")
    log_container = st.container(height=300)
    for msg in st.session_state.log_feed[:20]:
        log_container.text(msg)

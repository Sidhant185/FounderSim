import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI
from foundersim.env import FounderSimEnv
from foundersim.grader import evaluate_episode
from baseline_agent import get_action_from_model

# Establish core secrets loading exactly matching baseline constraints
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

st.set_page_config(page_title="FounderSim Dashboard", layout="wide")

# a) Core Dashboard Title Application
st.title("FounderSim – AI Startup Simulation Dashboard")

# Initialize and Cache Session State for Interactive Looping
if "env" not in st.session_state:
    st.session_state.env = FounderSimEnv()
if "obs" not in st.session_state:
    st.session_state.obs = None
if "done" not in st.session_state:
    st.session_state.done = False
if "final_eval" not in st.session_state:
    st.session_state.final_eval = None
if "last_action" not in st.session_state:
    st.session_state.last_action = None

# b) Sidebar Interaction Map
st.sidebar.header("Controls")
selected_task = st.sidebar.selectbox("Select Task Difficulty", ["easy", "medium", "hard"])
seed_val = st.sidebar.number_input("Input Matrix Seed", value=42, step=1)

def start_simulation():
    # Hard wipe the engine back to deterministic 0-states
    st.session_state.obs = st.session_state.env.reset(task_name=selected_task, seed=seed_val)
    st.session_state.done = False
    st.session_state.final_eval = None
    st.session_state.last_action = None

def next_step():
    # Progress block
    if st.session_state.done or st.session_state.obs is None:
        return
        
    client = OpenAI(api_key=api_key)
    action = get_action_from_model(client, st.session_state.obs)
    st.session_state.last_action = action
    
    # Process physiological state shifts internally
    obs, reward, done, info = st.session_state.env.step(action)
    st.session_state.obs = obs
    st.session_state.done = done
    
    if done:
        st.session_state.final_eval = evaluate_episode(st.session_state.env.state())

# Bind Execution Flow
st.sidebar.button("Start Simulation", on_click=start_simulation)
st.sidebar.button("Next Step", on_click=next_step, disabled=st.session_state.done or st.session_state.obs is None)
st.sidebar.button("Reset Matrix", on_click=start_simulation)

st.divider()

# Abstract base environment structure
state = st.session_state.env.state()

if state is None:
    st.info("Awaiting execution parameters. Click 'Start Simulation' to load the physics engine.")
else:
    # g) Step Progress Tracker
    st.subheader(f"Timeline Tracking: Day {state.current_day} / {state.max_days}")
    if st.session_state.done:
        st.error("Terminal Status Reached. Scenario Concluded.")
        
    # c) Visual Payload Grid (State Display)
    col1, col2, col3, col4, col5 = st.columns(5)
    cs = state.company_state
    
    col1.metric("Budget Remaining", f"${cs.budget:,.2f}")
    col2.metric("Total Revenue", f"${cs.revenue:,.2f}")
    col3.metric("Product Completion", f"{cs.product_progress:.1f}%")
    col4.metric("Customer Satisfaction", f"{cs.customer_satisfaction:.2f}")
    col5.metric("Team Morale Index", f"{cs.team_morale:.2f}")
    
    if st.session_state.last_action:
        st.info(f"AI Agent Executed Directive: {st.session_state.last_action.action_type.value.upper()}")
        
    st.divider()
    
    # Structural Row for Team and Task Overviews
    left_col, right_col = st.columns(2)
    
    # d) Team Section Display 
    with left_col:
        st.subheader("Team Pipeline Status")
        if not state.team_members:
            st.write("No active employees registered.")
        for emp_id, emp in state.team_members.items():
            st.markdown(f"**{emp.name}** [{emp.role.upper()}]")
            st.write(f"- Workload Strain: {emp.current_workload:.1f} | Active Status: {emp.availability}")
            st.caption("---")
            
    # e) Task Section Display
    with right_col:
        st.subheader("Active Objectives")
        if not state.tasks:
            st.write("No tasks pending.")
        for t_id, task in state.tasks.items():
            st.markdown(f"**{task.name}** [Priority: {task.priority.value.upper()}]")
            st.write(f"- Objective Status: {task.status.value.upper()} | Deadline Frame: Day {task.deadline if task.deadline else 'None'}")
            st.caption("---")
            
    st.divider()
    
    # f) Continuous Chaos Event Feed
    st.subheader("Latest System Events")
    if state.events:
        # Isolate chronological tail payload 
        latest_evt = list(state.events.values())[-1]
        st.warning(f"[{latest_evt.type.upper()}] {latest_evt.description}")
    else:
        st.write("System nominal. No disruptive events injected.")
        
    # h) Target Endgame Completion Block
    if st.session_state.final_eval:
        st.divider()
        st.header("Simulation Evaluation Complete")
        st.subheader(f"Total AI Assessment Benchmark: {st.session_state.final_eval['final_score']}")
        st.markdown("### Breakdown Mapping")
        
        bd = st.session_state.final_eval['breakdown']
        st.write(f"- **Business Strategy Endpoint:** {bd['business']}")
        st.write(f"- **Financial Preservation Endpoint:** {bd['finance']}")
        st.write(f"- **Team Physiology Endpoint:** {bd['team']}")
        st.write(f"- **Task Execution Endpoint:** {bd['execution']}")

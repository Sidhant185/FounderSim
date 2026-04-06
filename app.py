import streamlit as st
import os
import time
from dotenv import load_dotenv
from openai import OpenAI
from foundersim.env import FounderSimEnv
from foundersim.state import TaskStatus
from foundersim.grader import evaluate_episode
from baseline_agent import get_action_from_model

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

st.set_page_config(page_title="FounderSim Dashboard", layout="wide")

# ── Session State Initialization ──
defaults = {
    "env": FounderSimEnv(),
    "obs": None,
    "done": False,
    "final_eval": None,
    "last_action": None,
    "last_info": None,
    "logs": [],
    "auto_running": False,
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ── Helper: Narrative Generator ──
def get_narrative(cs):
    """Produces a contextual one-liner based on company vitals."""
    if cs.budget <= 0:
        return "💀 The startup has gone bankrupt. Game over."
    if cs.team_morale < 0.3:
        return "🔥 The team is on the verge of mass resignation. Morale is critically low."
    if cs.budget < 5000:
        return "🚨 Runway is nearly exhausted. Every dollar counts now."
    if cs.customer_satisfaction < 0.4:
        return "😡 Customers are furious. The product reputation is tanking."
    if cs.product_progress >= 80:
        return "🚀 The product is nearing launch readiness. Keep pushing!"
    if cs.product_progress >= 50:
        return "📈 Solid progress. The startup is growing steadily."
    if cs.team_morale < 0.6:
        return "⚠️ Team is under pressure. Watch for burnout signs."
    if cs.budget < 15000:
        return "💸 Financial risk is increasing. Tighten the belt."
    return "🏢 Operations are stable. A good day to make bold moves."


# ── Helper: Startup Health Score ──
def compute_health(cs):
    budget_norm = min(1.0, max(0.0, cs.budget / 50000.0))
    morale_norm = min(1.0, max(0.0, cs.team_morale))
    progress_norm = min(1.0, max(0.0, cs.product_progress / 100.0))
    return round((budget_norm * 0.4 + morale_norm * 0.3 + progress_norm * 0.3), 2)


# ── Helper: Final Narrative ──
def get_final_narrative(score):
    if score >= 0.75:
        return "🚀 Startup successfully scaled! Outstanding leadership."
    if score >= 0.50:
        return "⚠️ Startup struggled but survived. Room for improvement."
    if score >= 0.25:
        return "💥 Startup barely held together. Critical failures detected."
    return "☠️ Startup collapsed under poor execution. Total failure."


# ── Core Actions ──
def start_simulation():
    st.session_state.obs = st.session_state.env.reset(
        task_name=selected_task, seed=seed_val
    )
    st.session_state.done = False
    st.session_state.final_eval = None
    st.session_state.last_action = None
    st.session_state.last_info = None
    st.session_state.logs = ["▶ Simulation initialized."]
    st.session_state.auto_running = False


def execute_step():
    if st.session_state.done or st.session_state.obs is None:
        return

    env = st.session_state.env
    state = env.state()
    day = state.current_day

    client = OpenAI(api_key=api_key)
    action = get_action_from_model(client, st.session_state.obs)
    st.session_state.last_action = action

    # Log the AI decision
    action_label = action.action_type.value.replace("_", " ").title()
    log_line = f"Day {day}: AI → {action_label}"
    if action.target_id:
        log_line += f" (target: {action.target_id})"
    st.session_state.logs.append(log_line)

    obs, reward, done, info = env.step(action)
    st.session_state.obs = obs
    st.session_state.done = done
    st.session_state.last_info = info

    # Log event if one fired
    if info.get("event"):
        st.session_state.logs.append(f"Day {day}: ⚡ Event → {info['event'].replace('_', ' ').title()}")

    # Log terminal status
    if info.get("status") == "bankrupt":
        st.session_state.logs.append(f"Day {day}: 💀 BANKRUPTCY triggered.")
    elif info.get("status") == "completed":
        st.session_state.logs.append(f"Day {day}: ✅ Simulation completed.")

    if done:
        st.session_state.final_eval = evaluate_episode(env.state())
        st.session_state.auto_running = False


# ── Sidebar ──
st.sidebar.header("⚙️ Controls")
selected_task = st.sidebar.selectbox("Scenario", ["easy", "medium", "hard"])
seed_val = st.sidebar.number_input("Seed", value=42, step=1)
st.sidebar.button("▶ Start Simulation", on_click=start_simulation, use_container_width=True)
st.sidebar.button(
    "⏭ Next Step",
    on_click=execute_step,
    disabled=st.session_state.done or st.session_state.obs is None,
    use_container_width=True,
)

# Auto-run toggle
if st.session_state.obs is not None and not st.session_state.done:
    if st.sidebar.button("⏩ Auto-Run All Steps", use_container_width=True):
        st.session_state.auto_running = True

st.sidebar.button("🔄 Reset", on_click=start_simulation, use_container_width=True)


# ══════════════════════════════════════
# MAIN CONTENT
# ══════════════════════════════════════

state = st.session_state.env.state()

if state is None:
    st.markdown("## FounderSim – AI Startup Simulation Dashboard")
    st.info("Select a scenario and click **▶ Start Simulation** to begin.")
    st.stop()

cs = state.company_state


# ── TOP ROW: Title + Day + Health ──
top_left, top_right = st.columns([3, 1])
with top_left:
    st.markdown(f"## 📅 Day {state.current_day} / {state.max_days}")
    narrative = get_narrative(cs)
    st.markdown(f"*{narrative}*")
with top_right:
    health = compute_health(cs)
    st.metric("Startup Health", f"{int(health * 100)}%")
    st.progress(health)


# ── ALERTS ──
alerts = []
if cs.budget < 5000:
    alerts.append("⚠️ **Low Funds** – Runway is critically short.")
if cs.team_morale < 0.4:
    alerts.append("⚠️ **Burnout Risk** – Team morale is dangerously low.")
if cs.product_progress < 10 and state.current_day > 5:
    alerts.append("⚠️ **Execution Stalled** – Almost no product progress.")
if cs.customer_satisfaction < 0.4:
    alerts.append("⚠️ **Reputation Damage** – Customer satisfaction is tanking.")

if alerts:
    for alert in alerts:
        st.warning(alert)

st.divider()


# ── MIDDLE ROW: Metrics ──
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("💰 Budget", f"${cs.budget:,.0f}")
m2.metric("📊 Revenue", f"${cs.revenue:,.0f}")
m3.metric("🛠 Progress", f"{cs.product_progress:.1f}%")
m4.metric("😊 Satisfaction", f"{cs.customer_satisfaction:.0%}")
m5.metric("💪 Morale", f"{cs.team_morale:.0%}")


# ── Action Feed ──
if st.session_state.last_action:
    act = st.session_state.last_action
    feed_text = f"🤖 **AI Decision:** {act.action_type.value.replace('_', ' ').title()}"
    if act.target_id:
        feed_text += f"  ·  Target: `{act.target_id}`"
    info = st.session_state.last_info
    if info and info.get("event"):
        feed_text += f"  ·  ⚡ Event: `{info['event']}`"
    st.info(feed_text)

st.divider()


# ── MIDDLE ROW: Team + Tasks ──
team_col, task_col = st.columns(2)

with team_col:
    st.subheader("👥 Team")
    if not state.team_members:
        st.caption("No employees on roster.")
    for eid, emp in state.team_members.items():
        availability_icon = "🟢" if emp.availability == "available" else "🔴"
        st.markdown(f"{availability_icon} **{emp.name}** · {emp.role.upper()}")
        workload_pct = min(1.0, max(0.0, emp.current_workload))
        st.progress(workload_pct, text=f"Workload: {emp.current_workload:.0%}")

with task_col:
    st.subheader("📋 Tasks")
    if not state.tasks:
        st.caption("No active objectives.")
    for tid, task in state.tasks.items():
        priority_badges = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢",
        }
        badge = priority_badges.get(task.priority.value, "⚪")
        status_icon = {
            "completed": "✅",
            "in_progress": "🔄",
            "blocked": "🚫",
            "pending": "⏳",
        }.get(task.status.value, "❓")

        dl_text = f"Day {task.deadline}" if task.deadline else "None"
        overdue = ""
        if task.deadline and state.current_day > task.deadline and task.status != TaskStatus.COMPLETED:
            overdue = " · **OVERDUE**"

        st.markdown(
            f"{status_icon} **{task.name}** {badge} Priority: {task.priority.value.upper()}{overdue}"
        )
        st.caption(f"Deadline: {dl_text} · Assigned: {task.assigned_to or 'Unassigned'}")

st.divider()


# ── BOTTOM ROW: Events + Logs + Narrative ──
evt_col, log_col = st.columns([1, 2])

with evt_col:
    st.subheader("⚡ Event Feed")
    if state.events:
        for evt in list(state.events.values())[-3:]:
            severity_color = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢",
            }.get(evt.severity.value, "⚪")
            st.markdown(f"{severity_color} **[{evt.type.upper()}]** {evt.description}")
    else:
        st.caption("No events. Systems nominal.")

with log_col:
    st.subheader("📜 Simulation Log")
    log_container = st.container(height=250)
    with log_container:
        for entry in st.session_state.logs:
            st.text(entry)


# ── FINAL SCORE SCREEN ──
if st.session_state.final_eval:
    st.divider()
    ev = st.session_state.final_eval
    score = ev["final_score"]
    bd = ev["breakdown"]

    st.markdown("---")
    st.header("🏁 Simulation Complete")
    st.markdown(f"### {get_final_narrative(score)}")

    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    sc1.metric("🎯 Final Score", f"{score:.2f}")
    sc2.metric("📈 Business", f"{bd['business']:.2f}")
    sc3.metric("💰 Finance", f"{bd['finance']:.2f}")
    sc4.metric("👥 Team", f"{bd['team']:.2f}")
    sc5.metric("⚙️ Execution", f"{bd['execution']:.2f}")

    st.progress(min(1.0, max(0.0, score)))


# ── AUTO-RUN LOOP ──
if st.session_state.auto_running and not st.session_state.done:
    time.sleep(0.8)
    execute_step()
    st.rerun()

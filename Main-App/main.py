import streamlit as st
import os
import time
import html as _html
import pandas as pd
from services.auth.login_wall import render_login_wall
from services.state.session_defaults import initial_session_defaults
from services.config.workout_config import EXERCISE_OPTIONS
from services.ui.style_loader import load_css, inject_local_font, inject_webrtc_styles
from services.persistence.exercise_repository import init_db
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from services.vision.exercise_video_processor import VideoProcessorClass
from services.tracking.metrics import sync_metrics_update
from services.persistence.exercise_repository import get_users_exercises
from groq import Groq
from services.coaching.llm import LLMCoach
from services.coaching.tts import TextToSpeech
from services.coaching.voice_pipeline import VoicePipeline, autoplay_audio


# ---------------------------------------------------------------------------
# UI LAYER (styling only - no app logic lives here)
# ---------------------------------------------------------------------------

EXTRA_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=DM+Sans:wght@400;500;600&display=swap');

:root {
    --iron: #0F1220;
    --plate: #181C30;
    --plate-2: #20253D;
    --line: #2C3250;
    --chalk: #EEF0F7;
    --muted: #8F96B5;
    --hot: #FF4D6D;
    --gold: #FFB703;
    --ok: #3DDC97;
}

.stApp {
    background:
        radial-gradient(900px 500px at 85% -10%, rgba(255, 77, 109, 0.14), transparent 60%),
        radial-gradient(800px 500px at -10% 10%, rgba(255, 183, 3, 0.08), transparent 55%),
        var(--iron) !important;
    color: var(--chalk);
    font-family: 'DM Sans', 'AdobeClean', system-ui, sans-serif;
}

h1, h2, h3, h4 {
    font-family: 'Barlow Condensed', 'AdobeClean', system-ui, sans-serif !important;
    letter-spacing: 0.01em;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--plate) 0%, #12152A 100%) !important;
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] h1 {
    font-weight: 800;
    font-size: 2.1rem;
}
[data-testid="stSidebar"] h3 {
    font-weight: 700;
    font-size: 1.35rem;
    color: var(--gold);
}

/* ---------- Buttons ---------- */
.stButton > button {
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 700;
    font-size: 1.15rem;
    letter-spacing: 0.04em;
    border-radius: 10px;
    border: 0;
    padding: 0.65rem 1rem;
    color: #fff;
    background: linear-gradient(135deg, var(--hot), #FF7A59);
    box-shadow: 0 6px 18px rgba(255, 77, 109, 0.35);
    transition: transform .12s ease, box-shadow .12s ease;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 10px 24px rgba(255, 77, 109, 0.45);
    color: #fff;
}
.stButton > button:focus-visible {
    outline: 3px solid var(--gold);
    outline-offset: 2px;
}
.stButton > button:active { transform: translateY(0); }

/* ---------- Inputs ---------- */
[data-baseweb="select"] > div,
[data-testid="stNumberInput"] input {
    background: var(--plate-2) !important;
    border-radius: 10px !important;
    border-color: var(--line) !important;
    color: var(--chalk) !important;
}

/* ---------- Metrics (sidebar) ---------- */
[data-testid="stMetric"] {
    background: var(--plate-2);
    border: 1px solid var(--line);
    border-left: 4px solid var(--gold);
    border-radius: 10px;
    padding: 10px 14px;
}
[data-testid="stMetricLabel"] { color: var(--muted); }
[data-testid="stMetricValue"] {
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 700;
    font-size: 1.9rem;
}

/* ---------- Info box in sidebar ---------- */
[data-testid="stSidebar"] [data-testid="stAlert"] {
    background: var(--plate-2);
    border: 1px solid var(--line);
    border-radius: 10px;
    color: var(--chalk);
}

/* ---------- Hero ---------- */
.gc-hero {
    position: relative;
    overflow: hidden;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 34px 32px 30px;
    margin-bottom: 18px;
    background:
        repeating-linear-gradient(135deg, rgba(255,255,255,0.025) 0 14px, transparent 14px 28px),
        linear-gradient(120deg, var(--plate) 0%, #241B3A 100%);
}
.gc-hero::after {
    content: "";
    position: absolute;
    right: -60px; top: -60px;
    width: 220px; height: 220px;
    border-radius: 50%;
    border: 28px solid rgba(255, 77, 109, 0.18);
}
.gc-hero h1 {
    margin: 0;
    font-size: clamp(2.4rem, 7vw, 4rem);
    line-height: 0.95;
    font-weight: 800;
    color: var(--chalk);
    padding: 0;
}
.gc-hero p {
    margin: 12px 0 0;
    max-width: 46ch;
    color: var(--muted);
    font-size: 1.02rem;
    line-height: 1.5;
}
.gc-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 14px;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 600;
    border: 1px solid var(--line);
    background: rgba(255,255,255,0.04);
    color: var(--muted);
}
.gc-pill .dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: var(--muted);
}
.gc-pill.live { color: var(--ok); border-color: rgba(61,220,151,.4); }
.gc-pill.live .dot {
    background: var(--ok);
    animation: gc-pulse 1.4s ease-out infinite;
}
@keyframes gc-pulse {
    0%   { box-shadow: 0 0 0 0 rgba(61,220,151,.6); }
    100% { box-shadow: 0 0 0 10px rgba(61,220,151,0); }
}

/* ---------- Scoreboard (live workout) ---------- */
.gc-board {
    display: grid;
    grid-template-columns: 1.6fr 1fr 1fr;
    gap: 12px;
    margin: 6px 0 14px;
}
.gc-tile {
    background: var(--plate);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 14px 18px;
}
.gc-tile .lbl { color: var(--muted); font-size: 0.85rem; }
.gc-tile .val {
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 800;
    font-size: 2.6rem;
    line-height: 1.05;
    color: var(--chalk);
}
.gc-tile .val small { font-size: 1.2rem; color: var(--muted); font-weight: 600; }
.gc-tile.main { border-color: rgba(255,77,109,.5); background: linear-gradient(135deg, #2A1B33, var(--plate)); }
.gc-tile.main .val { font-size: 4.4rem; color: var(--hot); }
.gc-bar {
    height: 10px;
    border-radius: 999px;
    background: var(--plate-2);
    overflow: hidden;
    margin: 0 0 10px;
}
.gc-bar > span {
    display: block;
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--gold), var(--hot));
    transition: width .3s ease;
}
.gc-bar-cap { color: var(--muted); font-size: 0.85rem; margin-bottom: 8px; }

/* ---------- Coach bubble ---------- */
.gc-coach {
    display: flex;
    gap: 14px;
    align-items: flex-start;
    background: var(--plate);
    border: 1px solid var(--line);
    border-left: 5px solid var(--ok);
    border-radius: 14px;
    padding: 14px 18px;
    margin: 10px 0 16px;
}
.gc-coach .avatar {
    flex: 0 0 auto;
    width: 42px; height: 42px;
    display: grid; place-items: center;
    font-size: 1.4rem;
    border-radius: 50%;
    background: var(--plate-2);
}
.gc-coach .name { font-weight: 700; color: var(--ok); font-size: 0.9rem; }
.gc-coach .msg { color: var(--chalk); line-height: 1.5; }

/* ---------- Empty state ---------- */
.gc-empty {
    border: 2px dashed var(--line);
    border-radius: 18px;
    padding: 46px 28px;
    text-align: center;
    margin: 24px 0;
    background: rgba(255,255,255,0.015);
}
.gc-empty h2 { margin: 0 0 8px; font-size: 2rem; color: var(--chalk); }
.gc-empty p { margin: 0; color: var(--muted); font-size: 1.02rem; line-height: 1.6; }
.gc-steps {
    display: flex; gap: 10px; justify-content: center; flex-wrap: wrap;
    margin-top: 20px;
}
.gc-steps span {
    padding: 6px 14px; border-radius: 999px;
    background: var(--plate-2); border: 1px solid var(--line);
    font-size: 0.9rem; color: var(--chalk);
}

/* ---------- Video ---------- */
video {
    border-radius: 16px !important;
    border: 1px solid var(--line);
}

/* ---------- History ---------- */
.gc-section {
    font-family: 'Barlow Condensed', sans-serif;
    font-weight: 800;
    font-size: 2rem;
    margin: 6px 0 12px;
}
.gc-summary {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-bottom: 14px;
}
.gc-summary .gc-tile .val { font-size: 2.2rem; }
[data-testid="stTable"] table {
    border-radius: 12px;
    overflow: hidden;
}
[data-testid="stTable"] th {
    background: var(--plate-2) !important;
    color: var(--gold) !important;
    font-family: 'Barlow Condensed', sans-serif;
    font-size: 1.05rem;
}
[data-testid="stTable"] td { color: var(--chalk); }

hr { border-color: var(--line) !important; }

@media (max-width: 640px) {
    .gc-board, .gc-summary { grid-template-columns: 1fr; }
    .gc-tile.main .val { font-size: 3.4rem; }
    .gc-hero { padding: 26px 20px; }
}
@media (prefers-reduced-motion: reduce) {
    .gc-pill.live .dot { animation: none; }
    .stButton > button, .gc-bar > span { transition: none; }
}
</style>
"""


def render_html(markup: str):
    """Render HTML safely inside Streamlit (strips indentation so markdown
    doesn't treat it as a code block)."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def render_hero(workout_started: bool):
    if workout_started:
        pill = '<div class="gc-pill live"><span class="dot"></span>Camera and coach are live</div>'
        sub = "Keep your form tight. Your coach is watching every rep and will talk you through it."
    else:
        pill = '<div class="gc-pill"><span class="dot"></span>Ready when you are</div>'
        sub = "Pick an exercise, set your sets and reps, and get real-time form feedback by voice."

    render_html(
        f"""
        <div class="gc-hero">
            {pill}
            <h1>AI Real-time<br>GYM Coach</h1>
            <p>{sub}</p>
        </div>
        """
    )


def render_scoreboard(placeholder):
    """Big live counter. Reads session state only - never writes to it."""
    total_reps = st.session_state.get("reps") or 0
    current = st.session_state.get("current_set_reps") or 0
    per_set = st.session_state.get("reps_per_set") or 0
    done = st.session_state.get("sets_completed") or 0
    target = st.session_state.get("target_sets") or 0

    total_goal = target * per_set
    pct = 0
    if total_goal > 0:
        pct = max(0, min(100, int((total_reps / total_goal) * 100)))

    with placeholder.container():
        render_html(
            f"""
            <div class="gc-board">
                <div class="gc-tile main">
                    <div class="lbl">Reps this set</div>
                    <div class="val">{current} <small>/ {per_set}</small></div>
                </div>
                <div class="gc-tile">
                    <div class="lbl">Sets done</div>
                    <div class="val">{done} <small>/ {target}</small></div>
                </div>
                <div class="gc-tile">
                    <div class="lbl">Total reps</div>
                    <div class="val">{total_reps}</div>
                </div>
            </div>
            <div class="gc-bar-cap">Workout progress: {pct}%</div>
            <div class="gc-bar"><span style="width:{pct}%"></span></div>
            """
        )


def render_coach_message(text: str):
    safe = _html.escape(str(text))
    render_html(
        f"""
        <div class="gc-coach">
            <div class="avatar">🤖</div>
            <div>
                <div class="name">Coach</div>
                <div class="msg">{safe}</div>
            </div>
        </div>
        """
    )


def render_empty_state():
    render_html(
        """
        <div class="gc-empty">
            <h2>👈 Set your workout plan</h2>
            <p>Choose your exercise, sets and reps in the sidebar,<br>
            then press <strong>Start Workout</strong> to switch on the camera and your AI coach.</p>
            <div class="gc-steps">
                <span>Choose exercise</span>
                <span>Set sets and reps</span>
                <span>Start and train</span>
            </div>
        </div>
        """
    )


def render_history_summary(agg_df: pd.DataFrame):
    total_reps = int(pd.to_numeric(agg_df["Reps"], errors="coerce").fillna(0).sum())
    total_sets = int(pd.to_numeric(agg_df["Sets"], errors="coerce").fillna(0).sum())
    total_min = round(float(pd.to_numeric(agg_df["Time (sec)"], errors="coerce").fillna(0).sum()) / 60, 1)
    render_html(
        f"""
        <div class="gc-summary">
            <div class="gc-tile"><div class="lbl">Total reps</div><div class="val">{total_reps}</div></div>
            <div class="gc-tile"><div class="lbl">Total sets</div><div class="val">{total_sets}</div></div>
            <div class="gc-tile"><div class="lbl">Time trained</div><div class="val">{total_min} <small>min</small></div></div>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# APP
# ---------------------------------------------------------------------------

def render_history_section():
    """Workout history. Called before the live-camera rerun loop so it is
    visible (and refreshed) during and after a workout."""
    st.divider()

    render_html('<div class="gc-section">Workout History</div>')

    user_id = st.session_state.get("user_id", 0)

    if isinstance(user_id, int):
        history_rows = get_users_exercises(user_id)

        arr = [
            {
                "Exercise": row['exercise_name'],
                "Reps": row['reps'],
                "Sets": row['sets'],
                "Time (sec)": row['time'],
                "Date": row['created_at']
            }
            for row in history_rows
        ]

        df = pd.DataFrame(arr)

        if not df.empty:
            df["Date"] = pd.to_datetime(df["Date"]).dt.date
            agg_df = df.groupby(["Exercise", "Date"]).agg({
                "Reps": 'sum',
                "Sets": "sum",
                "Time (sec)": "sum"
            }).reset_index()
            try:
                render_history_summary(agg_df)
            except Exception:
                pass  # summary cards are optional; never block the table
            agg_df.index += 1
            st.table(agg_df, border="horizontal")
        else:
            st.info("No workout history found.")


def main():
    st.set_page_config(
        page_icon="🏋️‍♀️",
        page_title="AI Real-time GYM Coach",
        initial_sidebar_state="expanded",
        layout="centered"
    )

    load_css(os.path.join(os.getcwd(), "static", "style.css"))
    inject_local_font(os.path.join(os.getcwd(), "static", "AdobeClean.otf"), "AdobeClean")
    st.markdown(EXTRA_CSS, unsafe_allow_html=True)

    init_db()

    if not render_login_wall():
        return 

    initial_session_defaults()

    if "voice_pipeline" not in st.session_state:
        try:
            api_key = os.environ.get("GROQ_API_KEY", "")

            if not api_key and hasattr(st, "secrets") and "GROQ_API_KEY" in st.secrets:
                api_key = st.secrets["GROQ_API_KEY"]
            
            groq_client = Groq(api_key=api_key)
            llm_coach = LLMCoach(groq_client)
            tts = TextToSpeech()
            st.session_state.voice_pipeline = VoicePipeline(llm_coach, tts)
        except Exception as e:
            st.session_state.voice_pipeline = None

    workout_started = st.session_state.get("workout_started", False)
    
    with st.sidebar:
        st.title("🏋️‍♂️ My GYM Trainer")

        if st.session_state.username:
            st.caption(f"👤 Login as {st.session_state.username}")

        st.divider()

        st.subheader("Workout Plan")

        if not workout_started:
            plan_exercise = st.selectbox("Exercise", options=EXERCISE_OPTIONS, key="plan_exercise")

            plan_sets = st.number_input("Sets", min_value=0, max_value=50, key="plan_sets", step=1)

            plan_reps = st.number_input("Reps per Set", min_value=0, max_value=50, key="plan_reps", step=1)

            st.markdown("")

            start_session_button = st.button("Start Workout", width="stretch", key="start_session_button")

            if start_session_button:
                st.session_state.exercise_type = plan_exercise
                st.session_state.target_sets = int(plan_sets)
                st.session_state.reps_per_set = int(plan_reps)
                st.session_state.reps = 0
                st.session_state.workout_started = True
                st.session_state.set_cycle_started_at = time.time()
                st.session_state.last_saved_sets_completed = 0

                if st.session_state.voice_pipeline:
                    result = st.session_state.voice_pipeline.process_event(
                        event="workout_started",
                        exercise=plan_exercise,
                        metrics={}
                    )
                    
                    if result:
                        st.session_state.audio_to_play, st.session_state.coach_feedback = result

                st.session_state.last_notified_sets_completed = 0
                st.session_state.last_notified_workout_complete = False
                st.rerun()
        else:
            exercise = st.session_state.get("exercise_type")
            sets = st.session_state.get("target_sets")
            reps = st.session_state.get("reps_per_set")

            st.info(f"**{exercise}** -- {sets} Sets / {reps} Reps")

            end_session_button = st.button("End Workout", key="end_session_button", width="stretch")

            if end_session_button:
                st.session_state.workout_started = False
                
                if st.session_state.voice_pipeline:
                    result = st.session_state.voice_pipeline.process_event(
                        event="workout_completed",
                        exercise=exercise,
                        metrics={}
                    )
                    if result:
                        st.session_state.audio_to_play, st.session_state.coach_feedback = result

                st.rerun()

        if workout_started:
            st.divider()

            exercise = st.session_state.get("exercise_type")
            total_reps = st.session_state.get("reps")
            current_set_reps = st.session_state.get("current_set_reps")
            reps_per_set = st.session_state.get("reps_per_set")
            sets_completed = st.session_state.get("sets_completed")
            target_sets = st.session_state.get("target_sets")

            st.subheader("Progress")

            st.metric("Total Reps", f"{total_reps}")
            st.metric("Current Set Reps", f"{current_set_reps} / {reps_per_set}")
            st.metric("Sets Completed", f"{sets_completed} / {target_sets}")

            st.divider()

            if exercise == "Squats":
                st.subheader("Squat Metrics")
                st.metric("Knee Angle", f"{st.session_state.knee_angle}°")
                st.metric("Back Angle", f"{st.session_state.back_angle}°")
                st.metric("Depth Status", st.session_state.depth_status)

            elif exercise == "Push-ups":
                st.subheader("Push-up Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Body Alignment", st.session_state.body_alignment)
                st.metric("Hip Position", st.session_state.hip_status)

            elif exercise == "Biceps Curls (Dumbbell)":
                st.subheader("Curl Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Shoulder Stability", st.session_state.shoulder_status)
                st.metric("Swing Detection", st.session_state.swing_status)

            elif exercise == "Shoulder Press":
                st.subheader("Shoulder Press Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Arm Extension", st.session_state.extension_status)
                st.metric("Back Arch", st.session_state.back_arch_status)

            elif exercise == "Lunges":
                st.subheader("Lunge Metrics")
                st.metric("Front Knee Angle", f"{st.session_state.front_knee_angle}°")
                st.metric("Torso Angle", f"{st.session_state.torso_angle}°")
                st.metric("Balance Status", st.session_state.balance_status)

    render_hero(workout_started)
 
    if st.session_state.get("audio_to_play"):
        autoplay_audio(st.session_state.audio_to_play)

    if st.session_state.get("coach_feedback"):
        render_coach_message(st.session_state.coach_feedback)

    if not workout_started:
        render_empty_state()
        render_history_section()
    else:
        scoreboard_slot = st.empty()
        render_scoreboard(scoreboard_slot)

        context = webrtc_streamer(
            key="exercise-analysis",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessorClass,
            rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
            media_stream_constraints={
                "video": True,
                "audio": False
            },
            async_processing=True
        )

        sync_metrics_update(context)

        # refresh scoreboard with the freshly synced values
        render_scoreboard(scoreboard_slot)

        render_history_section()

        if context.state.playing:
            time.sleep(0.25)
            st.rerun()

        inject_webrtc_styles()


if __name__ == "__main__":
    main()

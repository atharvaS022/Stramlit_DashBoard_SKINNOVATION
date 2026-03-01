import streamlit as st
from flask import Flask, request
import threading
import time
from streamlit_autorefresh import st_autorefresh

# ---------- SHARED STATE ----------
if "state" not in st.session_state:
    st.session_state.state = {
        "command": "idle",   # idle / start
        "live": 0,
        "final": 0,
        "skin": "Waiting",
        "start_time": None
    }

state = st.session_state.state

# ---------- FLASK ----------
flask_app = Flask(__name__)

@flask_app.route("/control")
def control():
    cmd = request.args.get("cmd")
    if cmd in ["start", "idle"]:
        state["command"] = cmd
    return "OK"

@flask_app.route("/command")
def command():
    return state["command"]

@flask_app.route("/update")
def update():
    value = int(request.args.get("value"))
    mode = request.args.get("mode")

    if mode == "live":
        state["live"] = value
        if state["start_time"] is None:
            state["start_time"] = time.time()

    elif mode == "final":
        state["final"] = value
        state["skin"] = request.args.get("skin")
        state["start_time"] = None
        state["command"] = "idle"

    return "OK"

def run_flask():
    flask_app.run(host="0.0.0.0", port=5000)

threading.Thread(target=run_flask, daemon=True).start()

# ---------- AUTO REFRESH ----------
st_autorefresh(interval=500, key="refresh")

# ---------- UI ----------
st.set_page_config("Skin Moisture Dashboard", layout="centered")
st.title("💧 Skin Moisture Detection Dashboard")

col1, col2 = st.columns(2)

with col1:
    if st.button("▶️ Start Scan"):
        state["command"] = "start"

with col2:
    if st.button("🔁 Restart"):
        state["command"] = "start"
        state["live"] = 0
        state["final"] = 0
        state["skin"] = "Waiting"
        state["start_time"] = None

st.divider()

st.metric("Live Moisture Value", state["live"])

# Progress bar (15 sec)
if state["start_time"]:
    elapsed = time.time() - state["start_time"]
    st.progress(min(elapsed / 15, 1.0))
else:
    st.progress(0.0)

# Final Result
if state["skin"] == "Dry":
    st.error("🟤 Final Result: Dry Skin")
elif state["skin"] == "Normal":
    st.success("🟢 Final Result: Normal Skin")
elif state["skin"] == "Oily":
    st.warning("🟡 Final Result: Oily Skin")
else:
    st.info("Waiting for scan...")

st.metric("Final Average Value", state["final"])

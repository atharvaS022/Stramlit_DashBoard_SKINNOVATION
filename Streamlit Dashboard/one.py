import streamlit as st
from flask import Flask, request
import threading, time
from streamlit_autorefresh import st_autorefresh
import pandas as pd
import altair as alt

# ------------------ STATE ------------------
if "state" not in st.session_state:
    st.session_state.state = {
        "command": "idle",
        "live": 0,
        "final": 0,
        "skin": "Waiting",
        "dryness_pct": 0.0,
        "moisture_pct": 0.0,
        "level": "",
        "level_type": "",
        "start_time": None,
        "graph": []
    }
state = st.session_state.state


# ------------------ FLASK ------------------
flask_app = Flask(__name__)

@flask_app.route("/command")
def command():
    return state["command"]

@flask_app.route("/update")
def update():
    value = int(request.args.get("value"))
    mode = request.args.get("mode")

    if mode == "live":
        state["live"] = value
        state["graph"].append(value)
        state["graph"] = state["graph"][-60:]
        if state["start_time"] is None:
            state["start_time"] = time.time()

    elif mode == "final":
        avg = value
        dryness = (avg / 4095) * 100
        moisture = 100 - dryness

        # Skin type
        if avg < 1300:
            skin = "Oily"
        elif avg < 2600:
            skin = "Normal"
        else:
            skin = "Dry"

        # Level logic
        if skin == "Dry":
            level_type = "Dryness Level"
            if dryness <= 25:
                level = "Low dryness"
            elif dryness <= 50:
                level = "Mild dryness"
            elif dryness <= 75:
                level = "Moderate dryness"
            else:
                level = "Severe dryness"

        elif skin == "Oily":
            level_type = "Oiliness Level"
            if dryness <= 25:
                level = "Low oiliness"
            elif dryness <= 50:
                level = "Moderate oiliness"
            elif dryness <= 75:
                level = "High oiliness"
            else:
                level = "Excessive oiliness"

        else:  # Normal
            level_type = "Skin Balance Level"
            if dryness <= 25:
                level = "Slightly dry but normal"
            elif dryness <= 50:
                level = "Well balanced"
            elif dryness <= 75:
                level = "Slightly oily but normal"
            else:
                level = "Imbalanced (leans oily)"

        state.update({
            "final": avg,
            "skin": skin,
            "dryness_pct": round(dryness, 1),
            "moisture_pct": round(moisture, 1),
            "level": level,
            "level_type": level_type,
            "start_time": None,
            "command": "idle"
        })

    return "OK"

def run_flask():
    flask_app.run("0.0.0.0", 5000)

threading.Thread(target=run_flask, daemon=True).start()

# ------------------ REFRESH ------------------
st_autorefresh(interval=500, key="refresh")

# ------------------ UI ------------------
st.set_page_config("Skin Moisture Dashboard", layout="centered")
st.title("💧 Smart Skin Moisture Analysis")

# ------------------ CONTROLS ------------------
c1, c2 = st.columns(2)
with c1:
    if st.button("▶️ Start Scan"):
        state["command"] = "start"
        state["graph"] = []
        state["start_time"] = None
with c2:
    if st.button("🔁 Restart"):
        state["command"] = "start"
        state["graph"] = []
        state["start_time"] = None

st.divider()

# ------------------ LIVE ------------------
st.metric("Live Sensor Reading", state["live"])

# ------------------ TIMER ------------------
if state["start_time"]:
    elapsed = time.time() - state["start_time"]
    remaining = max(0, 15 - int(elapsed))
    st.subheader(f"⏱️ Time Remaining: {remaining}s")
    st.progress(elapsed / 15)
else:
    st.subheader("⏱️ Time Remaining: --")
    st.progress(0.0)

# ------------------ RESULT ------------------
st.subheader("🧪 Skin Analysis Result")

if state["skin"] != "Waiting":
    st.metric("Skin Type", state["skin"])

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Skin Moisture (%)", f"{state['moisture_pct']} %")
    with col2:
        st.metric("Dryness Intensity (%)", f"{state['dryness_pct']} %")

    st.metric(state["level_type"], state["level"])
else:
    st.info("Waiting for scan...")

# ------------------ GRAPH ------------------
st.subheader("📈 Live Moisture Graph")

if state["graph"]:
    df = pd.DataFrame({
        "Index": range(len(state["graph"])),
        "Value": state["graph"]
    })

    zones = pd.DataFrame({
        "ymin": [0, 1300, 2600],
        "ymax": [1300, 2600, 4095],
        "zone": ["Oily", "Normal", "Dry"]
    })

    colors = {
        "Oily": "#FFF3B0",
        "Normal": "#C8F7C5",
        "Dry": "#B3D9FF"
    }

    bg = alt.Chart(zones).mark_rect(opacity=0.3).encode(
        y="ymin:Q",
        y2="ymax:Q",
        color=alt.Color(
            "zone:N",
            scale=alt.Scale(domain=list(colors.keys()), range=list(colors.values())),
            legend=None
        )
    )

    line = alt.Chart(df).mark_line(strokeWidth=2).encode(
        x="Index",
        y="Value"
    )

    st.altair_chart(bg + line, use_container_width=True)


import streamlit as st
import requests
import pandas as pd
import time
from datetime import datetime, timezone

# ================= ThingSpeak CONFIG =================
CHANNEL_ID = "3230700"
READ_API_KEY = "W5JUJ0Y2EB3LFM1B"
BASE_URL = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json"

# ================= Page Setup =================
st.set_page_config(
    page_title="Smart Skin Care Dashboard",
    layout="centered"
)

st.title("🧴 Smart Skin Care Device Dashboard")
st.caption("30-second Averaged Skin Analysis")

# ================= Session State =================
if "running" not in st.session_state:
    st.session_state.running = False

if "start_time" not in st.session_state:
    st.session_state.start_time = None

if "gsr_values" not in st.session_state:
    st.session_state.gsr_values = []

# ================= Controls =================
col1, col2 = st.columns(2)

with col1:
    if st.button("▶ Start"):
        st.session_state.running = True
        st.session_state.start_time = time.time()
        st.session_state.gsr_values = []

with col2:
    if st.button("🔄 Restart"):
        st.session_state.running = False
        st.session_state.start_time = None
        st.session_state.gsr_values = []

# ================= Functions =================
def fetch_latest():
    params = {"api_key": READ_API_KEY, "results": 1}
    r = requests.get(BASE_URL, params=params, timeout=5)
    data = r.json()
    if "feeds" not in data or not data["feeds"]:
        return None
    return data["feeds"][0]

def skin_status(avg_gsr):
    if avg_gsr < 1200:
        return "Dry", "🔴", "Use a moisturizer and hydrate well"
    elif avg_gsr < 2500:
        return "Normal", "🟢", "Skin condition is healthy"
    else:
        return "Oily", "🟡", "Use oil-control skincare products"

# ================= Main Display =================
placeholder = st.empty()

while st.session_state.running:
    feed = fetch_latest()

    if feed is None:
        st.error("🔴 Device Offline or No Data")
        break

    gsr = int(feed["field1"])
    temp = float(feed["field2"])
    hum = float(feed["field3"])
    ts = pd.to_datetime(feed["created_at"])

    # ================= Device Online Check =================
    now = datetime.now(timezone.utc)
    if (now - ts).total_seconds() > 60:
        st.error("🔴 Device Offline")
        break

    # ================= Timer =================
    elapsed = int(time.time() - st.session_state.start_time)
    remaining = max(0, 30 - elapsed)

    st.session_state.gsr_values.append(gsr)

    with placeholder.container():
        st.success("🟢 Measuring Skin Moisture")

        st.markdown(f"### ⏳ Time Remaining: **{remaining} seconds**")

        col1, col2, col3 = st.columns(3)
        col1.metric("💧 Current GSR", gsr)
        col2.metric("🌡 Temperature (°C)", temp)
        col3.metric("💨 Humidity (%)", hum)

        # Alerts
        if gsr < 1200:
            st.warning("⚠️ Skin moisture is low")

        if temp > 35:
            st.error("🔥 High temperature detected")

        # ================= Final Result =================
        if remaining == 0:
            avg_gsr = sum(st.session_state.gsr_values) / len(st.session_state.gsr_values)
            status, emoji, advice = skin_status(avg_gsr)

            st.markdown(
                f"""
                <div style="
                    padding:25px;
                    border-radius:15px;
                    background-color:#2f2f2f;
                    color:white;
                    text-align:center;
                    font-size:24px;
                ">
                {emoji} <b>Final Skin Type:</b> {status}<br>
                <small>Average GSR: {avg_gsr:.0f}</small><br><br>
                <small>{advice}</small>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.session_state.running = False

    time.sleep(2)

# ================= Idle State =================
if not st.session_state.running and not st.session_state.start_time:
    st.info("▶ Press Start to begin 30-second skin analysis")

import streamlit as st
from flask import Flask, request, jsonify
import threading
import time

# ---------------- GLOBAL DATA (DO NOT RESET) ----------------
if "data_store" not in st.session_state:
    st.session_state.data_store = {
        "moisture": 0.0,
        "scan": False
    }

data_store = st.session_state.data_store

# ---------------- FLASK APP ----------------
app = Flask(__name__)

@app.route("/update", methods=["POST"])
def update():
    data = request.get_json(force=True)
    if "moisture" in data:
        data_store["moisture"] = float(data["moisture"])
        return jsonify({"status": "ok"})
    return jsonify({"status": "error"}), 400

@app.route("/status", methods=["GET"])
def status():
    return jsonify({"scan": data_store["scan"]})

def run_flask():
    app.run(host="0.0.0.0", port=5000)

# ---------------- START FLASK ONLY ONCE ----------------
if "flask_started" not in st.session_state:
    threading.Thread(target=run_flask, daemon=True).start()
    st.session_state.flask_started = True
    time.sleep(1)

# ---------------- STREAMLIT UI ----------------
st.set_page_config(page_title="Skin Care Dashboard", layout="centered")
st.title("🧴 Smart Skin Care Dashboard")

col1, col2 = st.columns(2)

with col1:
    if st.button("▶ Start Scan"):
        data_store["scan"] = True

with col2:
    if st.button("⏹ Stop Scan"):
        data_store["scan"] = False

st.markdown(f"### 🔄 Scan Enabled: `{data_store['scan']}`")
st.metric("💧 Skin Moisture (%)", f"{data_store['moisture']:.2f}")

st.caption("Flask API running on port 5000")

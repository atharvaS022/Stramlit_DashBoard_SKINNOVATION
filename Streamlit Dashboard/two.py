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

if "timestamps" not in st.session_state:
    st.session_state.timestamps = []

if "temperature_values" not in st.session_state:
    st.session_state.temperature_values = []

if "all_readings" not in st.session_state:
    st.session_state.all_readings = []

# ================= Animated Status Styles =================
def get_pulsing_indicator(text, color="green"):
    """Generate pulsing animated indicator"""
    return f"""
    <style>
        @keyframes pulse {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
            100% {{ opacity: 1; }}
        }}
        .pulse-indicator {{
            display: inline-block;
            animation: pulse 1.5s infinite;
            color: {color};
            font-size: 20px;
        }}
    </style>
    <div class="pulse-indicator">● {text}</div>
    """

def get_blinking_led(status="online"):
    """Generate blinking LED indicator"""
    color = "lime" if status == "online" else "red"
    return f"""
    <style>
        @keyframes blink {{
            0%, 49% {{ opacity: 1; }}
            50%, 100% {{ opacity: 0.3; }}
        }}
        .led-indicator {{
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background-color: {color};
            animation: blink 1s infinite;
            margin-right: 8px;
        }}
    </style>
    <span class="led-indicator"></span>
    """

# ================= Controls =================
col1, col2 = st.columns(2)

with col1:
    if st.button("▶ Start"):
        st.session_state.running = True
        st.session_state.start_time = time.time()
        st.session_state.gsr_values = []
        st.session_state.timestamps = []

with col2:
    if st.button("🔄 Restart"):
        st.session_state.running = False
        st.session_state.start_time = None
        st.session_state.gsr_values = []
        st.session_state.timestamps = []

# ================= Device Status Indicator =================
device_status_placeholder = st.empty()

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
        return "Oily", "🟡", "Use oil-control skincare products"
    elif avg_gsr < 2500:
        return "Normal", "🟢", "Skin condition is healthy"
    else:
        return "Dry", "🔴", "Use a moisturizer and hydrate well"

def get_product_recommendations(skin_type):
    recommendations = {
        "Oily": [
            "🧴 Gel-based cleanser",
            "🧴 Oil-free moisturizer",
            "🧴 Clay masks",
            "🧴 Salicylic acid toner",
            "🧴 Lightweight sunscreen"
        ],
        "Normal": [
            "🧴 Gentle cleanser",
            "🧴 Balanced moisturizer",
            "🧴 Hydrating serum",
            "🧴 Weekly exfoliant",
            "🧴 SPF 30+ sunscreen"
        ],
        "Dry": [
            "🧴 Creamy cleanser",
            "🧴 Rich moisturizer",
            "🧴 Hyaluronic acid serum",
            "🧴 Facial oil",
            "🧴 Hydrating mask"
        ]
    }
    return recommendations.get(skin_type, [])

def get_personalized_recommendations(skin_type, temp, humidity, avg_gsr):
    """Rule-based expert system for personalized skincare recommendations"""
    recommendations = []
    
    # Base recommendations by skin type
    if skin_type == "Oily":
        recommendations.append("🧴 Use gel-based cleanser for oil control")
        recommendations.append("🧴 Apply oil-free, lightweight moisturizer")
    elif skin_type == "Normal":
        recommendations.append("🧴 Use gentle cleanser to maintain balance")
        recommendations.append("🧴 Apply balanced moisturizer")
    else:  # Dry
        recommendations.append("🧴 Use creamy cleanser")
        recommendations.append("🧴 Apply rich, nourishing moisturizer")
    
    # Temperature-based rules
    if temp > 32:
        recommendations.append("🌡️ High temperature detected: Use cooling gel or hydrating spray")
        if skin_type == "Oily":
            recommendations.append("🌡️ Increase clay mask usage to control oil production")
    elif temp < 15:
        recommendations.append("🌡️ Low temperature: Use occlusive moisturizers to lock moisture")
    
    # Humidity-based rules
    if humidity < 30:
        recommendations.append("💨 Low humidity: Apply hyaluronic acid serum before moisturizer")
        if skin_type == "Dry":
            recommendations.append("💨 Use facial oil as final step to seal moisture")
    elif humidity > 70:
        recommendations.append("💨 High humidity: Use lightweight, non-greasy products")
        if skin_type == "Oily":
            recommendations.append("💨 Consider mattifying primer to prevent excess shine")
    
    # GSR-based rules
    if avg_gsr < 1000:
        recommendations.append("💧 Critically low moisture: Use intensive hydrating mask 2-3x weekly")
    elif avg_gsr > 3000:
        recommendations.append("💧 Very dry skin: Consider professional facial treatments")
    
    return recommendations

def get_environmental_conclusion(temp, humidity):
    """Generate environmental condition summary"""
    temp_status = ""
    humidity_status = ""
    
    if temp > 32:
        temp_status = "🔥 High temperature environment"
    elif temp > 25:
        temp_status = "🌤️ Warm temperature environment"
    elif temp > 15:
        temp_status = "😊 Moderate temperature environment"
    else:
        temp_status = "❄️ Cold temperature environment"
    
    if humidity < 30:
        humidity_status = "🏜️ Very dry air (low humidity)"
    elif humidity < 50:
        humidity_status = "💨 Dry air conditions"
    elif humidity < 70:
        humidity_status = "💧 Balanced humidity levels"
    else:
        humidity_status = "💦 High humidity environment"
    
    return temp_status, humidity_status

def get_skin_health_score(avg_gsr, temp, humidity):
    """Calculate comprehensive skin health score (0-100)"""
    score = 50  # Base score
    
    # GSR Component (0-35 points)
    if 1200 <= avg_gsr <= 2500:
        gsr_score = 35  # Perfect range
    elif avg_gsr < 1200:
        # Oily skin
        gsr_score = max(0, 35 - ((1200 - avg_gsr) / 50))
    else:
        # Dry skin
        gsr_score = max(0, 35 - ((avg_gsr - 2500) / 100))
    
    # Temperature Component (0-25 points)
    if 20 <= temp <= 28:
        temp_score = 25  # Ideal range
    elif 15 <= temp < 20 or 28 < temp <= 32:
        temp_score = 15
    else:
        temp_score = max(0, 25 - (abs(temp - 23.5) * 2))
    
    # Humidity Component (0-25 points)
    if 40 <= humidity <= 60:
        humidity_score = 25  # Ideal range
    elif 30 <= humidity < 40 or 60 < humidity <= 70:
        humidity_score = 15
    else:
        humidity_score = max(0, 25 - (abs(humidity - 50) / 5))
    
    total_score = gsr_score + temp_score + humidity_score
    return min(100, max(0, total_score))

def get_health_score_color(score):
    """Return color based on health score"""
    if score >= 80:
        return "#00cc44"  # Green
    elif score >= 60:
        return "#ffaa00"  # Orange
    elif score >= 40:
        return "#ff6600"  # Dark Orange
    else:
        return "#cc0000"  # Red

def get_health_score_gauge(score):
    """Generate circular gauge for health score"""
    color = get_health_score_color(score)
    percentage = score
    
    return f"""
    <style>
        .gauge-container {{
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 20px 0;
        }}
        .gauge {{
            width: 200px;
            height: 200px;
            border-radius: 50%;
            background: conic-gradient({color} 0deg {percentage * 3.6}deg, #333 {percentage * 3.6}deg 360deg);
            display: flex;
            justify-content: center;
            align-items: center;
            box-shadow: 0 0 20px rgba(0,0,0,0.3);
        }}
        .gauge-inner {{
            width: 170px;
            height: 170px;
            border-radius: 50%;
            background-color: #2f2f2f;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            color: white;
            font-weight: bold;
        }}
        .gauge-score {{
            font-size: 48px;
            color: {color};
        }}
        .gauge-label {{
            font-size: 14px;
            color: #aaa;
        }}
    </style>
    <div class="gauge-container">
        <div class="gauge">
            <div class="gauge-inner">
                <div class="gauge-score">{score:.0f}</div>
                <div class="gauge-label">Health Score</div>
            </div>
        </div>
    </div>
    """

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
    device_online = (now - ts).total_seconds() <= 60
    
    with device_status_placeholder.container():
        if device_online:
            st.markdown(get_blinking_led("online") + "<b>Device Online</b>", unsafe_allow_html=True)
        else:
            st.markdown(get_blinking_led("offline") + "<b>Device Offline</b>", unsafe_allow_html=True)
    
    if not device_online:
        st.error("🔴 Device Offline")
        break

    # ================= Timer =================
    elapsed = int(time.time() - st.session_state.start_time)
    remaining = max(0, 30 - elapsed)

    st.session_state.gsr_values.append(gsr)
    st.session_state.timestamps.append(elapsed)

    with placeholder.container():
        # ================= Pulsing Measuring Indicator =================
        st.markdown(get_pulsing_indicator("Measuring Skin Moisture", "cyan"), unsafe_allow_html=True)

        st.markdown(f"### ⏳ Time Remaining: **{remaining} seconds**")

        # ================= Progress Bar =================
        progress = (30 - remaining) / 30
        st.progress(progress)

        col1, col2, col3 = st.columns(3)
        col1.metric("💧 Current GSR", gsr)
        col2.metric("🌡 Temperature (°C)", temp)
        col3.metric("💨 Humidity (%)", hum)

        # ================= Current Session GSR Graph =================
        if len(st.session_state.gsr_values) > 0:
            st.subheader("📊 Current Session Reading")
            df_current = pd.DataFrame({
                "Time (s)": st.session_state.timestamps,
                "GSR": st.session_state.gsr_values
            })
            st.line_chart(df_current.set_index("Time (s)"), use_container_width=True)

        # ================= Trend Graph (Last 10-15 Readings) =================
        if len(st.session_state.all_readings) > 0:
            st.subheader("📈 Trend Analysis (Last 10-15 Readings)")
            
            # Keep only last 15 readings
            trend_data = st.session_state.all_readings[-15:]
            reading_numbers = list(range(1, len(trend_data) + 1))
            gsr_trend = [r['gsr'] for r in trend_data]
            temp_trend = [r['temp'] for r in trend_data]
            
            df_trend = pd.DataFrame({
                "Reading #": reading_numbers,
                "GSR": gsr_trend,
                "Temperature (°C)": temp_trend
            })
            
            col_gsr, col_temp = st.columns(2)
            
            with col_gsr:
                st.write("**GSR Trend**")
                st.line_chart(df_trend.set_index("Reading #")[["GSR"]], use_container_width=True)
                gsr_stability = max(gsr_trend) - min(gsr_trend)
                st.caption(f"GSR Variance: {gsr_stability:.0f} (Lower = More Stable)")
            
            with col_temp:
                st.write("**Temperature Trend**")
                st.line_chart(df_trend.set_index("Reading #")[["Temperature (°C)"]], use_container_width=True)
                temp_stability = max(temp_trend) - min(temp_trend)
                st.caption(f"Temp Variance: {temp_stability:.2f}°C (Lower = More Stable)")

        # Alerts
        if gsr < 1200:
            st.warning("⚠️ Skin moisture is low")

        if temp > 35:
            st.error("🔥 High temperature detected")

        # ================= Final Result =================
        if remaining == 0:
            avg_gsr = sum(st.session_state.gsr_values) / len(st.session_state.gsr_values)
            status, emoji, advice = skin_status(avg_gsr)
            
            # Calculate skin health score
            health_score = get_skin_health_score(avg_gsr, temp, hum)
            
            # Store current reading to all_readings
            st.session_state.all_readings.append({
                'gsr': avg_gsr,
                'temp': temp,
                'timestamp': datetime.now(timezone.utc)
            })
            
            # Get personalized recommendations based on all factors
            personalized = get_personalized_recommendations(status, temp, hum, avg_gsr)
            temp_conclusion, humidity_conclusion = get_environmental_conclusion(temp, hum)
            
            personalized_text = "<br>".join(personalized)

            # Display Health Score Gauge
            st.markdown(get_health_score_gauge(health_score), unsafe_allow_html=True)

            st.markdown(
                f"""
                <div style="
                    padding:25px;
                    border-radius:15px;
                    background-color:#2f2f2f;
                    color:white;
                    text-align:left;
                    font-size:24px;
                    max-width:600px;
                    margin:0 auto;
                ">
                <div style="text-align:center;"><b>{emoji} Final Skin Type: {status}</b></div>
                <small>Average GSR: {avg_gsr:.0f}</small><br><br>
                <small>{advice}</small><br><br>
                <b style="font-size:16px;">🌍 Environmental Conditions:</b><br>
                <small style="font-size:14px;">{temp_conclusion} ({temp}°C)<br>{humidity_conclusion} ({hum}%)</small><br><br>
                <b style="font-size:18px;">🎯 Personalized Recommendations:</b><br>
                <small style="font-size:14px;">{personalized_text}</small>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.session_state.running = False

    time.sleep(0.25)

# ================= Idle State =================
if not st.session_state.running and not st.session_state.start_time:
    st.info("▶ Press Start to begin 30-second skin analysis")

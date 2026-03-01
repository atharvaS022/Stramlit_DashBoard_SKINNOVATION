import streamlit as st
from datetime import datetime, timedelta
import json
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.units import inch
import io
import base64
from PIL import Image
import requests
import time
from threading import Thread

# Page configuration
st.set_page_config(
    page_title="Skinovation",
    page_icon="💖",
    layout="wide"
)

# ============ ThingSpeak Configuration ============
THINGSPEAK_CHANNEL_ID = "3230700"
THINGSPEAK_API_KEY = "W5JUJ0Y2EB3LFM1B"
THINGSPEAK_URL = f"https://api.thingspeak.com/channels/{THINGSPEAK_CHANNEL_ID}/feeds.json"

# Field mapping from ThingSpeak fields
THINGSPEAK_FIELDS = {
    "gsr": "field1",      # Skin Oil Level (GSR)
    "temperature": "field2",  # Temperature
    "humidity": "field3"      # Humidity
}

def fetch_thingspeak_data(num_results=1):
    """Fetch latest data from ThingSpeak channel"""
    try:
        params = {
            "api_key": THINGSPEAK_API_KEY,
            "results": num_results
        }
        response = requests.get(THINGSPEAK_URL, params=params, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching ThingSpeak data: {e}")
        return None

def get_latest_sensor_readings():
    """Get the latest sensor readings from ThingSpeak"""
    data = fetch_thingspeak_data(num_results=1)
    if data and 'feeds' in data and len(data['feeds']) > 0:
        feed = data['feeds'][0]
        return {
            'gsr': float(feed.get('field1', 0)) if feed.get('field1') else 0,
            'temperature': float(feed.get('field2', 0)) if feed.get('field2') else 0,
            'humidity': float(feed.get('field3', 0)) if feed.get('field3') else 0,
            'timestamp': feed.get('created_at', '')
        }
    return None

def fetch_sensor_data_for_duration(duration_seconds=30):
    """Fetch sensor data for a specified duration and return averages"""
    readings = {
        'gsr': [],
        'temperature': [],
        'humidity': [],
        'timestamps': []
    }
    
    end_time = time.time() + duration_seconds
    progress_placeholder = st.empty()
    timer_placeholder = st.empty()
    data_placeholder = st.empty()
    
    while time.time() < end_time:
        remaining = end_time - time.time()
        elapsed = duration_seconds - remaining
        progress_placeholder.progress(elapsed / duration_seconds)
        
        # Display countdown timer
        timer_placeholder.markdown(f"<h3 style='text-align: center; color: #FF69B4;'>⏱️ Time remaining: {int(remaining)}s</h3>", unsafe_allow_html=True)
        
        data = fetch_thingspeak_data(num_results=1)
        if data and 'feeds' in data and len(data['feeds']) > 0:
            feed = data['feeds'][0]
            gsr = float(feed.get('field1', 0)) if feed.get('field1') else 0
            temperature = float(feed.get('field2', 0)) if feed.get('field2') else 0
            humidity = float(feed.get('field3', 0)) if feed.get('field3') else 0
            timestamp = feed.get('created_at', '')
            
            readings['gsr'].append(gsr)
            readings['temperature'].append(temperature)
            readings['humidity'].append(humidity)
            readings['timestamps'].append(timestamp)
            
            # Update display with current readings
            with data_placeholder.container():
                st.info(f"📊 Readings captured: {len(readings['gsr'])}")
        
        time.sleep(1)  # Fetch every 1 second
    
    # Calculate averages
    if readings['gsr']:
        averages = {
            'gsr': sum(readings['gsr']) / len(readings['gsr']),
            'temperature': sum(readings['temperature']) / len(readings['temperature']),
            'humidity': sum(readings['humidity']) / len(readings['humidity']),
            'reading_count': len(readings['gsr'])
        }
        return averages, readings
    else:
        return None, readings

# Custom CSS for styling with animations
st.markdown("""
    <style>
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    @keyframes slideBackground {
        0% {
            background-position: 0% 50%;
        }
        50% {
            background-position: 100% 50%;
        }
        100% {
            background-position: 0% 50%;
        }
    }
    
    @keyframes pulse {
        0%, 100% {
            opacity: 1;
        }
        50% {
            opacity: 0.8;
        }
    }
    
    @keyframes shimmer {
        0% {
            background-position: -1000px 0;
        }
        100% {
            background-position: 1000px 0;
        }
    }
    
    .main-title {
        text-align: center;
        font-size: 56px;
        font-weight: 900;
        letter-spacing: 3px;
        font-family: 'Copperplate Gothic Bold', 'Copperplate', serif;
        text-shadow: 3px 3px 8px rgba(255, 20, 147, 0.3), 
                     0px 0px 20px rgba(255, 105, 180, 0.2);
        animation: fadeInUp 0.8s ease-out, titleGlow 2s ease-in-out infinite;
        background: linear-gradient(135deg, #FF1493 0%, #FF69B4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        padding: 20px 0;
        margin-bottom: 30px;
    }

    @keyframes titleGlow {
        0%, 100% {
            text-shadow: 3px 3px 8px rgba(255, 20, 147, 0.3), 
                         0px 0px 20px rgba(255, 105, 180, 0.2);
            transform: scale(1);
        }
        50% {
            text-shadow: 3px 3px 15px rgba(255, 20, 147, 0.6), 
                         0px 0px 30px rgba(255, 105, 180, 0.4),
                         0px 0px 40px rgba(255, 105, 180, 0.3);
            transform: scale(1.02);
        }
    }
    
    .welcome-message {
        position: relative;
        background: linear-gradient(-45deg, #FFF5F7, #FFE4F0, #FFF0F5, #FFE4F0);
        background-size: 400% 400%;
        padding: 40px;
        border-radius: 15px;
        border: 3px solid #FF69B4;
        margin: 20px auto;
        font-size: 16px;
        line-height: 1.8;
        text-align: center;
        white-space: pre-wrap;
        word-wrap: break-word;
        color: #000000;
        animation: slideBackground 6s ease infinite, fadeInUp 1s ease-out, pulse 3s ease-in-out infinite;
        box-shadow: 0 8px 32px rgba(255, 105, 180, 0.3), inset 0 0 30px rgba(255, 105, 180, 0.1);
        overflow: hidden;
        max-width: 900px;
        width: 100%;
    }
    
    .welcome-message::before {
        content: '';
        position: absolute;
        top: 0;
        left: -1000px;
        width: 1000px;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.4), transparent);
        animation: shimmer 3s infinite;
        pointer-events: none;
    }
    
    .welcome-text {
        position: relative;
        z-index: 1;
    }
    
    .user-info-box {
        background: linear-gradient(135deg, #FFE4F0 0%, #FFF5F7 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border: 2px solid #FF69B4;
        color: #000000;
    }
    
    .sensor-data {
        background: linear-gradient(135deg, #FFE4F0 0%, #FFF5F7 100%);
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
        text-align: center;
        border: 2px solid #FF69B4;
        color: #000000;
    }
    
    .sensor-value {
        font-size: 24px;
        font-weight: bold;
        color: #FF1493;
        margin: 10px 0;
    }
    
    .recommendation-box {
        background: linear-gradient(135deg, #FFF5F7 0%, #FFE4F0 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #FF69B4;
        font-size: 16px;
        line-height: 1.8;
        color: #000000;
    }
    
    .precautions-box {
        background: linear-gradient(135deg, #FFE4E1 0%, #FFC0CB 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #DC143C;
        font-size: 16px;
        line-height: 1.8;
        color: #000000;
    }
    
    .routine-section {
        background: white;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        box-shadow: 0 4px 15px rgba(255, 105, 180, 0.1);
        color: #000000;
    }
    
    .routine-title {
        color: #FF69B4;
        font-weight: bold;
        font-size: 18px;
        margin-bottom: 10px;
    }
    
    .weather-box {
        background: linear-gradient(135deg, #87CEEB 0%, #B0E0E6 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #4682B4;
        font-size: 16px;
        line-height: 1.8;
        color: #000000;
    }
    
    .tracker-box {
        background: linear-gradient(135deg, #FFE4F0 0%, #FFF5F7 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border: 2px solid #FF69B4;
        color: #000000;
    }
    
    .locked-tab-message {
        background: linear-gradient(135deg, #FFE4E1 0%, #FFC0CB 100%);
        padding: 40px;
        border-radius: 15px;
        border: 2px solid #DC143C;
        text-align: center;
        margin: 40px 0;
    }
    
    .locked-tab-message h2 {
        color: #DC143C;
        margin-bottom: 20px;
    }
    
    .locked-tab-message p {
        color: #000000;
        font-size: 16px;
        line-height: 1.6;
    }
    
    .photo-gallery-card {
        background: linear-gradient(135deg, #FFF5F7 0%, #FFE4F0 100%);
        padding: 20px;
        border-radius: 15px;
        margin: 15px 0;
        border: 2px solid #FF69B4;
        box-shadow: 0 4px 15px rgba(255, 105, 180, 0.2);
    }
    
    .photo-comparison {
        display: flex;
        gap: 20px;
        margin: 20px 0;
        justify-content: center;
    }
    
    .photo-item {
        text-align: center;
        background: white;
        padding: 15px;
        border-radius: 10px;
        border: 2px solid #FF69B4;
        flex: 1;
        max-width: 300px;
    }
    
    .photo-label {
        color: #FF69B4;
        font-weight: bold;
        font-size: 16px;
        margin-bottom: 10px;
    }
    
    .photo-date {
        color: #666666;
        font-size: 12px;
        margin-top: 10px;
    }
    
    .timeline-container {
        background: linear-gradient(135deg, #FFE4F0 0%, #FFF5F7 100%);
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #FF69B4;
    }
    
    .timeline-item {
        background: white;
        padding: 15px;
        margin: 10px 0;
        border-radius: 10px;
        border-left: 4px solid #FF1493;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'routine_tracker' not in st.session_state:
    st.session_state.routine_tracker = {}
if 'tracker_date' not in st.session_state:
    st.session_state.tracker_date = datetime.now().strftime("%Y-%m-%d")
if 'gsr_value' not in st.session_state:
    st.session_state.gsr_value = None
if 'temperature' not in st.session_state:
    st.session_state.temperature = None
if 'humidity' not in st.session_state:
    st.session_state.humidity = None
if 'user_name' not in st.session_state:
    st.session_state.user_name = ""
if 'user_dob' not in st.session_state:
    st.session_state.user_dob = None
if 'selected_year' not in st.session_state:
    st.session_state.selected_year = datetime.now().year
if 'birth_year' not in st.session_state:
    st.session_state.birth_year = 2000
if 'birth_month' not in st.session_state:
    st.session_state.birth_month = 1
if 'birth_day' not in st.session_state:
    st.session_state.birth_day = 1
if 'profile_complete' not in st.session_state:
    st.session_state.profile_complete = False
if 'photo_gallery' not in st.session_state:
    st.session_state.photo_gallery = []
if 'reading_in_progress' not in st.session_state:
    st.session_state.reading_in_progress = False
if 'last_reading' not in st.session_state:
    st.session_state.last_reading = None

# Title
st.markdown('<div class="main-title">SKINOVATION</div>', unsafe_allow_html=True)

# Function to calculate age
def calculate_age(dob):
    """Calculate age from date of birth"""
    today = datetime.now().date()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age

# Function to check if profile is complete
def is_profile_complete():
    """Check if user has filled in name and date of birth"""
    return st.session_state.user_name.strip() != "" and st.session_state.user_dob is not None

# Function to convert image to base64
def image_to_base64(image):
    """Convert PIL Image to base64 string"""
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return img_str

# Function to convert base64 to image
def base64_to_image(img_str):
    """Convert base64 string back to PIL Image"""
    img_data = base64.b64decode(img_str)
    img = Image.open(io.BytesIO(img_data))
    return img

# Skin recommendations function
def get_skin_recommendations(gsr):
    if 0 <= gsr <= 1300:
        return {
            "type": "Oily",
            "description": "High sebum production, shiny skin with frequent breakouts",
            "cleanser": "Salicylic acid (BHA), Benzoyl peroxide (2-5%), Niacinamide, Tea tree oil, Charcoal/Clay cleansers",
            "moisturizer": "Hyaluronic acid, Glycerin, Oil-free, Squalane/jojoba oil",
            "sunscreen": "Gel-based SPF 30+, Mineral SPF",
            "morning": "Cleanser → Moisturizer → SPF 30+",
            "evening": "Cleanser (BHA/clay) → Toner/Serum (Niacinamide) → Moisturizer",
            "weekly": "1-2 BHA exfoliations, clay mask 1-2x, spot treatment with benzoyl peroxide/tea tree oil",
            "tips": "Oil blotting sheets, avoid over-washing, keep makeup light, wash pillowcases/brushes regularly",
            "precautions": "Patch test all products, avoid harsh scrubs, don't squeeze pimples, apply sunscreen daily, monitor for irritation, consult dermatologist if severe",
            "diet": "Water, omega-3s, fruits/vegetables, green tea. Limit: fried/oily foods, high sugar, excess dairy"
        }
    elif 1300 < gsr <= 2500:
        return {
            "type": "Normal",
            "description": "Well-balanced skin with minimal issues, few breakouts",
            "cleanser": "Gentle cleanser, pH-balanced, Niacinamide",
            "moisturizer": "Lightweight moisturizer, Hyaluronic acid, Glycerin",
            "sunscreen": "Broad-spectrum SPF 30+, any formula",
            "morning": "Cleanser → Toner → Moisturizer → SPF 30+",
            "evening": "Cleanser → Serum (optional) → Moisturizer",
            "weekly": "1x gentle exfoliation, optional hydrating mask",
            "tips": "Maintain consistent routine, stay hydrated, protect from sun, get adequate sleep",
            "precautions": "Continue daily sunscreen, patch test new products, maintain moisture barrier, avoid over-treatment",
            "diet": "Balanced diet with fruits, vegetables, water, omega-3s. Limit: excess sugar, processed foods"
        }
    else:
        return {
            "type": "Dry",
            "description": "Low sebum production, tight feeling skin, flakiness possible",
            "cleanser": "Gentle, hydrating cleanser, Milk cleanser, Oils/Balms",
            "moisturizer": "Rich moisturizer, Ceramides, Hyaluronic acid, Peptides, Oils (Jojoba, Argan)",
            "sunscreen": "Cream-based or hydrating SPF 30+",
            "morning": "Gentle cleanser → Hydrating toner → Moisturizer → SPF 30+",
            "evening": "Gentle cleanser → Serum (hydrating) → Rich moisturizer → Optional facial oil",
            "weekly": "1x gentle hydrating mask, minimal exfoliation",
            "tips": "Extra moisturizing steps, use facial oils, avoid hot water, use humidifier, apply moisturizer to damp skin",
            "precautions": "Avoid harsh scrubs, limit exfoliation, don't over-wash, patch test products, keep skin hydrated continuously",
            "diet": "Water, healthy fats (avocado, nuts, seeds), omega-3s, hydrating foods. Limit: caffeine, alcohol, salty foods"
        }

# Weather recommendations function
def get_weather_recommendations(temp, humidity):
    recommendations = []
    
    if temp > 30:
        recommendations.append({
            "emoji": "☀️",
            "condition": "High Temperature",
            "advice": "Use lightweight, water-based moisturizers. Apply sunscreen SPF 30+ every 2 hours. Increase water intake and keep skin hydrated. Consider hydrating face mists."
        })
    elif temp < 10:
        recommendations.append({
            "emoji": "❄️",
            "condition": "Low Temperature",
            "advice": "Use richer, heavier moisturizers. Increase humidity with humidifiers. Avoid exfoliating frequently. Wear protective clothing and apply extra sunscreen in snowy areas."
        })
    else:
        recommendations.append({
            "emoji": "🌤️",
            "condition": "Mild Temperature",
            "advice": "Optimal weather for skincare. Maintain regular routine. Apply SPF 15+ for sun protection. Continue with your standard moisturizer."
        })
    
    if humidity > 70:
        recommendations.append({
            "emoji": "💧",
            "condition": "High Humidity",
            "advice": "Use gel-based or lightweight moisturizers. Consider mattifying products. Cleanse twice daily to prevent clogged pores. Use oil-control products."
        })
    elif humidity < 30:
        recommendations.append({
            "emoji": "💨",
            "condition": "Low Humidity",
            "advice": "Increase moisturizer application. Use hydrating serums with hyaluronic acid. Apply moisturizer to damp skin. Use humidifier indoors."
        })
    else:
        recommendations.append({
            "emoji": "⚖️",
            "condition": "Balanced Humidity",
            "advice": "Ideal conditions for skin. Maintain your regular skincare routine. Continue with your current moisturizer and hydration levels."
        })
    
    return recommendations

# Acne recommendations function
def get_acne_recommendations():
    return {
        "products": ["Salicylic acid (BHA) 2%", "Benzoyl peroxide 2.5-5%", "Niacinamide serum", "Tea tree oil (diluted)", "Clay cleansers", "Azelaic acid"],
        "routine": "Morning: Gentle cleanser → Salicylic acid toner → Moisturizer → SPF 30+\nEvening: Gentle cleanser → Benzoyl peroxide (alternate with tea tree oil) → Moisturizer",
        "diet": "Avoid: Dairy, high-sugar foods, fried/oily foods, refined carbs. Include: Water, omega-3s, fruits, vegetables, green tea, zinc-rich foods",
        "precautions": "Don't squeeze or pick pimples. Avoid touching face frequently. Change pillowcase daily. Use non-comedogenic products. Consult dermatologist if severe."
    }

# Dark spots recommendations function
def get_dark_spots_recommendations():
    return {
        "products": ["Vitamin C serum", "Kojic acid", "AHA (Glycolic acid)", "Retinol/Retinoids", "Hydroquinone (prescription)", "Licorice extract"],
        "routine": "Morning: Cleanser → Vitamin C serum → Moisturizer → SPF 50+ (essential!)\nEvening: Cleanser → AHA or Retinol → Moisturizer",
        "diet": "Include: Antioxidant-rich foods (berries, dark chocolate), vitamin C sources (citrus, kiwi), omega-3s. Avoid: Excess sun exposure",
        "precautions": "Use high SPF sunscreen daily (prevents worsening). Patch test new products. Retinol increases sun sensitivity. Results take 4-12 weeks. Consult dermatologist for severe hyperpigmentation."
    }

# Pores recommendations function
def get_pores_recommendations():
    return {
        "products": ["BHA (Salicylic acid)", "Retinol", "Niacinamide", "Clay masks", "Primer with pore-filling properties", "Hyaluronic acid", "AHA (Glycolic acid)"],
        "routine": "Morning: Cleanser → BHA or Niacinamide → Moisturizer → Primer → SPF 30+\nEvening: Cleanser → Retinol (2-3x weekly) → Moisturizer",
        "diet": "Hydration is key: Drink plenty of water. Include: Omega-3s, antioxidants, vitamins. Limit: Excess sugar, alcohol, processed foods",
        "precautions": "Don't over-exfoliate. Start retinol slowly (1-2x weekly). Use sunscreen to prevent pore enlargement. Be patient - pore reduction takes months."
    }

# Tab navigation
tab0, tab1, tab2, tab3, tab4 = st.tabs(["👤 User Profile", "🏠 Welcome", "📊 Analysis & Recommendations", "✅ Routine Tracker", "📸 Photo Gallery"])

# TAB 0: USER PROFILE PAGE (FIRST PAGE)
with tab0:
    st.markdown("---")
    st.markdown("<h2 style='text-align: center; color: #FF69B4;'>👤 User Profile</h2>", unsafe_allow_html=True)
    
    st.markdown("<h3 style='text-align: center; color: #FF69B4;'>Enter Your Information</h3>", unsafe_allow_html=True)
    
    st.markdown("---")
    
    # First Row: Name
    st.markdown("<p style='color: #FF69B4;'><b>Full Name</b></p>", unsafe_allow_html=True)
    st.session_state.user_name = st.text_input("Enter your name", value=st.session_state.user_name, placeholder="e.g., Sarah", label_visibility="collapsed")
    
    st.markdown("---")
    
    # Second Row: Date of Birth
    st.markdown("<p style='color: #FF69B4;'><b>Date of Birth</b></p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("<p style='text-align: center; color: #FF69B4;'><b>Year</b></p>", unsafe_allow_html=True)
        st.session_state.birth_year = st.selectbox("Birth Year", range(1950, datetime.now().year + 1), index=datetime.now().year - 1950, key="birth_year_select", label_visibility="collapsed")
    
    with col2:
        st.markdown("<p style='text-align: center; color: #FF69B4;'><b>Month</b></p>", unsafe_allow_html=True)
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        selected_month = st.selectbox("Birth Month", months, index=st.session_state.birth_month - 1, key="birth_month_select", label_visibility="collapsed")
        st.session_state.birth_month = months.index(selected_month) + 1
    
    with col3:
        st.markdown("<p style='text-align: center; color: #FF69B4;'><b>Date</b></p>", unsafe_allow_html=True)
        st.session_state.birth_day = st.selectbox("Birth Date", range(1, 32), index=st.session_state.birth_day - 1, key="birth_day_select", label_visibility="collapsed")
    
    st.markdown("---")
    
    # Create DOB object
    try:
        st.session_state.user_dob = datetime(st.session_state.birth_year, st.session_state.birth_month, st.session_state.birth_day).date()
        st.session_state.profile_complete = is_profile_complete()
    except ValueError:
        st.error("Invalid date selected. Please select a valid date.")
        st.session_state.user_dob = None
        st.session_state.profile_complete = False
    
    if st.session_state.user_name and st.session_state.user_dob:
        user_age = calculate_age(st.session_state.user_dob)
        st.markdown(f"""
        <div class='user-info-box'>
        <h3 style='text-align: center; color: #FF69B4;'>Profile Summary</h3>
        <p style='text-align: center; color: #000000;'><b>Name:</b> {st.session_state.user_name}</p>
        <p style='text-align: center; color: #000000;'><b>Date of Birth:</b> {st.session_state.user_dob.strftime('%B %d, %Y')}</p>
        <p style='text-align: center; color: #000000;'><b>Age:</b> {user_age} years old</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("<h3 style='text-align: center; color: #FF69B4;'>✅ Profile Complete! 👉 Click on 'Welcome' tab to continue!</h3>", unsafe_allow_html=True)
    else:
        st.markdown("<p style='text-align: center; color: #FF69B4;'>⚠️ Please fill in all your information to unlock other pages.</p>", unsafe_allow_html=True)

# TAB 1: WELCOME PAGE
with tab1:
    if not is_profile_complete():
        st.markdown("""
        <div class="locked-tab-message">
        <h2>🔒 Profile Incomplete</h2>
        <p>Please complete your profile first by filling in your <b>Name</b> and <b>Date of Birth</b> in the <b>User Profile</b> tab.</p>
        <p>Once you complete your profile, all other pages will be accessible!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
            <div class="welcome-message">
                <div class="welcome-text">
✨ Welcome to Skinovation – Where Your Skin's Journey Begins! ✨

Discover the secrets to healthy, glowing skin with expert tips, personalized routines, and the latest in skincare innovations. Because your skin deserves care, knowledge, and a touch of love every day.

Glow. Care. Innovate. That's the Skinovation promise. 💖
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        if st.session_state.user_name:
            st.markdown(f"<h3 style='text-align: center; color: #FF69B4;'>Welcome, {st.session_state.user_name}! 💖</h3>", unsafe_allow_html=True)
        
        st.markdown("<h3 style='text-align: center; color: #FF69B4;'>👉 Click on 'Analysis & Recommendations' tab to get started!</h3>", unsafe_allow_html=True)

# TAB 2: ANALYSIS & RECOMMENDATIONS PAGE
with tab2:
    if not is_profile_complete():
        st.markdown("""
        <div class="locked-tab-message">
        <h2>🔒 Profile Incomplete</h2>
        <p>Please complete your profile first by filling in your <b>Name</b> and <b>Date of Birth</b> in the <b>User Profile</b> tab.</p>
        <p>Once you complete your profile, all other pages will be accessible!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("---")
        st.markdown("<h2 style='text-align: center; color: #FF69B4;'>📊 Real-Time Skin Analysis</h2>", unsafe_allow_html=True)

        st.markdown("---")
        
        # ============ Data Collection Section (30-second only) ============
        st.markdown("<h3 style='color: #FF69B4;'>📡 Collect 30-Second Average</h3>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown("<p style='color: #FF69B4;'><b>Click the button to collect sensor data for 30 seconds</b></p>", unsafe_allow_html=True)
        
        with col2:
            if st.button("⏱️ START 30s", key="start_30sec_button"):
                st.session_state.reading_in_progress = True
                st.rerun()
        
        st.markdown("---")
        
        # Handle 30-second data collection
        if st.session_state.reading_in_progress:
            st.warning("📊 Collecting sensor data for 30 seconds... Please wait.")
            
            averages, all_readings = fetch_sensor_data_for_duration(duration_seconds=30)
            
            if averages:
                st.session_state.gsr_value = averages['gsr']
                st.session_state.temperature = averages['temperature']
                st.session_state.humidity = averages['humidity']
                st.session_state.reading_in_progress = False
                
                st.success(f"✅ Data collection complete! Collected {averages['reading_count']} readings.")
                st.rerun()
            else:
                st.error("❌ No data was collected during the 30-second window.")
                st.session_state.reading_in_progress = False

        # ============ Display Sensor Data ============
        st.markdown("<h3 style='color: #FF69B4;'>📊 Current Sensor Readings</h3>", unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)

        # GSR Sensor - Skin Oil Level
        with col1:
            st.markdown("<div class='sensor-data'><h3 style='color: #000000;'>🧴 Skin Oil Level (GSR)</h3>", unsafe_allow_html=True)
            if st.session_state.gsr_value is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.gsr_value:.1f}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>--</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START 30s' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        # DHT22 Sensor - Temperature
        with col2:
            st.markdown("<div class='sensor-data'><h3 style='color: #000000;'>🌡️ Temperature (°C)</h3>", unsafe_allow_html=True)
            if st.session_state.temperature is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.temperature:.1f}°C</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>-- °C</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START 30s' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        # Humidity Sensor
        with col3:
            st.markdown("<div class='sensor-data'><h3 style='color: #000000;'>💧 Humidity (%)</h3>", unsafe_allow_html=True)
            if st.session_state.humidity is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.humidity:.1f}%</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>-- %</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START 30s' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("---")
        
        # Only show recommendations if we have data
        if st.session_state.gsr_value is None or st.session_state.temperature is None or st.session_state.humidity is None:
            st.info("ℹ️ Please fetch sensor data to get personalized recommendations.")
        else:
            # Get recommendations
            gsr_value = st.session_state.gsr_value
            temperature = st.session_state.temperature
            humidity = st.session_state.humidity
            
            recommendations = get_skin_recommendations(gsr_value)

            # Display Skin Type
            st.markdown(f"<h2 style='text-align: center; color: #FF69B4;'>Your Skin Type: {recommendations['type']}</h2>", unsafe_allow_html=True)
            st.markdown(f"<p style='text-align: center; font-size: 16px; color: #000000;'>{recommendations['description']}</p>", unsafe_allow_html=True)

            st.markdown("---")

            # Display Recommendations
            st.markdown("<h3 style='color: #FF69B4;'>💡 Personalized Product Recommendations</h3>", unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown(f"""
                <div class='recommendation-box'>
                <strong style='color: #000000;'>🧼 Cleanser</strong><br>
                {recommendations['cleanser']}
                </div>
                """, unsafe_allow_html=True)

            with col2:
                st.markdown(f"""
                <div class='recommendation-box'>
                <strong style='color: #000000;'>💧 Moisturizer</strong><br>
                {recommendations['moisturizer']}
                </div>
                """, unsafe_allow_html=True)

            with col3:
                st.markdown(f"""
                <div class='recommendation-box'>
                <strong style='color: #000000;'>🛡️ Sunscreen</strong><br>
                {recommendations['sunscreen']}
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Daily Routine
            st.markdown("<h3 style='color: #FF69B4;'>📅 Your Daily Skincare Routine</h3>", unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown(f"""
                <div class='routine-section'>
                <div class='routine-title'>🌅 Morning Routine</div>
                <p style='color: #000000;'>{recommendations['morning']}</p>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                st.markdown(f"""
                <div class='routine-section'>
                <div class='routine-title'>🌙 Evening Routine</div>
                <p style='color: #000000;'>{recommendations['evening']}</p>
                </div>
                """, unsafe_allow_html=True)

            with col3:
                st.markdown(f"""
                <div class='routine-section'>
                <div class='routine-title'>📆 Weekly Routine</div>
                <p style='color: #000000;'>{recommendations['weekly']}</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Tips and Precautions
            st.markdown("<h3 style='color: #FF69B4;'>💡 Tips & ⚠️ Precautions</h3>", unsafe_allow_html=True)

            col1, col2 = st.columns(2)

            with col1:
                st.markdown(f"""
                <div class='recommendation-box'>
                <strong style='color: #000000;'>💡 Pro Tips</strong><br>
                <p style='color: #000000;'>{recommendations['tips']}</p>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                st.markdown(f"""
                <div class='precautions-box'>
                <strong style='color: #DC143C;'>⚠️ Precautions</strong><br>
                <p style='color: #000000;'>{recommendations['precautions']}</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Diet Recommendations
            st.markdown("<h3 style='color: #FF69B4;'>🥗 Diet Recommendations</h3>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class='recommendation-box'>
            <p style='color: #000000;'>{recommendations['diet']}</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("---")

            # Weather-based recommendations
            st.markdown("<h3 style='color: #FF69B4;'>🌦️ Weather-Based Skincare Recommendations</h3>", unsafe_allow_html=True)
            
            weather_recs = get_weather_recommendations(temperature, humidity)
            for rec in weather_recs:
                st.markdown(f"""
                <div class='weather-box'>
                <strong style='color: #000000;'>{rec['emoji']} {rec['condition']}</strong><br>
                <p style='color: #000000;'>{rec['advice']}</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Struggling with section
            st.markdown("<h3 style='color: #FF69B4;'>😟 Struggling with?</h3>", unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3)

            with col1:
                if st.button("💔 Acne"):
                    st.session_state.problem = "acne"

            with col2:
                if st.button("🌑 Dark Spots"):
                    st.session_state.problem = "dark_spots"

            with col3:
                if st.button("🔘 Pores"):
                    st.session_state.problem = "pores"

            # Display problem-specific recommendations
            if 'problem' in st.session_state:
                st.markdown("---")
                
                if st.session_state.problem == "acne":
                    acne_rec = get_acne_recommendations()
                    st.markdown("<h3 style='color: #FF69B4;'>💔 Acne Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Recommended Products:</strong><br>
                    {', '.join(acne_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Routine:</strong><br>
                    {acne_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Diet Tips:</strong><br>
                    {acne_rec['diet']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='precautions-box'>
                    <strong style='color: #DC143C;'>Precautions:</strong><br>
                    {acne_rec['precautions']}
                    </div>
                    """, unsafe_allow_html=True)
                
                elif st.session_state.problem == "dark_spots":
                    dark_rec = get_dark_spots_recommendations()
                    st.markdown("<h3 style='color: #FF69B4;'>🌑 Dark Spots Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Recommended Products:</strong><br>
                    {', '.join(dark_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Routine:</strong><br>
                    {dark_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Diet Tips:</strong><br>
                    {dark_rec['diet']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='precautions-box'>
                    <strong style='color: #DC143C;'>Precautions:</strong><br>
                    {dark_rec['precautions']}
                    </div>
                    """, unsafe_allow_html=True)
                
                elif st.session_state.problem == "pores":
                    pores_rec = get_pores_recommendations()
                    st.markdown("<h3 style='color: #FF69B4;'>🔘 Pores Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Recommended Products:</strong><br>
                    {', '.join(pores_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Routine:</strong><br>
                    {pores_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>Diet Tips:</strong><br>
                    {pores_rec['diet']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='precautions-box'>
                    <strong style='color: #DC143C;'>Precautions:</strong><br>
                    {pores_rec['precautions']}
                    </div>
                    """, unsafe_allow_html=True)

# TAB 3: ROUTINE TRACKER PAGE
with tab3:
    if not is_profile_complete():
        st.markdown("""
        <div class="locked-tab-message">
        <h2>🔒 Profile Incomplete</h2>
        <p>Please complete your profile first by filling in your <b>Name</b> and <b>Date of Birth</b> in the <b>User Profile</b> tab.</p>
        <p>Once you complete your profile, all other pages will be accessible!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("---")
        st.markdown("<h2 style='text-align: center; color: #FF69B4;'>✅ Skincare Routine Tracker</h2>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align: center; color: #FF69B4;'><b>Year: {st.session_state.selected_year}</b></p>", unsafe_allow_html=True)

        # Date picker
        tracker_date = st.date_input("Select Date", value=datetime.now())
        tracker_date_str = tracker_date.strftime("%Y-%m-%d")

        st.markdown("---")

        # Initialize tracker for this date if not exists
        if tracker_date_str not in st.session_state.routine_tracker:
            st.session_state.routine_tracker[tracker_date_str] = {
                "Morning Routine": False,
                "Evening Routine": False,
                "Weekly Treatment": False,
                "Moisturize": False,
                "Apply Sunscreen": False,
                "Drink Water (8 glasses)": False,
                "Face Massage": False,
                "Sleep (8 hours)": False
            }

        # Display checkboxes
        st.markdown("<h3 style='color: #FF69B4;'>📋 Daily Tasks</h3>", unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)

        tasks = list(st.session_state.routine_tracker[tracker_date_str].keys())

        with col1:
            st.markdown("<strong style='color: #FF69B4;'>🌅 Morning</strong>", unsafe_allow_html=True)
            for task in tasks[:3]:
                st.session_state.routine_tracker[tracker_date_str][task] = st.checkbox(task, value=st.session_state.routine_tracker[tracker_date_str][task], key=f"{tracker_date_str}_{task}")

        with col2:
            st.markdown("<strong style='color: #FF69B4;'>🌙 Evening</strong>", unsafe_allow_html=True)
            for task in tasks[3:6]:
                st.session_state.routine_tracker[tracker_date_str][task] = st.checkbox(task, value=st.session_state.routine_tracker[tracker_date_str][task], key=f"{tracker_date_str}_{task}")

        with col3:
            st.markdown("<strong style='color: #FF69B4;'>📆 Weekly</strong>", unsafe_allow_html=True)
            for task in tasks[6:]:
                st.session_state.routine_tracker[tracker_date_str][task] = st.checkbox(task, value=st.session_state.routine_tracker[tracker_date_str][task], key=f"{tracker_date_str}_{task}")

        # Calculate progress
        completed_tasks = sum(1 for task in st.session_state.routine_tracker[tracker_date_str].values() if task)
        total_tasks = len(st.session_state.routine_tracker[tracker_date_str])
        progress_percentage = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

        st.markdown("---")

        st.markdown(f"""
        <div class='tracker-box'>
        <h3 style='text-align: center; color: #FF69B4;'>Progress: {completed_tasks}/{total_tasks} ✓ ({progress_percentage:.0f}%)</h3>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # PDF Report Generation Function
        def generate_pdf_report(user_name, user_dob, gsr, temp, humidity, skin_type, recommendations, tracker_data, tracker_date, selected_year):
            """Generate a comprehensive PDF report with all analysis including user info and year"""
            
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
            story = []
            
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#FF1493'),
                spaceAfter=10,
                alignment=1  # Center
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#FF69B4'),
                spaceAfter=8,
                spaceBefore=8
            )
            
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.black,
                spaceAfter=6
            )
            
            # Title
            story.append(Paragraph("SKINOVATION", title_style))
            story.append(Paragraph("Personalized Skincare Analysis Report", heading_style))
            story.append(Spacer(1, 0.2*inch))
            
            # User Information
            story.append(Paragraph("👤 USER INFORMATION", heading_style))
            user_age = calculate_age(user_dob) if user_dob else "N/A"
            story.append(Paragraph(f"<b>Name:</b> {user_name if user_name else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Date of Birth:</b> {user_dob.strftime('%B %d, %Y') if user_dob else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Age:</b> {user_age} years", normal_style))
            story.append(Paragraph(f"<b>Tracking Year:</b> {selected_year}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Report Date
            story.append(Paragraph(f"<b>Report Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
            story.append(Paragraph(f"<b>Analysis Date:</b> {tracker_date}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Sensor Analysis
            story.append(Paragraph("📊 SENSOR ANALYSIS", heading_style))
            sensor_data = [
                ["Sensor", "Reading"],
                ["Skin Oil Level (GSR)", f"{gsr}%"],
                ["Temperature", f"{temp}°C"],
                ["Humidity", f"{humidity}%"]
            ]
            sensor_table = Table(sensor_data, colWidths=[2.5*inch, 2.5*inch])
            sensor_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FF69B4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(sensor_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Skin Type
            story.append(Paragraph("🧴 SKIN TYPE ANALYSIS", heading_style))
            story.append(Paragraph(f"<b>Type:</b> {skin_type}", normal_style))
            story.append(Paragraph(f"<b>Description:</b> {recommendations['description']}", normal_style))
            story.append(Spacer(1, 0.15*inch))
            
            # Product Recommendations
            story.append(Paragraph("💡 PRODUCT RECOMMENDATIONS", heading_style))
            story.append(Paragraph(f"<b>Cleanser:</b> {recommendations['cleanser']}", normal_style))
            story.append(Paragraph(f"<b>Moisturizer:</b> {recommendations['moisturizer']}", normal_style))
            story.append(Paragraph(f"<b>Sunscreen:</b> {recommendations['sunscreen']}", normal_style))
            story.append(Spacer(1, 0.15*inch))
            
            # Routine
            story.append(Paragraph("📅 SKINCARE ROUTINE", heading_style))
            story.append(Paragraph(f"<b>Morning:</b> {recommendations['morning']}", normal_style))
            story.append(Paragraph(f"<b>Evening:</b> {recommendations['evening']}", normal_style))
            story.append(Paragraph(f"<b>Weekly:</b> {recommendations['weekly']}", normal_style))
            story.append(Spacer(1, 0.15*inch))
            
            # Tips
            story.append(Paragraph("💡 TIPS & PRECAUTIONS", heading_style))
            story.append(Paragraph(f"<b>Tips:</b> {recommendations['tips']}", normal_style))
            story.append(Paragraph(f"<b>Precautions:</b> {recommendations['precautions']}", normal_style))
            story.append(Spacer(1, 0.15*inch))
            
            # Diet
            story.append(Paragraph("🥗 DIET RECOMMENDATIONS", heading_style))
            story.append(Paragraph(recommendations['diet'], normal_style))
            story.append(Spacer(1, 0.15*inch))
            
            # Routine Tracker Progress
            story.append(Paragraph("✅ ROUTINE TRACKER PROGRESS", heading_style))
            completed = sum(1 for v in tracker_data.values() if v)
            total = len(tracker_data)
            progress = (completed / total * 100) if total > 0 else 0
            story.append(Paragraph(f"<b>Progress:</b> {completed}/{total} tasks completed ({progress:.0f}%)", normal_style))
            
            tracker_items = [[task, "✓" if status else "✗"] for task, status in tracker_data.items()]
            tracker_items.insert(0, ["Task", "Status"])
            tracker_table = Table(tracker_items, colWidths=[3*inch, 2*inch])
            tracker_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FF69B4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(tracker_table)
            story.append(Spacer(1, 0.3*inch))
            
            # Closing message
            story.append(Paragraph("Take care & have a glowing skin! ✨", heading_style))
            story.append(Paragraph("With love from Skinovation 💖", normal_style))
            
            # Build PDF
            doc.build(story)
            pdf_buffer.seek(0)
            return pdf_buffer

        # Generate Report Button
        st.markdown("---")
        if st.button("📄 Generate PDF Report", key="gen_report"):
            # Get current recommendations for PDF
            recommendations = get_skin_recommendations(st.session_state.gsr_value)
            
            pdf_buffer = generate_pdf_report(
                st.session_state.user_name,
                st.session_state.user_dob,
                st.session_state.gsr_value,
                st.session_state.temperature,
                st.session_state.humidity,
                recommendations['type'],
                recommendations,
                st.session_state.routine_tracker[tracker_date_str],
                tracker_date_str,
                st.session_state.selected_year
            )
            
            st.download_button(
                label="📥 Download Report",
                data=pdf_buffer,
                file_name=f"Skinovation_Report_{st.session_state.user_name}_{tracker_date_str}.pdf",
                mime="application/pdf"
            )
            st.success("✅ Report generated successfully!")

# TAB 4: PHOTO GALLERY PAGE
with tab4:
    if not is_profile_complete():
        st.markdown("""
        <div class="locked-tab-message">
        <h2>🔒 Profile Incomplete</h2>
        <p>Please complete your profile first by filling in your <b>Name</b> and <b>Date of Birth</b> in the <b>User Profile</b> tab.</p>
        <p>Once you complete your profile, all other pages will be accessible!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("---")
        st.markdown("<h2 style='text-align: center; color: #FF69B4;'>📸 Before & After Photo Gallery</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #FF69B4;'>Track your skin improvement journey with photos!</p>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Add new photos section
        st.markdown("<h3 style='color: #FF69B4;'>📷 Upload New Photos</h3>", unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("<p style='color: #FF69B4;'><b>Photo Type</b></p>", unsafe_allow_html=True)
            photo_type = st.selectbox("Select Photo Type", ["Before", "After", "Progress"], key="photo_type_select", label_visibility="collapsed")
        
        with col2:
            st.markdown("<p style='color: #FF69B4;'><b>Photo Date</b></p>", unsafe_allow_html=True)
            photo_date = st.date_input("Select Date", value=datetime.now(), key="photo_date_input", label_visibility="collapsed")
        
        st.markdown("<p style='color: #FF69B4;'><b>Upload Photo</b></p>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"], label_visibility="collapsed")
        
        st.markdown("<p style='color: #FF69B4;'><b>Add Notes (Optional)</b></p>", unsafe_allow_html=True)
        photo_notes = st.text_area("Add any notes about this photo", placeholder="e.g., Skin looks clearer today, less oily...", key="photo_notes", label_visibility="collapsed")
        
        if st.button("💾 Save Photo", key="save_photo"):
            if uploaded_file is not None:
                try:
                    # Read and process image
                    image = Image.open(uploaded_file)
                    img_base64 = image_to_base64(image)
                    
                    # Add to gallery
                    photo_entry = {
                        "type": photo_type,
                        "date": photo_date.strftime("%Y-%m-%d"),
                        "notes": photo_notes,
                        "image": img_base64,
                        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    
                    st.session_state.photo_gallery.append(photo_entry)
                    st.success("✅ Photo saved successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error processing image: {e}")
            else:
                st.warning("⚠️ Please upload an image first.")
        
        st.markdown("---")
        
        # Display photos
        if len(st.session_state.photo_gallery) > 0:
            st.markdown("<h3 style='color: #FF69B4;'>📚 Your Photos</h3>", unsafe_allow_html=True)
            
            # Filter options
            col1, col2 = st.columns(2)
            with col1:
                filter_type = st.selectbox("Filter by Type", ["All", "Before", "After", "Progress"], key="filter_type")
            with col2:
                sort_option = st.selectbox("Sort by", ["Newest First", "Oldest First"], key="sort_option")
            
            # Filter photos
            filtered_photos = st.session_state.photo_gallery
            if filter_type != "All":
                filtered_photos = [p for p in filtered_photos if p["type"] == filter_type]
            
            # Sort photos
            if sort_option == "Newest First":
                filtered_photos = sorted(filtered_photos, key=lambda x: x["date"], reverse=True)
            else:
                filtered_photos = sorted(filtered_photos, key=lambda x: x["date"])
            
            # Display timeline
            st.markdown("<div class='timeline-container'>", unsafe_allow_html=True)
            
            for idx, photo in enumerate(filtered_photos):
                photo_image = base64_to_image(photo["image"])
                
                st.markdown(f"""
                <div class='timeline-item'>
                <h4 style='color: #FF1493;'>{photo['type']} Photo</h4>
                <p style='color: #666666;'><b>Date:</b> {photo['date']}</p>
                <p style='color: #666666;'><b>Uploaded:</b> {photo['uploaded_at']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.image(photo_image, caption=f"{photo['type']} - {photo['date']}", use_column_width=True)
                
                if photo["notes"]:
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #000000;'>📝 Notes:</strong><br>
                    <p style='color: #000000;'>{photo['notes']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Delete button
                if st.button(f"🗑️ Delete", key=f"delete_photo_{idx}"):
                    st.session_state.photo_gallery.pop(idx)
                    st.success("✅ Photo deleted!")
                    st.rerun()
                
                st.markdown("---")
            
            st.markdown("</div>", unsafe_allow_html=True)
            
            # Before & After Comparison
            if len([p for p in st.session_state.photo_gallery if p["type"] == "Before"]) > 0 and len([p for p in st.session_state.photo_gallery if p["type"] == "After"]) > 0:
                st.markdown("---")
                st.markdown("<h3 style='color: #FF69B4;'>🎯 Before & After Comparison</h3>", unsafe_allow_html=True)
                
                before_photos = [p for p in st.session_state.photo_gallery if p["type"] == "Before"]
                after_photos = [p for p in st.session_state.photo_gallery if p["type"] == "After"]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("<h4 style='text-align: center; color: #FF69B4;'>BEFORE</h4>", unsafe_allow_html=True)
                    latest_before = sorted(before_photos, key=lambda x: x["date"])[-1]
                    before_img = base64_to_image(latest_before["image"])
                    st.image(before_img, use_column_width=True)
                    st.markdown(f"<p style='text-align: center; color: #666666;'>{latest_before['date']}</p>", unsafe_allow_html=True)
                
                with col2:
                    st.markdown("<h4 style='text-align: center; color: #FF69B4;'>AFTER</h4>", unsafe_allow_html=True)
                    latest_after = sorted(after_photos, key=lambda x: x["date"])[-1]
                    after_img = base64_to_image(latest_after["image"])
                    st.image(after_img, use_column_width=True)
                    st.markdown(f"<p style='text-align: center; color: #666666;'>{latest_after['date']}</p>", unsafe_allow_html=True)
                
                st.markdown("---")
                st.markdown(f"""
                <div class='recommendation-box'>
                <h4 style='color: #FF1493;'>📊 Comparison Summary</h4>
                <p style='color: #000000;'><b>Timeline:</b> From {latest_before['date']} to {latest_after['date']}</p>
                <p style='color: #000000;'><b>Total Photos:</b> {len(st.session_state.photo_gallery)} photos in your gallery</p>
                <p style='color: #000000;'><b>Progress Tracked:</b> {len(before_photos)} Before, {len(after_photos)} After, {len([p for p in st.session_state.photo_gallery if p['type'] == 'Progress'])} Progress photos</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class='recommendation-box'>
            <p style='text-align: center; color: #FF69B4;'>📸 Start your journey! Upload your first photo to begin tracking your skin improvement.</p>
            </div>
            """, unsafe_allow_html=True)
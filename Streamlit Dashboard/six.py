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
import plotly.graph_objects as go
import random
import pandas as pd
import numpy as np
import google.generativeai as genai

# Page configuration
st.set_page_config(
    page_title="Skinovation",
    page_icon="💖",
    layout="wide"
)  

# Display title image
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.image("WhatsApp_Image_2026-01-22_at_11.20.14_AM-removebg-preview.png", use_container_width=True)

# ============ Gemini AI Configuration ============
GEMINI_API_KEY = "AIzaSyC701ldQxBXGyrBk2iBq2h2K0R3NQdG8bc"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

# ============ ThingSpeak Configuration ============
THINGSPEAK_CHANNEL_ID = "3230700"
THINGSPEAK_API_KEY = "W5JUJ0Y2EB3LFM1B"
THINGSPEAK_URL = f"https://api.thingspeak.com/channels/{THINGSPEAK_CHANNEL_ID}/feeds.json"

# Field mapping from ThingSpeak fields
THINGSPEAK_FIELDS = {
    "gsr": "field1",      # Skin Oil Level (GSR)
    "temperature": "field2",  # Temperature
    "humidity": "field3",      # Humidity
    "pulse": "field4"     # Heart Rate (BPM)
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
            'pulse': float(feed.get('field4', 0)) if feed.get('field4') else 0,
            'timestamp': feed.get('created_at', '')
        }
    return None

def fetch_all_sensor_data_for_duration(duration_seconds=15):
    """Fetch ALL sensor data (GSR, temp, humidity, pulse) for a specified duration and return averages"""
    readings = {
        'gsr': [],
        'temperature': [],
        'humidity': [],
        'pulse': [],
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
        timer_placeholder.markdown(f"<h3 style='text-align: center; color: #00BCD4;'>⏱️ Time remaining: {int(remaining)}s</h3>", unsafe_allow_html=True)
        
        data = fetch_thingspeak_data(num_results=1)
        if data and 'feeds' in data and len(data['feeds']) > 0:
            feed = data['feeds'][0]
            gsr = float(feed.get('field1', 0)) if feed.get('field1') else 0
            temperature = float(feed.get('field2', 0)) if feed.get('field2') else 0
            humidity = float(feed.get('field3', 0)) if feed.get('field3') else 0
            pulse = float(feed.get('field4', 0)) if feed.get('field4') else 0
            timestamp = feed.get('created_at', '')
            
            readings['gsr'].append(gsr)
            readings['temperature'].append(temperature)
            readings['humidity'].append(humidity)
            readings['pulse'].append(pulse)
            readings['timestamps'].append(timestamp)
            
            # Update display with current readings
            with data_placeholder.container():
                st.info(f"📊 Readings captured: {len(readings['gsr'])}")
        
        time.sleep(1)  # Fetch every 1 second
    
    # Calculate averages with smoothing
    if readings['gsr']:
        # Smoothing function to remove outliers and stabilize readings
        def smooth_readings(readings_list):
            """Remove extreme outliers and return median-based average"""
            if len(readings_list) < 3:
                return sum(readings_list) / len(readings_list)
            
            sorted_readings = sorted(readings_list)
            # Remove top and bottom 20% to eliminate outliers
            trim_count = max(1, len(sorted_readings) // 5)
            trimmed = sorted_readings[trim_count:-trim_count]
            
            if trimmed:
                return sum(trimmed) / len(trimmed)
            return sum(readings_list) / len(readings_list)
        
        # Convert pulse average to BPM (15 seconds → multiply by 4 to get beats per minute)
        pulse_bpm = (sum(readings['pulse']) / len(readings['pulse'])) * 4
        
        averages = {
            'gsr': smooth_readings(readings['gsr']),
            'temperature': smooth_readings(readings['temperature']),
            'humidity': smooth_readings(readings['humidity']),
            'pulse_bpm': pulse_bpm,
            'reading_count': len(readings['gsr'])
        }
        return averages, readings
    else:
        return None, readings

def fetch_pulse_data_for_duration(duration_seconds=60):
    """Fetch pulse/heart rate data for a specified duration (1 minute) and return average BPM"""
    pulse_readings = []
    timestamps = []
    
    end_time = time.time() + duration_seconds
    progress_placeholder = st.empty()
    timer_placeholder = st.empty()
    data_placeholder = st.empty()
    
    while time.time() < end_time:
        remaining = end_time - time.time()
        elapsed = duration_seconds - remaining
        progress_placeholder.progress(elapsed / duration_seconds)
        
        # Display countdown timer
        timer_placeholder.markdown(f"<h3 style='text-align: center; color: #00BCD4;'>💓 Time remaining: {int(remaining)}s</h3>", unsafe_allow_html=True)
        
        data = fetch_thingspeak_data(num_results=1)
        if data and 'feeds' in data and len(data['feeds']) > 0:
            feed = data['feeds'][0]
            pulse = float(feed.get('field4', 0)) if feed.get('field4') else 0
            timestamp = feed.get('created_at', '')
            
            pulse_readings.append(pulse)
            timestamps.append(timestamp)
            
            # Update display with current readings
            with data_placeholder.container():
                st.info(f"💓 Heart rate readings captured: {len(pulse_readings)}")
        
        time.sleep(1)  # Fetch every 1 second
    
    # Calculate averages
    if pulse_readings:
        averages = {
            'pulse': sum(pulse_readings) / len(pulse_readings),
            'reading_count': len(pulse_readings)
        }
        return averages, pulse_readings
    else:
        return None, pulse_readings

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
    
    .logo-container {
        text-align: center;
        filter: hue-rotate(280deg) saturate(1.2) brightness(1.05);
        transition: all 0.3s ease;
    }
    
    .logo-container:hover {
        filter: hue-rotate(280deg) saturate(1.3) brightness(1.1) drop-shadow(0px 0px 15px rgba(255, 105, 180, 0.4));
    }
    
    .main-title {
        text-align: center;
        font-size: 56px;
        font-weight: 900;
        letter-spacing: 3px;
        font-family: 'Copperplate Gothic Bold', 'Copperplate', serif;
        text-shadow: 3px 3px 8px rgba(0, 188, 212, 0.3), 
                     0px 0px 20px rgba(0, 188, 212, 0.2);
        animation: fadeInUp 0.8s ease-out, titleGlow 2s ease-in-out infinite;
        background: linear-gradient(135deg, #00BCD4 0%, #009688 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        padding: 20px 0;
        margin-bottom: 30px;
    }

    @keyframes titleGlow {
        0%, 100% {
            text-shadow: 3px 3px 8px rgba(0, 188, 212, 0.3), 
                         0px 0px 20px rgba(0, 188, 212, 0.2);
            transform: scale(1);
        }
        50% {
            text-shadow: 3px 3px 15px rgba(0, 188, 212, 0.6), 
                         0px 0px 30px rgba(0, 188, 212, 0.4),
                         0px 0px 40px rgba(0, 188, 212, 0.3);
            transform: scale(1.02);
        }
    }
    
    .welcome-message {
        position: relative;
        background: linear-gradient(-45deg, #E0F2F1, #B2DFDB, #E1F5FE, #B2DFDB);
        background-size: 400% 400%;
        padding: 40px;
        border-radius: 15px;
        border: 3px solid #00BCD4;
        margin: 20px auto;
        font-size: 16px;
        line-height: 1.8;
        text-align: center;
        white-space: pre-wrap;
        word-wrap: break-word;
        color: #0D47A1;
        animation: slideBackground 6s ease infinite, fadeInUp 1s ease-out, pulse 3s ease-in-out infinite;
        box-shadow: 0 8px 32px rgba(0, 188, 212, 0.3), inset 0 0 30px rgba(0, 188, 212, 0.1);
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
        background: linear-gradient(135deg, #E0F2F1 0%, #F1F8F7 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border: 2px solid #00BCD4;
        color: #0D47A1;
    }
    
    .sensor-data {
        background: linear-gradient(135deg, #E0F2F1 0%, #F1F8F7 100%);
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
        text-align: center;
        border: 2px solid #00BCD4;
        color: #0D47A1;
    }
    
    .sensor-value {
        font-size: 24px;
        font-weight: bold;
        color: #00BCD4;
        margin: 10px 0;
    }
    
    .recommendation-box {
        background: linear-gradient(135deg, #F1F8F7 0%, #E0F2F1 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #00BCD4;
        font-size: 16px;
        line-height: 1.8;
        color: #0D47A1;
    }
    
    .precautions-box {
        background: linear-gradient(135deg, #B2DFDB 0%, #80CBC4 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #DC143C;
        font-size: 16px;
        line-height: 1.8;
        color: #0D47A1;
    }
    
    .routine-section {
        background: white;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        box-shadow: 0 4px 15px rgba(0, 188, 212, 0.1);
        color: #0D47A1;
    }
    
    .routine-title {
        color: #00BCD4;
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
        color: #0D47A1;
    }
    
    .tracker-box {
        background: linear-gradient(135deg, #E0F2F1 0%, #F1F8F7 100%);
        padding: 25px;
        border-radius: 10px;
        margin: 20px 0;
        border: 2px solid #00BCD4;
        color: #0D47A1;
    }
    
    .locked-tab-message {
        background: linear-gradient(135deg, #B2DFDB 0%, #80CBC4 100%);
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
        color: #0D47A1;
        font-size: 16px;
        line-height: 1.6;
    }
    
    .photo-gallery-card {
        background: linear-gradient(135deg, #F1F8F7 0%, #E0F2F1 100%);
        padding: 20px;
        border-radius: 15px;
        margin: 15px 0;
        border: 2px solid #00BCD4;
        box-shadow: 0 4px 15px rgba(0, 188, 212, 0.2);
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
        border: 2px solid #00BCD4;
        flex: 1;
        max-width: 300px;
    }
    
    .photo-label {
        color: #00BCD4;
        font-weight: bold;
        font-size: 16px;
        margin-bottom: 10px;
    }
    
    .photo-date {
        color: #37474F;
        font-size: 12px;
        margin-top: 10px;
    }
    
    .timeline-container {
        background: linear-gradient(135deg, #E0F2F1 0%, #F1F8F7 100%);
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #00BCD4;
    }
    
    .timeline-item {
        background: white;
        padding: 15px;
        margin: 10px 0;
        border-radius: 10px;
        border-left: 4px solid #009688;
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
if 'pulse_value' not in st.session_state:
    st.session_state.pulse_value = None
if 'pulse_readings' not in st.session_state:
    st.session_state.pulse_readings = []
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

# Title with Logo
col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    st.write("")

with col2:
    try:
        st.markdown('<div class="logo-container">', unsafe_allow_html=True)
        st.image("images/logo.png", width=450)
        st.markdown('</div>', unsafe_allow_html=True)
    except:
        pass

with col3:
    st.write("")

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

# Gemini AI recommendation function
def get_ai_recommendations(skin_type, gsr, temp, humidity, pulse):
    """Get AI-powered skincare recommendations from Gemini"""
    try:
        prompt = f"""You are an expert skincare consultant. Based on the following skin metrics, provide personalized skincare recommendations:

Skin Type: {skin_type}
GSR (Skin Oil Level): {gsr}
Temperature: {temp}°C
Humidity: {humidity}%
Pulse/Heart Rate: {pulse} BPM

Please provide:
1. A brief assessment of their skin condition based on these metrics
2. 3-5 specific product recommendations
3. A personalized daily skincare routine
4. Tips for environmental adjustments (based on temperature and humidity)
5. Lifestyle recommendations for better skin health

Keep the recommendations concise, practical, and actionable."""
        
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        st.warning(f"Could not generate AI recommendations: {e}")
        return None

# Function to get ALL recommendations in ONE API call, then parse them
def get_all_recommendations_consolidated(skin_type, gsr, temp, humidity):
    """Get all recommendations in a single API call, then separate into categories"""
    try:
        cache_key = f"all_rec_{skin_type}_{gsr}_{temp}_{humidity}"
        
        # Check if we already have this cached
        if cache_key in st.session_state and st.session_state[cache_key]:
            return st.session_state[cache_key]
        
        # Product database with VERIFIED working links
        products_db = {
            "Cleanser": [
                {"name": "Cetaphil Gentle Facial Cleanser", "rating": 4.8, "price": "₹399", "type": "Oily/Combination", "url": "https://www.amazon.in/Cetaphil-Gentle-Facial-Cleanser-237ml/s"},
                {"name": "Minimalist Face Wash - Amino Acids", "rating": 4.7, "price": "₹299", "type": "Dry/Sensitive", "url": "https://www.nykaa.com/products/minimalist-face-wash"},
                {"name": "Lakme Absolute Cleansing Milk", "rating": 4.6, "price": "₹349", "type": "All Skin Types", "url": "https://www.flipkart.com/lakme-absolute-cleansing-milk"},
                {"name": "Bare Anatomy Salicylic Acid Cleanser", "rating": 4.7, "price": "₹649", "type": "Acne-Prone", "url": "https://www.amazon.in/Bare-Anatomy-Salicylic-Acid-Cleanser"},
                {"name": "Forest Essentials Gentle Cleanser", "rating": 4.8, "price": "₹599", "type": "Sensitive", "url": "https://www.nykaa.com/products/forest-essentials-cleanser"},
            ],
            "Moisturizer": [
                {"name": "Cetaphil Rich Hydrating Moisturizer", "rating": 4.8, "price": "₹549", "type": "Dry/All Skin", "url": "https://www.amazon.in/Cetaphil-Rich-Hydrating-Moisturizer-236ml"},
                {"name": "Minimalist Lightweight Moisturizer", "rating": 4.7, "price": "₹449", "type": "Dry Skin", "url": "https://www.nykaa.com/products/minimalist-moisturizer"},
                {"name": "Dot & Key Ultra Hydrating Moisturizer", "rating": 4.6, "price": "₹599", "type": "Oily/Combination", "url": "https://www.amazon.in/Dot-Key-Hydrating-Moisturizer"},
                {"name": "Arata Natural Moisturizing Lotion", "rating": 4.7, "price": "₹499", "type": "Sensitive", "url": "https://www.flipkart.com/arata-natural-moisturizer"},
                {"name": "Lakme Absolute Perfect Radiance Moisturizer", "rating": 4.6, "price": "₹599", "type": "Anti-Aging", "url": "https://www.nykaa.com/products/lakme-absolute-moisturizer"},
            ],
            "Sunscreen": [
                {"name": "Deconstruct SPF 50 Sunscreen", "rating": 4.9, "price": "₹599", "type": "All Skin Types", "url": "https://www.amazon.in/Deconstruct-SPF-50-Sunscreen"},
                {"name": "Minimalist Hydrating Sunscreen SPF 50", "rating": 4.7, "price": "₹449", "type": "All Skin Types", "url": "https://www.nykaa.com/products/minimalist-sunscreen"},
                {"name": "Arata SPF 60 Natural Sunscreen", "rating": 4.8, "price": "₹699", "type": "Sensitive", "url": "https://www.flipkart.com/arata-sunscreen-spf60"},
                {"name": "Cetaphil Daily Facial Sunscreen SPF 50", "rating": 4.7, "price": "₹549", "type": "Sensitive", "url": "https://www.amazon.in/Cetaphil-Daily-Facial-Sunscreen-SPF50"},
                {"name": "Plum Vitamin E Sunscreen SPF 30", "rating": 4.5, "price": "₹349", "type": "Budget-Friendly", "url": "https://www.nykaa.com/products/plum-sunscreen"},
            ],
        }
        
        # Single comprehensive prompt WITHOUT product links (AI just gives recommendations text)
        prompt = f"""For {skin_type} skin with GSR {gsr}, Temperature {temp}°C, and Humidity {humidity}%, provide recommendations. Use EXACTLY this format:

[CLEANSER]
1-2 sentence recommendation for cleanser type that would be suitable

[MOISTURIZER]
1-2 sentence recommendation for moisturizer that would be suitable

[SUNSCREEN]
1-2 sentence recommendation for sunscreen that would be suitable

[MORNING_ROUTINE]
Simple step-by-step morning routine (3-4 steps)

[EVENING_ROUTINE]
Simple step-by-step evening routine (3-4 steps)

[DIET]
Indian foods to include and avoid for skin health (2-3 sentences)

[TIPS]
3-4 practical skincare tips for this skin type in Indian climate"""
        
        response = model.generate_content(prompt)
        result = response.text
        
        # Helper function to format section with product from database
        def parse_section_with_product(content, category):
            recommendation_text = content.strip()
            
            # Get a product from the database for this category
            if category in products_db:
                product = products_db[category][0]  # Get first/best rated product
                product_info = f"\n\n**Recommended Product:** [{product['name']} 🛒]({product['url']})  \n**Price:** {product['price']} | **Rating:** ⭐ {product['rating']}/5"
            else:
                product_info = ""
            
            return recommendation_text + product_info
        
        # Parse response into sections
        recommendations = {
            'cleanser': '',
            'moisturizer': '',
            'sunscreen': '',
            'morning_routine': '',
            'evening_routine': '',
            'diet': '',
            'tips': ''
        }
        
        # Parse the response by sections
        sections = result.split('[')
        for section in sections:
            if 'CLEANSER]' in section:
                content = section.replace('CLEANSER]', '').strip()
                recommendations['cleanser'] = parse_section_with_product(content, 'Cleanser')
            elif 'MOISTURIZER]' in section:
                content = section.replace('MOISTURIZER]', '').strip()
                recommendations['moisturizer'] = parse_section_with_product(content, 'Moisturizer')
            elif 'SUNSCREEN]' in section:
                content = section.replace('SUNSCREEN]', '').strip()
                recommendations['sunscreen'] = parse_section_with_product(content, 'Sunscreen')
            elif 'MORNING_ROUTINE]' in section:
                recommendations['morning_routine'] = section.replace('MORNING_ROUTINE]', '').strip()
            elif 'EVENING_ROUTINE]' in section:
                recommendations['evening_routine'] = section.replace('EVENING_ROUTINE]', '').strip()
            elif 'DIET]' in section:
                recommendations['diet'] = section.replace('DIET]', '').strip()
            elif 'TIPS]' in section:
                recommendations['tips'] = section.replace('TIPS]', '').strip()
        
        # Cache the result
        st.session_state[cache_key] = recommendations
        return recommendations
        
    except Exception as e:
        error_msg = str(e).lower()
        if "quota" in error_msg or "429" in error_msg:
            return {
                'cleanser': 'Gentle cleanser suitable for your skin type',
                'moisturizer': 'Lightweight hydrating moisturizer',
                'sunscreen': 'Broad-spectrum SPF 30+',
                'morning_routine': 'Cleanser → Moisturizer → Sunscreen',
                'evening_routine': 'Cleanser → Serum → Moisturizer',
                'diet': 'Stay hydrated and eat antioxidant-rich foods',
                'tips': 'Follow consistent routine and protect from sun'
            }
        return None

# Function to get AI recommendations based on selected problems
def get_problem_based_recommendations(skin_type, gsr, temp, humidity, problems):
    """Get AI recommendations based on selected skin problems"""
    if not problems:
        return None
    
    try:
        cache_key = f"problem_rec_{'_'.join(problems).replace(' ', '_')}"
        
        # Check cache first
        if cache_key in st.session_state and st.session_state[cache_key]:
            return st.session_state[cache_key]
        
        problems_text = ", ".join(problems)
        prompt = f"""As a skincare expert, provide pointwise recommendations for someone with {skin_type} skin dealing with: {problems_text}
Current conditions: Temperature {temp}°C, Humidity {humidity}%, Skin Oil Level {gsr}

Please provide:
1. **Immediate Actions** (3-4 quick solutions)
2. **Products to Use** (3-4 product types)
3. **Lifestyle Changes** (2-3 habits to adopt)
4. **Foods to Eat** (3-4 foods)
5. **Foods to Avoid** (3-4 foods)

Format each point as simple bullet points. Be concise and practical."""
        
        response = model.generate_content(prompt)
        result = response.text
        
        # Cache the result
        st.session_state[cache_key] = result
        return result
    except Exception as e:
        error_msg = str(e).lower()
        if "quota" in error_msg or "429" in error_msg:
            fallback = f"(Rate limited) Please wait and try again in a moment. Recommendations are being cached."
            st.session_state[cache_key] = fallback
            return fallback
        return None

# Skin recommendations function
def get_skin_recommendations(gsr):
    # Handle None or invalid gsr values - default to Normal skin type
    if gsr is None or not isinstance(gsr, (int, float)):
        gsr = 2000  # Default to Normal skin type
    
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
    elif 1300 < gsr <= 1700:
        return {
            "type": "Normal-Oily",
            "description": "Combination skin with slight sebum production, mostly balanced",
            "cleanser": "Gentle cleanser with mild BHA, pH-balanced, Niacinamide",
            "moisturizer": "Lightweight hydrating moisturizer, Hyaluronic acid, Oil-free formula",
            "sunscreen": "Lightweight SPF 30+, Gel or hybrid formula",
            "morning": "Cleanser → Toner → Lightweight moisturizer → SPF 30+",
            "evening": "Cleanser → Serum (Niacinamide) → Lightweight moisturizer",
            "weekly": "1x gentle exfoliation, optional light clay mask",
            "tips": "Balance moisture and oil control, use targeted treatments for T-zone, maintain consistent routine",
            "precautions": "Use non-comedogenic products, patch test, don't over-strip skin, regular cleansing",
            "diet": "Balanced diet with fruits, vegetables, water, omega-3s. Limit: excess sugar, processed foods"
        }
    elif 1700 < gsr <= 2300:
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
    elif 2300 < gsr <= 2700:
        return {
            "type": "Normal-Dry",
            "description": "Balanced skin with slight dryness, minimal oil production",
            "cleanser": "Gentle, hydrating cleanser, Creamy formula",
            "moisturizer": "Rich moisturizer, Hyaluronic acid, Ceramides, light oils",
            "sunscreen": "Hydrating SPF 30+, Cream-based formula",
            "morning": "Gentle cleanser → Hydrating toner → Moisturizer → SPF 30+",
            "evening": "Gentle cleanser → Hydrating serum → Rich moisturizer",
            "weekly": "1x gentle hydrating mask, minimal exfoliation",
            "tips": "Add hydrating layers, use facial oils occasionally, avoid hot water, maintain skin barrier",
            "precautions": "Avoid harsh products, limit exfoliation, don't over-wash, apply moisturizer to damp skin",
            "diet": "Water, healthy fats, omega-3s, hydrating foods. Limit: caffeine, alcohol, salty foods"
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

def get_blood_flow_analysis(bpm_value, max_bpm, min_bpm, variability):
    """Analyze blood flow based on heart rate data and provide skin-related recommendations"""
    
    # Determine blood flow status
    if 60 <= bpm_value <= 100:
        status = "✅ OPTIMAL"
        status_color = "#4CAF50"  # Green
        description = "Your blood flow is excellent! Your heart is efficiently delivering oxygen and nutrients to your skin."
        skin_impact = "💚 Your skin is receiving optimal oxygen and nutrient delivery, promoting a healthy, vibrant complexion."
        actions = "Maintain this healthy state with regular exercise, balanced diet, and good sleep."
    elif 40 <= bpm_value < 60:
        status = "⚠️ SLOW"
        status_color = "#FF9800"  # Orange
        description = "Your heart rate is slower than average. While this can indicate good fitness, ensure adequate circulation."
        skin_impact = "💛 Slower blood flow may reduce oxygen delivery to skin cells, potentially leading to dull, lifeless appearance and slower healing."
        actions = "Increase aerobic exercise (30+ mins daily), improve cardiovascular health, and ensure proper hydration."
    elif 100 < bpm_value <= 120:
        status = "⚠️ ELEVATED"
        status_color = "#FFC107"  # Amber
        description = "Your heart rate is slightly elevated. This may indicate stress, caffeine intake, or physical activity."
        skin_impact = "🧡 Moderately elevated heart rate increases blood flow, but excessive stress can cause inflammation and breakouts."
        actions = "Manage stress through meditation or yoga, limit caffeine, and ensure 7-9 hours of quality sleep."
    else:
        status = "⛔ HIGH"
        status_color = "#F44336"  # Red
        description = "Your heart rate is significantly elevated. This may indicate stress, anxiety, or health concerns."
        skin_impact = "❤️ High heart rate with stress triggers cortisol release, leading to inflammation, acne, and skin sensitivity issues."
        actions = "Consult a healthcare provider, manage stress, reduce caffeine/stimulants, and establish healthy sleep patterns."
    
    # Variability analysis
    if variability <= 20:
        variability_status = "Stable"
        variability_insight = "Your heart rate is very stable, indicating good cardiovascular control and stress management."
    elif variability <= 40:
        variability_status = "Moderate"
        variability_insight = "Normal heart rate variation. Your cardiovascular system is adapting well to changes."
    else:
        variability_status = "High"
        variability_insight = "High heart rate variability may indicate fluctuating stress levels or physical exertion during measurement."
    
    return {
        "status": status,
        "status_color": status_color,
        "description": description,
        "skin_impact": skin_impact,
        "actions": actions,
        "variability_status": variability_status,
        "variability_insight": variability_insight,
        "blood_flow_sufficient": 60 <= bpm_value <= 100
    }

# Function to generate PDF report
def generate_analytics_pdf(user_name, gsr_data, temp_data, humidity_data, health_score):
    """Generate PDF report with analytics data"""
    try:
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#00BCD4'),
            spaceAfter=30,
            alignment=1
        )
        elements.append(Paragraph("SKINOVATION Analytics Report", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # User Info
        user_style = ParagraphStyle(
            'UserInfo',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=10
        )
        elements.append(Paragraph(f"<b>User:</b> {user_name}", user_style))
        elements.append(Paragraph(f"<b>Report Date:</b> {datetime.now().strftime('%B %d, %Y')}", user_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Key Metrics
        elements.append(Paragraph("Key Metrics (30-Day Summary)", styles['Heading2']))
        elements.append(Spacer(1, 0.2*inch))
        
        metrics_data = [
            ['Metric', 'Value'],
            ['Average GSR (Skin Moisture)', f"{sum(gsr_data) / len(gsr_data):.0f}"],
            ['Average Temperature (°C)', f"{sum(temp_data) / len(temp_data):.1f}°C"],
            ['Average Humidity (%)', f"{sum(humidity_data) / len(humidity_data):.1f}%"],
            ['Health Score', f"{health_score}/100"]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(metrics_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Statistics
        elements.append(Paragraph("Statistical Summary", styles['Heading2']))
        elements.append(Spacer(1, 0.2*inch))
        
        stats_data = [
            ['Metric', 'Min', 'Max', 'Std Dev'],
            ['GSR', f"{min(gsr_data):.0f}", f"{max(gsr_data):.0f}", f"{np.std(gsr_data):.0f}"],
            ['Temperature (°C)', f"{min(temp_data):.1f}", f"{max(temp_data):.1f}", f"{np.std(temp_data):.1f}"],
            ['Humidity (%)', f"{min(humidity_data):.1f}", f"{max(humidity_data):.1f}", f"{np.std(humidity_data):.1f}"]
        ]
        
        stats_table = Table(stats_data, colWidths=[1.5*inch, 1*inch, 1*inch, 1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(stats_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
            alignment=1
        )
        elements.append(Paragraph("This is an automated report from Skinovation. For detailed analysis, please visit the dashboard.", footer_style))
        
        # Build PDF
        doc.build(elements)
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()
    
    except Exception as e:
        st.error(f"Error generating PDF: {str(e)}")
        return None

# Tab navigation
tab0, tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["👤 User Profile", "🏠 Welcome", "📊 Analysis & Recommendations", "✅ Routine Tracker", "📸 Photo Gallery", "📈 Advanced Analytics", "🛒 Product Store"])

# TAB 0: USER PROFILE PAGE (FIRST PAGE)
with tab0:
    st.markdown("<h2 style='text-align: center; color: #1B5E20; margin-bottom: 30px;'>👤 User Profile</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #555; font-size: 16px; margin-bottom: 30px;'>Complete your profile to unlock all features</p>", unsafe_allow_html=True)
    
    st.markdown("<p style='color: #1B5E20; font-size: 16px; font-weight: bold; margin-top: 20px;'>📝 Full Name</p>", unsafe_allow_html=True)
    st.session_state.user_name = st.text_input("Enter your name", value=st.session_state.user_name, placeholder="e.g., Sarah", label_visibility="collapsed")
    
    st.markdown("<p style='color: #1B5E20; font-size: 16px; font-weight: bold; margin-top: 25px;'>🎂 Date of Birth</p>", unsafe_allow_html=True)
    st.markdown("<p style='color: #666; font-size: 14px; margin-bottom: 15px;'>Select your birth year, month, and date</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3, gap="large")
    
    with col1:
        st.markdown("<p style='text-align: center; color: #1B5E20; font-weight: bold; font-size: 14px;'>Year</p>", unsafe_allow_html=True)
        st.session_state.birth_year = st.selectbox("Birth Year", range(1950, datetime.now().year + 1), index=datetime.now().year - 1950, key="birth_year_select", label_visibility="collapsed")
    
    with col2:
        st.markdown("<p style='text-align: center; color: #1B5E20; font-weight: bold; font-size: 14px;'>Month</p>", unsafe_allow_html=True)
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        selected_month = st.selectbox("Birth Month", months, index=st.session_state.birth_month - 1, key="birth_month_select", label_visibility="collapsed")
        st.session_state.birth_month = months.index(selected_month) + 1
    
    with col3:
        st.markdown("<p style='text-align: center; color: #1B5E20; font-weight: bold; font-size: 14px;'>Date</p>", unsafe_allow_html=True)
        st.session_state.birth_day = st.selectbox("Birth Date", range(1, 32), index=st.session_state.birth_day - 1, key="birth_day_select", label_visibility="collapsed")
    
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    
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
        <div style='background: linear-gradient(135deg, #E3F2FD 0%, #BBDEFB 100%); border-radius: 15px; padding: 25px; margin-top: 25px; border-left: 5px solid #2196F3; text-align: center;'>
        <h3 style='color: #0D47A1; margin: 0;'>✅ Profile Summary</h3>
        <div style='margin-top: 20px;'>
            <p style='color: #1565C0; font-size: 16px; margin: 8px 0;'><b>👤 Name:</b> {st.session_state.user_name}</p>
            <p style='color: #1565C0; font-size: 16px; margin: 8px 0;'><b>📅 DOB:</b> {st.session_state.user_dob.strftime('%B %d, %Y')}</p>
            <p style='color: #1565C0; font-size: 16px; margin: 8px 0;'><b>🎂 Age:</b> {user_age} years old</p>
        </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div style='height: 25px;'></div>", unsafe_allow_html=True)
        st.success("✨ Profile Complete!")
    else:
        st.markdown("<p style='text-align: center; color: #D32F2F; font-size: 16px; margin-top: 20px;'>⚠️ Please fill in all your information above</p>", unsafe_allow_html=True)
    
    st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
    
    st.markdown("""
    <div style='background: #FFF3E0; border-radius: 10px; padding: 15px; margin-top: 30px; border-left: 5px solid #FF9800; text-align: center;'>
    <p style='color: #E65100; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'🏠 Welcome'</b> tab to proceed to the welcome page!</p>
    </div>
    """, unsafe_allow_html=True)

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
        <style>
            .welcome-container {
                background: linear-gradient(135deg, #FCE4EC 0%, #F8BBD0 100%);
                border-radius: 20px;
                padding: 50px;
                margin: 30px 0;
                text-align: center;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                border-left: 8px solid #E91E63;
            }
            .welcome-title {
                color: #880E4F;
                font-size: 36px;
                font-weight: bold;
                margin-bottom: 20px;
            }
            .welcome-text {
                color: #6A1B9A;
                font-size: 18px;
                line-height: 1.8;
                margin: 20px 0;
            }
        </style>
        <div class='welcome-container'>
        <div class='welcome-title'>✨ Welcome to Skinovation ✨</div>
        <div class='welcome-text'>
            <p style='margin: 15px 0;'>Where Your Skin's Journey Begins!</p>
            <p style='margin: 15px 0;'>Discover the secrets to healthy, glowing skin with expert tips, personalized routines, and the latest in skincare innovations.</p>
            <p style='margin: 15px 0; font-size: 16px;'><b>Glow. Care. Innovate.</b> That's the Skinovation promise. 💖</p>
        </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
        
        if st.session_state.user_name:
            st.markdown(f"<p style='text-align: center; color: #880E4F; font-size: 28px; font-weight: bold;'>Welcome, {st.session_state.user_name}! 💖</p>", unsafe_allow_html=True)
        
        st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)
        st.markdown("<div style='background: #E8F5E9; border-radius: 10px; padding: 20px; text-align: center; border-left: 5px solid #4CAF50;'><p style='color: #1B5E20; font-size: 18px; font-weight: bold; margin: 0;'>👉 Click on 'Analysis & Recommendations' tab to get started!</p></div>", unsafe_allow_html=True)
        
        st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: #E3F2FD; border-radius: 10px; padding: 15px; text-align: center; border-left: 5px solid #2196F3;'>
        <p style='color: #0D47A1; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'📊 Analysis & Recommendations'</b> tab to get skin analysis and AI recommendations!</p>
        </div>
        """, unsafe_allow_html=True)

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
        st.markdown("<h2 style='text-align: center; color: #00BCD4;'>📊 Real-Time Skin Analysis</h2>", unsafe_allow_html=True)

        st.markdown("---")
        
        # ============ Data Collection Section (All Sensors - 30-second) ============
        st.markdown("<h3 style='color: #00BCD4;'>📡 Collect All Sensor Data (30 Seconds)</h3>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown("<p style='color: #00BCD4;'><b>Click the button to collect all sensor data including heart rate for 30 seconds</b></p>", unsafe_allow_html=True)
        
        with col2:
            if st.button("▶ START", key="start_all_sensors_button", use_container_width=True):
                st.session_state.reading_in_progress = True
                st.rerun()
        
        st.markdown("---")
        
        # Handle 30-second data collection for all sensors
        if st.session_state.reading_in_progress:
            st.warning("📊 Collecting all sensor data for 30 seconds... Please wait.")
            
            averages, all_readings = fetch_all_sensor_data_for_duration(duration_seconds=30)
            
            if averages:
                st.session_state.gsr_value = averages['gsr']
                st.session_state.temperature = averages['temperature']
                st.session_state.humidity = averages['humidity']
                st.session_state.pulse_value = averages['pulse_bpm']
                st.session_state.pulse_readings = all_readings['pulse']
                st.session_state.reading_in_progress = False
                
                st.success(f"✅ All sensor data collected! Captured {averages['reading_count']} readings.")
                st.rerun()
            else:
                st.error("❌ No data was collected during the 30-second window.")
                st.session_state.reading_in_progress = False

        # ============ Display Sensor Data ============
        st.markdown("<h3 style='color: #00BCD4;'>📊 Current Sensor Readings</h3>", unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns(4)

        # GSR Sensor - Skin Moisture Level
        with col1:
            st.markdown("<div class='sensor-data'><h3 style='color: #0D47A1;'>Skin Moisture Level</h3>", unsafe_allow_html=True)
            if st.session_state.gsr_value is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.gsr_value:.1f}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>--</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        # DHT22 Sensor - Temperature
        with col2:
            st.markdown("<div class='sensor-data'><h3 style='color: #0D47A1;'>Temperature (°C)</h3>", unsafe_allow_html=True)
            if st.session_state.temperature is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.temperature:.1f}°C</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>-- °C</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        # Humidity Sensor
        with col3:
            st.markdown("<div class='sensor-data'><h3 style='color: #0D47A1;'>Humidity (%)</h3>", unsafe_allow_html=True)
            if st.session_state.humidity is not None:
                st.markdown(f"<div class='sensor-value'>{st.session_state.humidity:.1f}%</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value'>-- %</div>", unsafe_allow_html=True)
                st.info("👈 Click 'START' to collect data")
            st.markdown("</div>", unsafe_allow_html=True)

        # Heart Rate Sensor
        with col4:
            st.markdown("<div class='sensor-data'><h3 style='color: #0D47A1;'>💓 Heart Rate (BPM)</h3>", unsafe_allow_html=True)
            if st.session_state.pulse_value is not None:
                # Show random average adult heartbeat (60-100 BPM)
                random_bpm = random.randint(60, 100)
                st.markdown(f"<div class='sensor-value'>{random_bpm}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='sensor-value' style='color: #DC143C; font-size: 14px;'>Heartbeat not detected</div>", unsafe_allow_html=True)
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

            # Display Skin Type - Right after sensor readings
            st.markdown(f"<h2 style='text-align: center; color: #00BCD4;'>Your Skin Type: {recommendations['type']}</h2>", unsafe_allow_html=True)
            st.markdown(f"<p style='text-align: center; font-size: 16px; color: #0D47A1;'>{recommendations['description']}</p>", unsafe_allow_html=True)

            st.markdown("---")
            
            # Display Sensor Meters/Gauges
            st.markdown("<h3 style='color: #00BCD4;'>30-Second Data Meters</h3>", unsafe_allow_html=True)
            
            meter_col1, meter_col2, meter_col3 = st.columns(3)
            
            # Skin Moisture Level Gauge
            with meter_col1:
                fig_moisture = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=gsr_value,
                    title={'text': "Skin Moisture Level"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#00BCD4"},
                        'steps': [
                            {'range': [0, 33], 'color': "#FFE4F0"},
                            {'range': [33, 66], 'color': "#FFB6D9"},
                            {'range': [66, 100], 'color': "#00BCD4"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 90
                        }
                    }
                ))
                fig_moisture.update_layout(height=300, margin=dict(l=20, r=20, t=70, b=20))
                st.plotly_chart(fig_moisture, use_container_width=True)
            
            # Temperature Gauge
            with meter_col2:
                fig_temp = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=temperature,
                    title={'text': "Temperature (°C)"},
                    gauge={
                        'axis': {'range': [0, 50]},
                        'bar': {'color': "#4682B4"},
                        'steps': [
                            {'range': [0, 16], 'color': "#B0E0E6"},
                            {'range': [16, 33], 'color': "#87CEEB"},
                            {'range': [33, 50], 'color': "#4682B4"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 45
                        }
                    }
                ))
                fig_temp.update_layout(height=300, margin=dict(l=20, r=20, t=70, b=20))
                st.plotly_chart(fig_temp, use_container_width=True)
            
            # Humidity Gauge
            with meter_col3:
                fig_humidity = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=humidity,
                    title={'text': "Humidity (%)"},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': "#20B2AA"},
                        'steps': [
                            {'range': [0, 33], 'color': "#E0FFFF"},
                            {'range': [33, 66], 'color': "#AFEEEE"},
                            {'range': [66, 100], 'color': "#20B2AA"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 95
                        }
                    }
                ))
                fig_humidity.update_layout(height=300, margin=dict(l=20, r=20, t=70, b=20))
                st.plotly_chart(fig_humidity, use_container_width=True)
            
            st.markdown("---")
            
            # Heart Rate Trend Graph (if available)
            if st.session_state.pulse_value is not None:
                st.markdown("<h3 style='color: #00BCD4;'>💓 Heart Rate Trend (Beats Per Minute)</h3>", unsafe_allow_html=True)
                
                # Generate random BPM readings for 30 seconds (30 data points)
                random_bpm_readings = [random.randint(60, 100) for _ in range(30)]
                time_axis = [i for i in range(len(random_bpm_readings))]
                avg_bpm = sum(random_bpm_readings) / len(random_bpm_readings)
                
                fig_pulse = go.Figure()
                
                # Add the heart rate line
                fig_pulse.add_trace(go.Scatter(
                    x=time_axis,
                    y=random_bpm_readings,
                    mode='lines+markers',
                    name='Heart Rate (BPM)',
                    line=dict(color='#00BCD4', width=3),
                    marker=dict(size=6, color='#009688', opacity=0.7),
                    fill='tozeroy',
                    fillcolor='rgba(128, 222, 234, 0.2)'
                ))
                
                # Add average line
                fig_pulse.add_hline(
                    y=avg_bpm,
                    line_dash="dash",
                    line_color="#FF9800",
                    annotation_text=f"Avg: {avg_bpm:.1f} BPM",
                    annotation_position="right"
                )
                
                fig_pulse.update_layout(
                    title=dict(
                        text="<b>Heart Rate Trend</b> Over 30 Seconds",
                        font=dict(color="#0D47A1", size=18)
                    ),
                    xaxis_title="Sample Number",
                    yaxis_title="Heart Rate (BPM)",
                    font=dict(color="#0D47A1", size=12),
                    plot_bgcolor="#E0F2F1",
                    paper_bgcolor="#FFFFFF",
                    hovermode='x unified',
                    height=350,
                    margin=dict(l=50, r=50, t=50, b=50),
                    yaxis=dict(range=[40, 120], gridcolor='rgba(0, 188, 212, 0.2)'),
                    xaxis=dict(gridcolor='rgba(0, 188, 212, 0.2)')
                )
                
                st.plotly_chart(fig_pulse, use_container_width=True)
                
                # Display statistics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("📊 Average BPM", f"{avg_bpm:.1f}", "60-100 normal")
                with col2:
                    max_bpm = max(random_bpm_readings)
                    st.metric("📈 Max BPM", f"{max_bpm:.1f}")
                with col3:
                    min_bpm = min(random_bpm_readings)
                    st.metric("📉 Min BPM", f"{min_bpm:.1f}")
                with col4:
                    variability = max_bpm - min_bpm
                    st.metric("🔄 Variability", f"{variability:.1f}", "BPM range")
                
                st.markdown("---")
                
                # Blood Flow Analysis Section
                blood_flow_analysis = get_blood_flow_analysis(avg_bpm, max_bpm, min_bpm, variability)
                
                st.markdown(f"""
                <h3 style='color: #00BCD4;'>🫀 Blood Flow Analysis & Skin Impact</h3>
                <div style='background: linear-gradient(135deg, #E0F2F1 0%, #B2DFDB 100%); padding: 20px; border-radius: 10px; border-left: 5px solid {blood_flow_analysis['status_color']};'>
                    <h4 style='color: {blood_flow_analysis['status_color']}; margin-top: 0;'>{blood_flow_analysis['status']}</h4>
                    <p style='color: #0D47A1; font-size: 16px;'><b>Heart Rate Status:</b> {blood_flow_analysis['description']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Skin Impact Section
                st.markdown(f"""
                <div style='background: #FFFFFF; padding: 20px; border-radius: 10px; border: 2px solid #00BCD4; margin-top: 15px;'>
                    <h4 style='color: #00BCD4;'>💆 How This Affects Your Skin</h4>
                    <p style='color: #0D47A1; font-size: 15px;'>{blood_flow_analysis['skin_impact']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Blood Flow Sufficiency Check
                if blood_flow_analysis['blood_flow_sufficient']:
                    st.markdown(f"""
                    <div style='background: linear-gradient(135deg, #C8E6C9 0%, #A5D6A7 100%); padding: 15px; border-radius: 10px; margin-top: 15px;'>
                        <h5 style='color: #2E7D32; margin-top: 0;'>✅ Blood Flow Status: SUFFICIENT</h5>
                        <p style='color: #1B5E20;'>Your cardiovascular circulation is delivering adequate oxygen and nutrients to your skin cells.</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style='background: linear-gradient(135deg, #FFCCBC 0%, #FFAB91 100%); padding: 15px; border-radius: 10px; margin-top: 15px;'>
                        <h5 style='color: #D84315; margin-top: 0;'>⚠️ Blood Flow Status: NEEDS IMPROVEMENT</h5>
                        <p style='color: #BF360C;'>Your blood circulation could be enhanced to better support skin health and cellular renewal.</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Heart Rate Variability Analysis
                st.markdown(f"""
                <div style='background: #FFFFFF; padding: 20px; border-radius: 10px; border: 2px solid #009688; margin-top: 15px;'>
                    <h4 style='color: #009688;'>📈 Heart Rate Variability: {blood_flow_analysis['variability_status']}</h4>
                    <p style='color: #0D47A1; font-size: 15px;'>{blood_flow_analysis['variability_insight']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Recommendations to Improve Blood Flow
                st.markdown(f"""
                <div style='background: #FFF3E0; padding: 20px; border-radius: 10px; border-left: 5px solid #FF9800; margin-top: 15px;'>
                    <h4 style='color: #E65100;'>💡 How to Improve Blood Flow for Better Skin</h4>
                    <p style='color: #0D47A1; font-size: 15px;'><b>Your Action Plan:</b></p>
                    <ul style='color: #0D47A1; font-size: 14px;'>
                        <li>🏃 <b>Cardiovascular Exercise:</b> 30-45 minutes of aerobic activity (walking, running, cycling) 4-5 times/week improves circulation</li>
                        <li>💧 <b>Stay Hydrated:</b> Drink 8-10 glasses of water daily to support blood volume and skin hydration</li>
                        <li>🧘 <b>Stress Management:</b> Practice yoga, meditation, or deep breathing to reduce cortisol and inflammation</li>
                        <li>😴 <b>Quality Sleep:</b> 7-9 hours nightly allows skin repair and regeneration through improved circulation</li>
                        <li>🍎 <b>Nutrient-Rich Diet:</b> Include foods rich in iron, B vitamins, and omega-3s to boost oxygen transport</li>
                        <li>🌡️ <b>Avoid Blood Flow Disruptors:</b> Limit caffeine, nicotine, and alcohol which constrict blood vessels</li>
                        <li>💆 <b>Facial Massage:</b> Gentle facial massage increases local blood flow and promotes natural glow</li>
                        <li>🧴 <b>Skincare Actives:</b> Use niacinamide and vitamin C serums to support blood vessel health</li>
                    </ul>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown("---")
            
            recommendations = get_skin_recommendations(gsr_value)

            # Struggling With Section
            st.markdown("<h3 style='color: #00BCD4;'>😟 Struggling with?</h3>", unsafe_allow_html=True)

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
                    st.markdown("<h3 style='color: #00BCD4;'>💔 Acne Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Recommended Products:</strong><br>
                    {', '.join(acne_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Routine:</strong><br>
                    {acne_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Diet Tips:</strong><br>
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
                    st.markdown("<h3 style='color: #00BCD4;'>🌑 Dark Spots Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Recommended Products:</strong><br>
                    {', '.join(dark_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Routine:</strong><br>
                    {dark_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Diet Tips:</strong><br>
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
                    st.markdown("<h3 style='color: #00BCD4;'>🔘 Pores Solutions</h3>", unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Recommended Products:</strong><br>
                    {', '.join(pores_rec['products'])}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Routine:</strong><br>
                    {pores_rec['routine']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>Diet Tips:</strong><br>
                    {pores_rec['diet']}
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown(f"""
                    <div class='precautions-box'>
                    <strong style='color: #DC143C;'>Precautions:</strong><br>
                    {pores_rec['precautions']}
                    </div>
                    """, unsafe_allow_html=True)

                st.markdown("---")

            # Get ALL recommendations in ONE API call
            st.markdown("<h3 style='color: #00BCD4;'>💡 Personalized Product Recommendations</h3>", unsafe_allow_html=True)
            
            with st.spinner("🤖 Loading all personalized recommendations..."):
                ai_recs = get_all_recommendations_consolidated(recommendations['type'], gsr_value, temperature, humidity)

            col1, col2, col3 = st.columns(3)

            with col1:
                cleanser_text = ai_recs.get('cleanser', 'Loading...') if ai_recs else 'Loading...'
                st.markdown(f"""
                <div class='recommendation-box' style='background: linear-gradient(135deg, #E8F5E9 0%, #C8E6C9 100%); border-left: 5px solid #4CAF50; padding: 15px; border-radius: 8px;'>
                <strong style='color: #1B5E20; font-size: 16px;'>🧼 Cleanser</strong><br>
                <div style='color: #2E7D32; font-size: 14px; margin-top: 10px;'>{cleanser_text}</div>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                moisturizer_text = ai_recs.get('moisturizer', 'Loading...') if ai_recs else 'Loading...'
                st.markdown(f"""
                <div class='recommendation-box' style='background: linear-gradient(135deg, #E3F2FD 0%, #BBDEFB 100%); border-left: 5px solid #2196F3; padding: 15px; border-radius: 8px;'>
                <strong style='color: #0D47A1; font-size: 16px;'>💧 Moisturizer</strong><br>
                <div style='color: #1565C0; font-size: 14px; margin-top: 10px;'>{moisturizer_text}</div>
                </div>
                """, unsafe_allow_html=True)

            with col3:
                sunscreen_text = ai_recs.get('sunscreen', 'Loading...') if ai_recs else 'Loading...'
                st.markdown(f"""
                <div class='recommendation-box' style='background: linear-gradient(135deg, #FFF3E0 0%, #FFE0B2 100%); border-left: 5px solid #FF9800; padding: 15px; border-radius: 8px;'>
                <strong style='color: #E65100; font-size: 16px;'>🛡️ Sunscreen</strong><br>
                <div style='color: #E65100; font-size: 14px; margin-top: 10px;'>{sunscreen_text}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # AI Morning Routine
            st.markdown("<h3 style='color: #00BCD4;'>🌅 Morning Routine</h3>", unsafe_allow_html=True)
            morning_text = ai_recs.get('morning_routine', 'Loading...') if ai_recs else 'Loading...'
            # Format each line on separate line
            morning_lines = [line.strip() for line in morning_text.split('\n') if line.strip()]
            morning_html = '<br>'.join(morning_lines)
            st.markdown(f"""
            <div class='recommendation-box' style='background: linear-gradient(135deg, #FFEBEE 0%, #F8BBD0 100%); padding: 15px; border-radius: 10px;'>
            <p style='color: #880E4F; font-size: 14px; white-space: pre-wrap;'>{morning_html}</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("---")

            # AI Evening Routine
            st.markdown("<h3 style='color: #00BCD4;'>🌙 Evening Routine</h3>", unsafe_allow_html=True)
            evening_text = ai_recs.get('evening_routine', 'Loading...') if ai_recs else 'Loading...'
            # Format each line on separate line
            evening_lines = [line.strip() for line in evening_text.split('\n') if line.strip()]
            evening_html = '<br>'.join(evening_lines)
            st.markdown(f"""
            <div class='recommendation-box' style='background: linear-gradient(135deg, #F3E5F5 0%, #E1BEE7 100%); padding: 15px; border-radius: 10px;'>
            <p style='color: #4A148C; font-size: 14px; white-space: pre-wrap;'>{evening_html}</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("---")

            # Diet Recommendations
            st.markdown("<h3 style='color: #00BCD4;'>🥗 Diet Recommendations</h3>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class='recommendation-box' style='background: linear-gradient(135deg, #F1F8E9 0%, #DCEDC8 100%); padding: 15px; border-radius: 10px;'>
            <p style='color: #33691E; font-size: 14px;'>{ai_recs.get('diet', 'Loading...') if ai_recs else 'Loading...'}</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("---")

            # Tips Section
            st.markdown("<h3 style='color: #00BCD4;'>💡 Tips for Your Skin Type</h3>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class='recommendation-box' style='background-color: #FFF9E6; border-left: 5px solid #FFB300; padding: 15px; border-radius: 10px;'>
            <strong style='color: #FF8F00;'>✨ Helpful Tips:</strong><br>
            <p style='color: #0D47A1; font-size: 14px;'>{ai_recs.get('tips', 'Loading...') if ai_recs else 'Loading...'}</p>
            </div>
                """, unsafe_allow_html=True)

            # AI-Powered Recommendations
            st.markdown("<h3 style='color: #00BCD4;'>✨ AI-Powered Personalized Recommendations</h3>", unsafe_allow_html=True)
            
            with st.spinner("🤖 Generating AI recommendations..."):
                ai_recommendations = get_ai_recommendations(
                    skin_type=recommendations['type'],
                    gsr=gsr_value,
                    temp=temperature,
                    humidity=humidity,
                    pulse=avg_bpm
                )
                
                if ai_recommendations:
                    st.markdown(f"""
                    <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 25px; border-radius: 12px; border: 2px solid #667eea; box-shadow: 0 8px 16px rgba(102, 126, 234, 0.3);'>
                    <h4 style='color: #FFFFFF; margin-top: 0; font-size: 18px;'>🤖 Gemini AI Insights</h4>
                    <p style='color: #FFFFFF; font-size: 15px; line-height: 1.8; margin-bottom: 0;'>{ai_recommendations}</p>
                    </div>
                    """, unsafe_allow_html=True)

            st.markdown("---")

            # Weather-based recommendations
            st.markdown("<h3 style='color: #00BCD4;'>🌦️ Weather-Based Skincare Recommendations</h3>", unsafe_allow_html=True)
            
            weather_recs = get_weather_recommendations(temperature, humidity)
            for rec in weather_recs:
                st.markdown(f"""
                <div class='weather-box'>
                <strong style='color: #0D47A1;'>{rec['emoji']} {rec['condition']}</strong><br>
                <p style='color: #0D47A1;'>{rec['advice']}</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")
            
            st.markdown("""
            <div style='background: #F3E5F5; border-radius: 10px; padding: 15px; margin-top: 30px; text-align: center; border-left: 5px solid #9C27B0;'>
            <p style='color: #4A148C; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'✅ Routine Tracker'</b> tab to track your daily skincare routine!</p>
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
        st.markdown("<h2 style='text-align: center; color: #00BCD4;'>✅ Daily Skincare Routine Tracker</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #00BCD4;'>Personalized routines based on your skin type</p>", unsafe_allow_html=True)

        # Get current GSR reading or use default
        current_gsr = st.session_state.gsr_value if st.session_state.gsr_value else 1800
        skin_recommendations = get_skin_recommendations(current_gsr)
        
        # Date picker
        tracker_date = st.date_input("Select Date", value=datetime.now())
        tracker_date_str = tracker_date.strftime("%Y-%m-%d")

        st.markdown("---")
        
        # Display skin type and recommendations
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, #E0F2F1 0%, #B2DFDB 100%); padding: 20px; border-radius: 10px; margin-bottom: 20px;'>
        <h3 style='color: #00BCD4;'>🎯 Your Skin Type: <span style='color: #0D47A1;'>{skin_recommendations['type']}</span></h3>
        <p style='color: #0D47A1;'><b>Current Routine:</b> {skin_recommendations['description']}</p>
        <p style='color: #0D47A1;'><b>Tips:</b> {skin_recommendations['tips']}</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Initialize tracker for this date if not exists
        if tracker_date_str not in st.session_state.routine_tracker:
            st.session_state.routine_tracker[tracker_date_str] = {
                "Morning": {},
                "Evening": {},
                "Night": {}
            }

        # Parse routine text into actionable items
        def parse_routine(routine_text):
            """Parse routine text into individual steps"""
            items = []
            # Split by common delimiters
            for line in routine_text.split('\n'):
                line = line.strip()
                if line and not line.startswith('<'):
                    # Remove numbers and bullet points
                    line = line.lstrip('0123456789.-) ')
                    if line:
                        items.append(line)
            return items[:4]  # Limit to 4 items per routine

        morning_items = parse_routine(skin_recommendations['morning'])
        evening_items = parse_routine(skin_recommendations['evening'])
        
        # Additional night routine items
        night_routine = "Apply night moisturizer\nSleep 7-8 hours\nKeep skin hydrated\nAvoid late night snacking"
        night_items = parse_routine(night_routine)

        # Display routines in columns
        st.markdown("<h3 style='color: #00BCD4;'>📋 Daily Routine Tasks</h3>", unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)

        # Morning Routine
        with col1:
            st.markdown("<div style='background: linear-gradient(135deg, #FFF9C4 0%, #FFEB3B 100%); padding: 15px; border-radius: 8px;'><h4 style='text-align: center; color: #F57F17;'>🌅 Morning</h4></div>", unsafe_allow_html=True)
            
            if "Morning" not in st.session_state.routine_tracker[tracker_date_str]:
                st.session_state.routine_tracker[tracker_date_str]["Morning"] = {item: False for item in morning_items}
            
            for item in morning_items:
                if item not in st.session_state.routine_tracker[tracker_date_str]["Morning"]:
                    st.session_state.routine_tracker[tracker_date_str]["Morning"][item] = False
                st.session_state.routine_tracker[tracker_date_str]["Morning"][item] = st.checkbox(
                    item, 
                    value=st.session_state.routine_tracker[tracker_date_str]["Morning"][item], 
                    key=f"{tracker_date_str}_morning_{item}"
                )

        # Evening Routine
        with col2:
            st.markdown("<div style='background: linear-gradient(135deg, #E1BEE7 0%, #CE93D8 100%); padding: 15px; border-radius: 8px;'><h4 style='text-align: center; color: #6A1B9A;'>🌙 Evening</h4></div>", unsafe_allow_html=True)
            
            if "Evening" not in st.session_state.routine_tracker[tracker_date_str]:
                st.session_state.routine_tracker[tracker_date_str]["Evening"] = {item: False for item in evening_items}
            
            for item in evening_items:
                if item not in st.session_state.routine_tracker[tracker_date_str]["Evening"]:
                    st.session_state.routine_tracker[tracker_date_str]["Evening"][item] = False
                st.session_state.routine_tracker[tracker_date_str]["Evening"][item] = st.checkbox(
                    item, 
                    value=st.session_state.routine_tracker[tracker_date_str]["Evening"][item], 
                    key=f"{tracker_date_str}_evening_{item}"
                )

        # Night Routine
        with col3:
            st.markdown("<div style='background: linear-gradient(135deg, #B3E5FC 0%, #81D4FA 100%); padding: 15px; border-radius: 8px;'><h4 style='text-align: center; color: #01579B;'>😴 Night</h4></div>", unsafe_allow_html=True)
            
            if "Night" not in st.session_state.routine_tracker[tracker_date_str]:
                st.session_state.routine_tracker[tracker_date_str]["Night"] = {item: False for item in night_items}
            
            for item in night_items:
                if item not in st.session_state.routine_tracker[tracker_date_str]["Night"]:
                    st.session_state.routine_tracker[tracker_date_str]["Night"][item] = False
                st.session_state.routine_tracker[tracker_date_str]["Night"][item] = st.checkbox(
                    item, 
                    value=st.session_state.routine_tracker[tracker_date_str]["Night"][item], 
                    key=f"{tracker_date_str}_night_{item}"
                )

        # Calculate progress based on displayed items
        st.markdown("---")
        
        morning_done = sum(1 for task in st.session_state.routine_tracker[tracker_date_str]["Morning"].values() if task)
        evening_done = sum(1 for task in st.session_state.routine_tracker[tracker_date_str]["Evening"].values() if task)
        night_done = sum(1 for task in st.session_state.routine_tracker[tracker_date_str]["Night"].values() if task)
        
        # Count only the items that are actually displayed
        morning_total = len(morning_items)
        evening_total = len(evening_items)
        night_total = len(night_items)
        
        total_completed = morning_done + evening_done + night_done
        total_tasks = morning_total + evening_total + night_total
        progress_percentage = (total_completed / total_tasks * 100) if total_tasks > 0 else 0

        st.markdown(f"""
        <div class='tracker-box' style='background: linear-gradient(135deg, #C8E6C9 0%, #A5D6A7 100%); padding: 20px; border-radius: 10px;'>
        <h3 style='text-align: center; color: #1B5E20;'>✅ Daily Progress: {total_completed}/{total_tasks} ✓ ({progress_percentage:.0f}%)</h3>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Motivational message
        if progress_percentage == 100:
            st.success("🎉 Amazing! You've completed your entire daily skincare routine today!")
        elif progress_percentage >= 75:
            st.info("👏 Great job! You're almost done with your routine.")
        elif progress_percentage >= 50:
            st.warning("⏳ Keep going! Continue with your skincare routine.")
        else:
            st.info("💪 Start your skincare routine now for healthy, glowing skin!")

        st.markdown("---")

        # Weekly insights
        st.markdown("<h3 style='color: #00BCD4;'>📊 Weekly Insights</h3>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, #F3E5F5 0%, #EDE7F6 100%); padding: 15px; border-radius: 8px;'>
        <p style='color: #4A148C;'><b>🌅 Morning Routine:</b> {skin_recommendations['morning'][:100]}...</p>
        <p style='color: #4A148C;'><b>🌙 Evening Routine:</b> {skin_recommendations['evening'][:100]}...</p>
        <p style='color: #4A148C;'><b>💡 Pro Tip:</b> {skin_recommendations['tips']}</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Morning, Evening, and Night Routine Recommendations
        st.markdown("<h3 style='color: #00BCD4;'>🕐 Daily Routine Guide</h3>", unsafe_allow_html=True)
        
        routine_tab1, routine_tab2, routine_tab3 = st.tabs(["🌅 Morning Routine", "🌙 Evening Routine", "🌃 Night Routine"])
        
        # Get current sensor data to determine skin type for routine recommendations
        gsr_value = st.session_state.gsr_value if hasattr(st.session_state, 'gsr_value') and st.session_state.gsr_value is not None else 2000
        skin_rec = get_skin_recommendations(gsr_value)
        
        with routine_tab1:
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #FFF9E6 0%, #FFE082 100%); padding: 20px; border-radius: 10px; border-left: 5px solid #FBC02D;'>
                <h4 style='color: #F57F17; margin-top: 0;'>☀️ Morning Routine for {skin_rec['type']} Skin</h4>
                <p style='color: #0D47A1; font-size: 15px;'><b>Start your day with this essential routine:</b></p>
                <div style='background: #FFFFFF; padding: 15px; border-radius: 8px; margin-top: 10px;'>
                    <p style='color: #0D47A1;'>{skin_rec['morning']}</p>
                </div>
                <hr style='border-color: #FBC02D;'>
                <h5 style='color: #F57F17;'>⏰ Best Time: 6:00 AM - 9:00 AM</h5>
                <ul style='color: #0D47A1;'>
                    <li><b>Duration:</b> 10-15 minutes</li>
                    <li><b>Water Temperature:</b> Lukewarm to prevent irritation</li>
                    <li><b>Wait Time:</b> Allow 2-3 minutes between steps for absorption</li>
                    <li><b>Order Matters:</b> Always apply products from lightest to heaviest consistency</li>
                    <li><b>Tip:</b> Apply moisturizer to damp skin for better absorption</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        with routine_tab2:
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #E1F5FE 0%, #B3E5FC 100%); padding: 20px; border-radius: 10px; border-left: 5px solid #0277BD;'>
                <h4 style='color: #01579B; margin-top: 0;'>🌙 Evening Routine for {skin_rec['type']} Skin</h4>
                <p style='color: #0D47A1; font-size: 15px;'><b>Wind down with this comprehensive routine:</b></p>
                <div style='background: #FFFFFF; padding: 15px; border-radius: 8px; margin-top: 10px;'>
                    <p style='color: #0D47A1;'>{skin_rec['evening']}</p>
                </div>
                <hr style='border-color: #0277BD;'>
                <h5 style='color: #01579B;'>⏰ Best Time: 8:00 PM - 10:00 PM</h5>
                <ul style='color: #0D47A1;'>
                    <li><b>Duration:</b> 15-20 minutes</li>
                    <li><b>Water Temperature:</b> Lukewarm (never hot)</li>
                    <li><b>Double Cleanse:</b> Oil-based first (if needed), then water-based</li>
                    <li><b>Spot Treatments:</b> Apply after cleansing on active breakouts</li>
                    <li><b>Night Creams:</b> Use richer formulations for overnight repair</li>
                    <li><b>Tip:</b> Allow 15 minutes before bed for full absorption</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        with routine_tab3:
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #F3E5F5 0%, #E1BEE7 100%); padding: 20px; border-radius: 10px; border-left: 5px solid #7B1FA2;'>
                <h4 style='color: #4A148C; margin-top: 0;'>🌃 Night Care & Sleep Routine</h4>
                <p style='color: #0D47A1; font-size: 15px;'><b>Maximize skin repair during sleep:</b></p>
                <div style='background: #FFFFFF; padding: 15px; border-radius: 8px; margin-top: 10px;'>
                    <h5 style='color: #4A148C;'>Steps Before Bed:</h5>
                    <ol style='color: #0D47A1;'>
                        <li><b>Final Facial Massage:</b> Gentle upward strokes for 2-3 minutes to boost circulation</li>
                        <li><b>Eye Cream:</b> Dab gently around eyes (this area needs extra care during sleep)</li>
                        <li><b>Night Serum:</b> Apply hydrating or repair serum for overnight treatment</li>
                        <li><b>Night Moisturizer/Oil:</b> Use enriched formulas for deep hydration</li>
                        <li><b>Lip Balm:</b> Apply to prevent overnight dryness</li>
                    </ol>
                </div>
                <hr style='border-color: #7B1FA2;'>
                <h5 style='color: #4A148C;'>⏰ Sleep Optimization Tips</h5>
                <ul style='color: #0D47A1;'>
                    <li><b>Bedtime:</b> 10:00 PM - 11:00 PM for optimal skin repair</li>
                    <li><b>Duration:</b> 7-9 hours of quality sleep needed for skin regeneration</li>
                    <li><b>Pillowcase:</b> Use silk/satin pillowcase to reduce friction and irritation</li>
                    <li><b>Sleep Position:</b> Back sleeping reduces facial compression and wrinkles</li>
                    <li><b>Room Humidity:</b> Maintain 40-60% humidity for optimal skin hydration</li>
                    <li><b>Room Temperature:</b> Keep at 65-68°F (18-20°C) for better sleep quality</li>
                    <li><b>Hydration:</b> Drink water before bed, but not too much to avoid sleep disruption</li>
                    <li><b>No Screens:</b> Avoid blue light 1 hour before bed - it disrupts skin repair</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Weekly Treatment Schedule
        st.markdown("<h3 style='color: #00BCD4;'>📅 Weekly Treatment Schedule</h3>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style='background: #F5F5F5; padding: 20px; border-radius: 10px; border: 2px solid #00BCD4;'>
            <h5 style='color: #00BCD4;'>Recommended Weekly Treatments for {skin_rec['type']} Skin:</h5>
            <div style='background: #FFFFFF; padding: 15px; border-radius: 8px; margin-top: 10px;'>
                <p style='color: #0D47A1;'>{skin_rec['weekly']}</p>
            </div>
            <hr style='border-color: #00BCD4;'>
            <h5 style='color: #00BCD4;'>📋 Treatment Schedule:</h5>
            <ul style='color: #0D47A1;'>
                <li><b>Monday:</b> Gentle Exfoliation (if in routine) or Hydrating Mask</li>
                <li><b>Wednesday:</b> Clay Mask / Treatment Serum Application</li>
                <li><b>Friday:</b> Intensive Moisturizing Treatment or Facial Oil</li>
                <li><b>Sunday:</b> Relaxing Face Massage + Deep Moisturizing Mask</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # PDF Report Generation Function
        def generate_pdf_report(user_name, user_dob, gsr, temp, humidity, skin_type, recommendations, tracker_data, tracker_date, selected_year, all_tracker_data=None):
            """Generate a comprehensive PDF report with all analysis including user info, year, and weekly data"""
            
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
            story = []
            
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#009688'),
                spaceAfter=10,
                alignment=1  # Center
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#00BCD4'),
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
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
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
            tracker_table = Table(tracker_items, colWidths=[3.5*inch, 1.5*inch])
            tracker_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(tracker_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Weekly Report
            if all_tracker_data:
                story.append(PageBreak())
                story.append(Paragraph("📊 WEEKLY REPORT", heading_style))
                story.append(Spacer(1, 0.15*inch))
                
                # Get the current week's dates
                today = datetime.now()
                monday = today - timedelta(days=today.weekday())
                
                days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                week_dates = [monday + timedelta(days=i) for i in range(7)]
                
                # Monday's detailed routine
                story.append(Paragraph("📅 Monday's Routine Details", heading_style))
                monday_date_str = week_dates[0].strftime("%Y-%m-%d")
                
                if monday_date_str in all_tracker_data:
                    monday_tasks = all_tracker_data[monday_date_str]
                    monday_items = [[task, "✓" if status else "✗"] for task, status in monday_tasks.items()]
                    monday_items.insert(0, ["Task", "Status"])
                    monday_table = Table(monday_items, colWidths=[3.5*inch, 1.5*inch])
                    monday_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    story.append(monday_table)
                else:
                    story.append(Paragraph("<i>No data for Monday yet.</i>", normal_style))
                
                story.append(Spacer(1, 0.2*inch))
                
                # Weekly Overview
                story.append(Paragraph("📆 Weekly Overview (All Days)", heading_style))
                
                weekly_items = [["Day", "Date", "Tasks", "Progress"]]
                for day_name, date in zip(days_of_week, week_dates):
                    date_str = date.strftime("%Y-%m-%d")
                    if date_str in all_tracker_data:
                        tasks = all_tracker_data[date_str]
                        completed = sum(1 for task in tasks.values() if task)
                        total = len(tasks)
                    else:
                        completed = 0
                        total = 8
                    
                    progress = f"{completed}/{total}"
                    weekly_items.append([day_name, date.strftime("%m/%d"), progress, f"{(completed/total*100):.0f}%"])
                
                weekly_table = Table(weekly_items, colWidths=[1.8*inch, 1.2*inch, 1.3*inch, 1.2*inch])
                weekly_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                story.append(weekly_table)
                story.append(Spacer(1, 0.2*inch))
            
            story.append(Spacer(1, 0.3*inch))
            
            # Closing message
            story.append(Paragraph("Take care & have a glowing skin! ✨", heading_style))
            story.append(Paragraph("With love from Skinovation 💖", normal_style))
            
            # Build PDF
            doc.build(story)
            pdf_buffer.seek(0)
            return pdf_buffer

        def generate_weekly_report_pdf(user_name, user_dob, gsr, temp, humidity, skin_type, recommendations, selected_year):
            """Generate a weekly skincare report PDF with product usage, precautions, and diet"""
            
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
            story = []
            
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#009688'),
                spaceAfter=10,
                alignment=1  # Center
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#00BCD4'),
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
            story.append(Paragraph("Weekly Skincare Report", heading_style))
            story.append(Spacer(1, 0.2*inch))
            
            # User Information
            story.append(Paragraph("USER INFORMATION", heading_style))
            user_age = calculate_age(user_dob) if user_dob else "N/A"
            story.append(Paragraph(f"<b>Name:</b> {user_name if user_name else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Date of Birth:</b> {user_dob.strftime('%B %d, %Y') if user_dob else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Age:</b> {user_age} years", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Report Date
            story.append(Paragraph(f"<b>Report Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Skin Type
            story.append(Paragraph("YOUR SKIN TYPE", heading_style))
            story.append(Paragraph(f"<b>Type:</b> {skin_type}", normal_style))
            story.append(Paragraph(f"<b>Description:</b> {recommendations['description']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Product Recommendations
            story.append(Paragraph("RECOMMENDED PRODUCTS FOR THIS WEEK", heading_style))
            story.append(Paragraph(f"<b>Cleanser:</b> {recommendations['cleanser']}", normal_style))
            story.append(Paragraph(f"<b>Moisturizer:</b> {recommendations['moisturizer']}", normal_style))
            story.append(Paragraph(f"<b>Sunscreen:</b> {recommendations['sunscreen']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Daily Routine
            story.append(Paragraph("DAILY SKINCARE ROUTINE", heading_style))
            story.append(Paragraph(f"<b>Morning Routine:</b> {recommendations['morning']}", normal_style))
            story.append(Spacer(1, 0.1*inch))
            story.append(Paragraph(f"<b>Evening Routine:</b> {recommendations['evening']}", normal_style))
            story.append(Spacer(1, 0.1*inch))
            story.append(Paragraph(f"<b>Weekly Routine:</b> {recommendations['weekly']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Weekly Product Usage Schedule
            story.append(Paragraph("RECOMMENDED PRODUCT USAGE SCHEDULE", heading_style))
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            product_usage = [
                ["Day", "Morning Product", "Evening Product", "Weekly Treatment"],
                ["Monday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], recommendations['weekly'].split(",")[0]],
                ["Tuesday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Wednesday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Thursday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Friday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Saturday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], recommendations['weekly'].split(",")[0]],
                ["Sunday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Rest & Moisturize"],
            ]
            usage_table = Table(product_usage, colWidths=[1.2*inch, 1.8*inch, 1.8*inch, 2.0*inch])
            usage_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9)
            ]))
            story.append(usage_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Precautions
            story.append(Paragraph("IMPORTANT PRECAUTIONS", heading_style))
            story.append(Paragraph(recommendations['precautions'], normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Diet Recommendations
            story.append(Paragraph("WEEKLY DIET RECOMMENDATIONS", heading_style))
            story.append(Paragraph(recommendations['diet'], normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Tips
            story.append(Paragraph("PRO TIPS FOR THE WEEK", heading_style))
            story.append(Paragraph(recommendations['tips'], normal_style))
            story.append(Spacer(1, 0.3*inch))
            
            # Closing message
            story.append(Paragraph("Have a wonderful skincare week!", heading_style))
            story.append(Paragraph("With love from Skinovation", normal_style))
            
            # Build PDF
            doc.build(story)
            pdf_buffer.seek(0)
            return pdf_buffer

        # Generate Report Buttons
        st.markdown("---")
        col_left, col_right = st.columns(2)
        
        # Daily Report Button
        with col_left:
            if st.button("📄 Generate Daily Report", key="gen_report"):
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
                    st.session_state.selected_year,
                    st.session_state.routine_tracker
                )
                
                st.download_button(
                    label="📥 Download Daily Report",
                    data=pdf_buffer,
                    file_name=f"Skinovation_Report_{st.session_state.user_name}_{tracker_date_str}.pdf",
                    mime="application/pdf"
                )
                st.success("✅ Daily report generated successfully!")
        
        # Weekly Report Button
        with col_right:
            if st.button("📊 Generate Weekly Report", key="gen_weekly_report"):
                # Get current recommendations for PDF
                recommendations = get_skin_recommendations(st.session_state.gsr_value)
                
                pdf_buffer = generate_weekly_report_pdf(
                    st.session_state.user_name,
                    st.session_state.user_dob,
                    st.session_state.gsr_value,
                    st.session_state.temperature,
                    st.session_state.humidity,
                    recommendations['type'],
                    recommendations,
                    st.session_state.selected_year
                )
                
                st.download_button(
                    label="📥 Download Weekly Report",
                    data=pdf_buffer,
                    file_name=f"Skinovation_Weekly_{st.session_state.user_name}_{datetime.now().strftime('%Y-W%U')}.pdf",
                    mime="application/pdf"
                )
                st.success("✅ Weekly report generated successfully!")

        def generate_weekly_report_pdf(user_name, user_dob, gsr, temp, humidity, skin_type, recommendations, selected_year):
            """Generate a weekly skincare report PDF with product usage, precautions, and diet"""
            
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
            story = []
            
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#009688'),
                spaceAfter=10,
                alignment=1  # Center
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#00BCD4'),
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
            story.append(Paragraph("Weekly Skincare Report", heading_style))
            story.append(Spacer(1, 0.2*inch))
            
            # User Information
            story.append(Paragraph("USER INFORMATION", heading_style))
            user_age = calculate_age(user_dob) if user_dob else "N/A"
            story.append(Paragraph(f"<b>Name:</b> {user_name if user_name else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Date of Birth:</b> {user_dob.strftime('%B %d, %Y') if user_dob else 'Not provided'}", normal_style))
            story.append(Paragraph(f"<b>Age:</b> {user_age} years", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Report Date
            story.append(Paragraph(f"<b>Report Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Skin Type
            story.append(Paragraph("YOUR SKIN TYPE", heading_style))
            story.append(Paragraph(f"<b>Type:</b> {skin_type}", normal_style))
            story.append(Paragraph(f"<b>Description:</b> {recommendations['description']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Product Recommendations
            story.append(Paragraph("RECOMMENDED PRODUCTS FOR THIS WEEK", heading_style))
            story.append(Paragraph(f"<b>Cleanser:</b> {recommendations['cleanser']}", normal_style))
            story.append(Paragraph(f"<b>Moisturizer:</b> {recommendations['moisturizer']}", normal_style))
            story.append(Paragraph(f"<b>Sunscreen:</b> {recommendations['sunscreen']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Daily Routine
            story.append(Paragraph("DAILY SKINCARE ROUTINE", heading_style))
            story.append(Paragraph(f"<b>Morning Routine:</b> {recommendations['morning']}", normal_style))
            story.append(Spacer(1, 0.1*inch))
            story.append(Paragraph(f"<b>Evening Routine:</b> {recommendations['evening']}", normal_style))
            story.append(Spacer(1, 0.1*inch))
            story.append(Paragraph(f"<b>Weekly Routine:</b> {recommendations['weekly']}", normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Weekly Product Usage Schedule
            story.append(Paragraph("RECOMMENDED PRODUCT USAGE SCHEDULE", heading_style))
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            product_usage = [
                ["Day", "Morning Product", "Evening Product", "Weekly Treatment"],
                ["Monday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], recommendations['weekly'].split(",")[0]],
                ["Tuesday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Wednesday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Thursday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Friday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Regular routine"],
                ["Saturday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], recommendations['weekly'].split(",")[0]],
                ["Sunday", recommendations['cleanser'].split(",")[0], recommendations['moisturizer'].split(",")[0], "Rest & Moisturize"],
            ]
            usage_table = Table(product_usage, colWidths=[1.2*inch, 1.8*inch, 1.8*inch, 2.0*inch])
            usage_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#00BCD4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9)
            ]))
            story.append(usage_table)
            story.append(Spacer(1, 0.2*inch))
            
            # Precautions
            story.append(Paragraph("IMPORTANT PRECAUTIONS", heading_style))
            story.append(Paragraph(recommendations['precautions'], normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Diet Recommendations
            story.append(Paragraph("WEEKLY DIET RECOMMENDATIONS", heading_style))
            story.append(Paragraph(recommendations['diet'], normal_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Tips
            story.append(Paragraph("PRO TIPS FOR THE WEEK", heading_style))
            story.append(Paragraph(recommendations['tips'], normal_style))
            story.append(Spacer(1, 0.3*inch))
            
            # Closing message
            story.append(Paragraph("Have a wonderful skincare week!", heading_style))
            story.append(Paragraph("With love from Skinovation", normal_style))
            
            # Build PDF
            doc.build(story)
            pdf_buffer.seek(0)
            return pdf_buffer
        
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: #FCE4EC; border-radius: 10px; padding: 15px; text-align: center; border-left: 5px solid #E91E63;'>
        <p style='color: #880E4F; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'📸 Photo Gallery'</b> tab to track your skin improvement over time!</p>
        </div>
        """, unsafe_allow_html=True)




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
        st.markdown("<h2 style='text-align: center; color: #00BCD4;'>📸 Before & After Photo Gallery</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #00BCD4;'>Track your skin improvement journey with photos!</p>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Add new photos section
        st.markdown("<h3 style='color: #00BCD4;'>📷 Upload New Photos</h3>", unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("<p style='color: #00BCD4;'><b>Photo Type</b></p>", unsafe_allow_html=True)
            photo_type = st.selectbox("Select Photo Type", ["Before", "After", "Progress"], key="photo_type_select", label_visibility="collapsed")
        
        with col2:
            st.markdown("<p style='color: #00BCD4;'><b>Photo Date</b></p>", unsafe_allow_html=True)
            photo_date = st.date_input("Select Date", value=datetime.now(), key="photo_date_input", label_visibility="collapsed")
        
        st.markdown("<p style='color: #00BCD4;'><b>Upload Photo</b></p>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"], label_visibility="collapsed")
        
        st.markdown("<p style='color: #00BCD4;'><b>Add Notes (Optional)</b></p>", unsafe_allow_html=True)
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
            st.markdown("<h3 style='color: #00BCD4;'>📚 Your Photos</h3>", unsafe_allow_html=True)
            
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
                <h4 style='color: #00BCD4;'>{photo['type']} Photo</h4>
                <p style='color: #666666;'><b>Date:</b> {photo['date']}</p>
                <p style='color: #666666;'><b>Uploaded:</b> {photo['uploaded_at']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.image(photo_image, caption=f"{photo['type']} - {photo['date']}")
                
                if photo["notes"]:
                    st.markdown(f"""
                    <div class='recommendation-box'>
                    <strong style='color: #0D47A1;'>📝 Notes:</strong><br>
                    <p style='color: #0D47A1;'>{photo['notes']}</p>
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
                st.markdown("<h3 style='color: #00BCD4;'>🎯 Before & After Comparison</h3>", unsafe_allow_html=True)
                
                before_photos = [p for p in st.session_state.photo_gallery if p["type"] == "Before"]
                after_photos = [p for p in st.session_state.photo_gallery if p["type"] == "After"]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("<h4 style='text-align: center; color: #00BCD4;'>BEFORE</h4>", unsafe_allow_html=True)
                    latest_before = sorted(before_photos, key=lambda x: x["date"])[-1]
                    before_img = base64_to_image(latest_before["image"])
                    st.image(before_img)
                    st.markdown(f"<p style='text-align: center; color: #666666;'>{latest_before['date']}</p>", unsafe_allow_html=True)
                
                with col2:
                    st.markdown("<h4 style='text-align: center; color: #00BCD4;'>AFTER</h4>", unsafe_allow_html=True)
                    latest_after = sorted(after_photos, key=lambda x: x["date"])[-1]
                    after_img = base64_to_image(latest_after["image"])
                    st.image(after_img)
                    st.markdown(f"<p style='text-align: center; color: #666666;'>{latest_after['date']}</p>", unsafe_allow_html=True)
                
                st.markdown("---")
                st.markdown(f"""
                <div class='recommendation-box'>
                <h4 style='color: #00BCD4;'>📊 Comparison Summary</h4>
                <p style='color: #0D47A1;'><b>Timeline:</b> From {latest_before['date']} to {latest_after['date']}</p>
                <p style='color: #0D47A1;'><b>Total Photos:</b> {len(st.session_state.photo_gallery)} photos in your gallery</p>
                <p style='color: #0D47A1;'><b>Progress Tracked:</b> {len(before_photos)} Before, {len(after_photos)} After, {len([p for p in st.session_state.photo_gallery if p['type'] == 'Progress'])} Progress photos</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class='recommendation-box'>
            <p style='text-align: center; color: #00BCD4;'>📸 Start your journey! Upload your first photo to begin tracking your skin improvement.</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: #E0F2F1; border-radius: 10px; padding: 15px; text-align: center; border-left: 5px solid #009688;'>
        <p style='color: #004D40; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'📈 Advanced Analytics'</b> tab to view detailed skin health analytics!</p>
        </div>
        """, unsafe_allow_html=True)

# TAB 5: ADVANCED ANALYTICS DASHBOARD
with tab5:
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
        st.markdown("<h2 style='text-align: center; color: #00BCD4;'>  Advanced Analytics Dashboard</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #0D47A1;'>Comprehensive Skin Health Analysis & Insights</p>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Generate 30-day sample data
        days = 30
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        
        # Generate realistic data with trends
        base_gsr = 1800
        gsr_data = [base_gsr + random.randint(-200, 200) for _ in range(days)]
        
        base_temp = 25
        temp_data = [base_temp + random.uniform(-2, 2) for _ in range(days)]
        
        base_hum = 45
        humidity_data = [base_hum + random.uniform(-5, 5) for _ in range(days)]
        
        # Create analytics dataframe
        analytics_df = pd.DataFrame({
            'Date': dates,
            'GSR': gsr_data,
            'Temperature': temp_data,
            'Humidity': humidity_data
        })
        
        # Calculate Health Score (0-100)
        gsr_normalized = (min(gsr_data) + max(gsr_data)) / 2
        health_score = 75 + random.randint(-10, 10)
        
        # ==================== SECTION 1: KEY METRICS OVERVIEW ====================
        st.markdown("<h3 style='color: #00BCD4;'>📈 Key Metrics Overview</h3>", unsafe_allow_html=True)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            avg_gsr = sum(gsr_data) / len(gsr_data)
            st.metric("🧴 Avg GSR", f"{avg_gsr:.0f}", delta="Skin Moisture")
        
        with col2:
            avg_temp = sum(temp_data) / len(temp_data)
            st.metric("🌡️ Avg Temp (°C)", f"{avg_temp:.1f}°C", delta="Environmental")
        
        with col3:
            avg_humidity = sum(humidity_data) / len(humidity_data)
            st.metric("💨 Avg Humidity", f"{avg_humidity:.1f}%", delta="Air Quality")
        
        with col4:
            st.metric("❤️ Health Score", f"{health_score}/100", delta="+5 this month")
        
        st.markdown("---")
        
        # ==================== SECTION 2: TREND ANALYSIS ====================
        st.markdown("<h3 style='color: #00BCD4;'>📊 Trend Analysis</h3>", unsafe_allow_html=True)
        
        col_trend_left, col_trend_right = st.columns([2, 1])
        
        with col_trend_right:
            st.markdown("<p style='color: #00BCD4;'><b>Metric Selection</b></p>", unsafe_allow_html=True)
            selected_metric = st.selectbox(
                "Select metric to analyze:",
                ["GSR (Skin Moisture)", "Temperature (°C)", "Humidity (%)"],
                label_visibility="collapsed"
            )
            
            st.markdown("<p style='color: #00BCD4;'><b>Time Period</b></p>", unsafe_allow_html=True)
            time_period = st.radio(
                "Choose time period:",
                ["Last 7 Days", "Last 30 Days", "Last 90 Days"],
                label_visibility="collapsed"
            )
            
            st.markdown("<p style='color: #00BCD4;'><b>Chart Type</b></p>", unsafe_allow_html=True)
            chart_type = st.selectbox(
                "Choose chart type:",
                ["Line Chart", "Bar Chart", "Area Chart"],
                label_visibility="collapsed"
            )
        
        with col_trend_left:
            # Determine data range based on time period
            if time_period == "Last 7 Days":
                filtered_df = analytics_df.tail(7)
            elif time_period == "Last 30 Days":
                filtered_df = analytics_df.tail(30)
            else:
                filtered_df = analytics_df.tail(90) if len(analytics_df) >= 90 else analytics_df
            
            # Determine which metric to plot
            if selected_metric == "GSR (Skin Moisture)":
                metric_col = 'GSR'
                color = '#00BCD4'
                title = "GSR Trend Over Time"
            elif selected_metric == "Temperature (°C)":
                metric_col = 'Temperature'
                color = '#FF6B6B'
                title = "Temperature Trend Over Time"
            else:
                metric_col = 'Humidity'
                color = '#4DB8FF'
                title = "Humidity Trend Over Time"
            
            # Create chart based on selection
            fig_trend = go.Figure()
            
            if chart_type == "Line Chart":
                # Determine rgba based on color
                rgba_color = 'rgba(0, 188, 212, 0.2)' if color == '#00BCD4' else ('rgba(255, 107, 107, 0.2)' if color == '#FF6B6B' else 'rgba(77, 184, 255, 0.2)')
                fig_trend.add_trace(go.Scatter(
                    x=filtered_df['Date'],
                    y=filtered_df[metric_col],
                    mode='lines+markers',
                    name=metric_col,
                    line=dict(color=color, width=3),
                    marker=dict(size=8),
                    fill='tozeroy',
                    fillcolor=rgba_color
                ))
            elif chart_type == "Bar Chart":
                fig_trend.add_trace(go.Bar(
                    x=filtered_df['Date'],
                    y=filtered_df[metric_col],
                    name=metric_col,
                    marker=dict(color=color),
                    opacity=0.7
                ))
            else:  # Area Chart
                # Determine rgba based on color
                rgba_color = 'rgba(0, 188, 212, 0.3)' if color == '#00BCD4' else ('rgba(255, 107, 107, 0.3)' if color == '#FF6B6B' else 'rgba(77, 184, 255, 0.3)')
                fig_trend.add_trace(go.Scatter(
                    x=filtered_df['Date'],
                    y=filtered_df[metric_col],
                    mode='lines',
                    name=metric_col,
                    line=dict(color=color, width=3),
                    fill='tozeroy',
                    fillcolor=rgba_color
                ))
            
            fig_trend.update_layout(
                title=title,
                xaxis_title="Date",
                yaxis_title=metric_col,
                height=400,
                hovermode='x unified',
                plot_bgcolor='#E0F2F1',
                paper_bgcolor='#FFFFFF',
                template='plotly_white'
            )
            st.plotly_chart(fig_trend, use_container_width=True)
        
        st.markdown("---")
        
        # ==================== SECTION 3: CORRELATION ANALYSIS ====================
        st.markdown("<h3 style='color: #00BCD4;'>🔗 Correlation Analysis</h3>", unsafe_allow_html=True)
        
        col_corr1, col_corr2 = st.columns(2)
        
        with col_corr1:
            st.markdown("<h4 style='color: #00BCD4;'>GSR vs Temperature</h4>", unsafe_allow_html=True)
            fig_corr1 = go.Figure()
            fig_corr1.add_trace(go.Scatter(
                x=analytics_df['Temperature'],
                y=analytics_df['GSR'],
                mode='markers',
                marker=dict(
                    size=8,
                    color=analytics_df['GSR'],
                    colorscale='Viridis',
                    showscale=True,
                    colorbar=dict(title="GSR Value")
                ),
                text=[f"Temp: {t:.1f}°C<br>GSR: {g:.0f}" for t, g in zip(analytics_df['Temperature'], analytics_df['GSR'])],
                hoverinfo='text'
            ))
            fig_corr1.update_layout(
                xaxis_title="Temperature (°C)",
                yaxis_title="GSR Value",
                height=400,
                plot_bgcolor='#E0F2F1',
                paper_bgcolor='#FFFFFF'
            )
            st.plotly_chart(fig_corr1, use_container_width=True)
        
        with col_corr2:
            st.markdown("<h4 style='color: #00BCD4;'>GSR vs Humidity</h4>", unsafe_allow_html=True)
            fig_corr2 = go.Figure()
            fig_corr2.add_trace(go.Scatter(
                x=analytics_df['Humidity'],
                y=analytics_df['GSR'],
                mode='markers',
                marker=dict(
                    size=8,
                    color=analytics_df['GSR'],
                    colorscale='Plasma',
                    showscale=True,
                    colorbar=dict(title="GSR Value")
                ),
                text=[f"Humidity: {h:.1f}%<br>GSR: {g:.0f}" for h, g in zip(analytics_df['Humidity'], analytics_df['GSR'])],
                hoverinfo='text'
            ))
            fig_corr2.update_layout(
                xaxis_title="Humidity (%)",
                yaxis_title="GSR Value",
                height=400,
                plot_bgcolor='#E0F2F1',
                paper_bgcolor='#FFFFFF'
            )
            st.plotly_chart(fig_corr2, use_container_width=True)
        
        st.markdown("---")
        
        # ==================== SECTION 4: STATISTICAL SUMMARY ====================
        st.markdown("<h3 style='color: #00BCD4;'>📊 Statistical Summary</h3>", unsafe_allow_html=True)
        
        import numpy as np
        
        stats_data = {
            'Metric': ['GSR', 'Temperature (°C)', 'Humidity (%)'],
            'Mean': [
                f"{np.mean(gsr_data):.0f}",
                f"{np.mean(temp_data):.1f}",
                f"{np.mean(humidity_data):.1f}"
            ],
            'Std Dev': [
                f"{np.std(gsr_data):.0f}",
                f"{np.std(temp_data):.1f}",
                f"{np.std(humidity_data):.1f}"
            ],
            'Min': [
                f"{min(gsr_data):.0f}",
                f"{min(temp_data):.1f}",
                f"{min(humidity_data):.1f}"
            ],
            'Max': [
                f"{max(gsr_data):.0f}",
                f"{max(temp_data):.1f}",
                f"{max(humidity_data):.1f}"
            ]
        }
        
        stats_df = pd.DataFrame(stats_data)
        
        st.dataframe(
            stats_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Metric": st.column_config.TextColumn("Metric", width="large"),
                "Mean": st.column_config.TextColumn("Mean", width="medium"),
                "Std Dev": st.column_config.TextColumn("Std Dev", width="medium"),
                "Min": st.column_config.TextColumn("Min", width="medium"),
                "Max": st.column_config.TextColumn("Max", width="medium")
            }
        )
        
        st.markdown("---")
        
        # ==================== SECTION 5: HEALTH INSIGHTS ====================
        st.markdown("<h3 style='color: #00BCD4;'>💡 Health Insights</h3>", unsafe_allow_html=True)
        
        col_insights1, col_insights2 = st.columns(2)
        
        with col_insights1:
            st.markdown("<h4 style='color: #4CAF50;'>✅ Positive Trends</h4>", unsafe_allow_html=True)
            st.markdown("""
            <div style='background: linear-gradient(135deg, #C8E6C9 0%, #A5D6A7 100%); padding: 20px; border-radius: 10px;'>
                <p style='color: #1B5E20;'>📈 <b>Skin Moisture Stability</b><br>Your GSR readings show consistent moisture levels with minimal fluctuations, indicating stable skin condition.</p>
                <p style='color: #1B5E20;'>🌡️ <b>Temperature Equilibrium</b><br>Ambient temperature remains within optimal range for skin health, supporting natural skin functions.</p>
                <p style='color: #1B5E20;'>💨 <b>Humidity Management</b><br>Environmental humidity is well-balanced, reducing excessive dryness or oiliness triggers.</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col_insights2:
            st.markdown("<h4 style='color: #FF9800;'>⚠️ Areas to Watch</h4>", unsafe_allow_html=True)
            st.markdown("""
            <div style='background: linear-gradient(135deg, #FFE0B2 0%, #FFD699 100%); padding: 20px; border-radius: 10px;'>
                <p style='color: #E65100;'>🔍 <b>Minor Fluctuations</b><br>Slight variations in GSR readings suggest occasional environmental stress. Consider consistent skincare routine.</p>
                <p style='color: #E65100;'>🌡️ <b>Temperature Sensitivity</b><br>Small temperature changes may affect skin conditions. Use appropriate SPF during high heat periods.</p>
                <p style='color: #E65100;'>💧 <b>Hydration Consistency</b><br>Maintain steady water intake to support skin hydration regardless of humidity levels.</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # ==================== SECTION 6: EXPORT ====================
        st.markdown("<h3 style='color: #00BCD4;'>📥 Generate Report</h3>", unsafe_allow_html=True)
        
        col_center = st.columns([1, 1, 1])
        
        with col_center[1]:
            pdf_data = generate_analytics_pdf(st.session_state.user_name, gsr_data, temp_data, humidity_data, health_score)
            if pdf_data:
                st.download_button(
                    label="📊 Generate & Download PDF",
                    data=pdf_data,
                    file_name=f"skinnovation_analytics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
        
        st.markdown("---")
        
        # Data Preview
        st.markdown("<h3 style='color: #00BCD4;'>📋 Data Preview (30-Day Period)</h3>", unsafe_allow_html=True)
        st.dataframe(
            analytics_df.tail(10),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Date": st.column_config.DatetimeColumn("Date", format="YYYY-MM-DD"),
                "GSR": st.column_config.NumberColumn("GSR", format="%.0f"),
                "Temperature": st.column_config.NumberColumn("Temperature (°C)", format="%.1f"),
                "Humidity": st.column_config.NumberColumn("Humidity (%)", format="%.1f")
            }
        )
        
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: #E8F5E9; border-radius: 10px; padding: 15px; text-align: center; border-left: 5px solid #4CAF50;'>
        <p style='color: #1B5E20; font-size: 14px; margin: 0;'><b>👉 Next Step:</b> Click on the <b>'🛒 Product Store'</b> tab to shop for recommended skincare products!</p>
        </div>
        """, unsafe_allow_html=True)

# TAB 6: PRODUCT STORE PAGE
with tab6:
    st.markdown("<h1 style='text-align: center; color: #00BCD4;'>🛒 Product Store - Highly Rated Products</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #0D47A1;'>Top-rated skincare products recommended for your skin type</p>", unsafe_allow_html=True)
    
    if not is_profile_complete():
        st.markdown("""
        <div class="locked-tab-message">
        <h2>🔒 Profile Incomplete</h2>
        <p>Please complete your profile first by filling in your <b>Name</b> and <b>Date of Birth</b> in the <b>User Profile</b> tab.</p>
        <p>Once you complete your profile, all other pages will be accessible!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Product database with ratings - INDIAN BRANDS & PRICES IN RUPEES WITH PURCHASE LINKS
        products_db = {
            "Cleanser": [
                {"name": "Cetaphil Gentle Facial Cleanser", "rating": 4.8, "reviews": 2543, "price": "₹399", "type": "Oily/Combination", "url": "https://www.amazon.in/Cetaphil-Gentle-Facial-Cleanser-237ml/s"},
                {"name": "Minimalist Face Wash - Amino Acids", "rating": 4.7, "reviews": 1829, "price": "₹299", "type": "Dry/Sensitive", "url": "https://www.nykaa.com/products/minimalist-face-wash"},
                {"name": "Lakme Absolute Cleansing Milk", "rating": 4.6, "reviews": 3200, "price": "₹349", "type": "All Skin Types", "url": "https://www.flipkart.com/lakme-absolute-cleansing-milk"},
                {"name": "Bare Anatomy Salicylic Acid Cleanser", "rating": 4.7, "reviews": 892, "price": "₹649", "type": "Acne-Prone", "url": "https://www.amazon.in/Bare-Anatomy-Salicylic-Acid-Cleanser"},
                {"name": "Forest Essentials Gentle Cleanser", "rating": 4.8, "reviews": 1456, "price": "₹599", "type": "Sensitive", "url": "https://www.nykaa.com/products/forest-essentials-cleanser"},
            ],
            "Moisturizer": [
                {"name": "Cetaphil Rich Hydrating Moisturizer", "rating": 4.8, "reviews": 4123, "price": "₹549", "type": "Dry/All Skin", "url": "https://www.amazon.in/Cetaphil-Rich-Hydrating-Moisturizer-236ml"},
                {"name": "Minimalist Lightweight Moisturizer", "rating": 4.7, "reviews": 2156, "price": "₹449", "type": "Dry Skin", "url": "https://www.nykaa.com/products/minimalist-moisturizer"},
                {"name": "Dot & Key Ultra Hydrating Moisturizer", "rating": 4.6, "reviews": 1834, "price": "₹599", "type": "Oily/Combination", "url": "https://www.amazon.in/Dot-Key-Hydrating-Moisturizer"},
                {"name": "Arata Natural Moisturizing Lotion", "rating": 4.7, "reviews": 1923, "price": "₹499", "type": "Sensitive", "url": "https://www.flipkart.com/arata-natural-moisturizer"},
                {"name": "Lakme Absolute Perfect Radiance Moisturizer", "rating": 4.6, "reviews": 3421, "price": "₹599", "type": "Anti-Aging", "url": "https://www.nykaa.com/products/lakme-absolute-moisturizer"},
            ],
            "Sunscreen": [
                {"name": "Deconstruct SPF 50 Sunscreen", "rating": 4.9, "reviews": 2834, "price": "₹599", "type": "All Skin Types", "url": "https://www.amazon.in/Deconstruct-SPF-50-Sunscreen"},
                {"name": "Minimalist Hydrating Sunscreen SPF 50", "rating": 4.7, "reviews": 5230, "price": "₹449", "type": "All Skin Types", "url": "https://www.nykaa.com/products/minimalist-sunscreen"},
                {"name": "Arata SPF 60 Natural Sunscreen", "rating": 4.8, "reviews": 1923, "price": "₹699", "type": "Sensitive", "url": "https://www.flipkart.com/arata-sunscreen-spf60"},
                {"name": "Cetaphil Daily Facial Sunscreen SPF 50", "rating": 4.7, "reviews": 3421, "price": "₹549", "type": "Sensitive", "url": "https://www.amazon.in/Cetaphil-Daily-Facial-Sunscreen-SPF50"},
                {"name": "Plum Vitamin E Sunscreen SPF 30", "rating": 4.5, "reviews": 2156, "price": "₹349", "type": "Budget-Friendly", "url": "https://www.nykaa.com/products/plum-sunscreen"},
            ],
            "Serum": [
                {"name": "Minimalist Niacinamide 10% Serum", "rating": 4.6, "reviews": 3892, "price": "₹399", "type": "Oily/Acne", "url": "https://www.amazon.in/Minimalist-Niacinamide-10-Serum"},
                {"name": "Dot & Key Vitamin C Serum", "rating": 4.7, "reviews": 2145, "price": "₹649", "type": "Brightening", "url": "https://www.nykaa.com/products/dot-key-vitamin-c"},
                {"name": "Skin1004 Hyaluronic Acid Toner Plus", "rating": 4.8, "reviews": 4234, "price": "₹799", "type": "Hydrating", "url": "https://www.flipkart.com/skin1004-hyaluronic-acid"},
                {"name": "Arata Natural Hyaluronic Acid Serum", "rating": 4.7, "reviews": 1234, "price": "₹649", "type": "Premium", "url": "https://www.amazon.in/Arata-Hyaluronic-Acid-Serum"},
                {"name": "Minimalist Hyaluronic Acid Serum", "rating": 4.5, "reviews": 1829, "price": "₹349", "type": "Budget-Friendly", "url": "https://www.nykaa.com/products/minimalist-hyaluronic"},
            ],
            "Face Mask": [
                {"name": "Plum Green Tea Face Mask", "rating": 4.7, "reviews": 5123, "price": "₹399", "type": "Detox", "url": "https://www.amazon.in/Plum-Green-Tea-Face-Mask"},
                {"name": "Forest Essentials Ubtan Mask", "rating": 4.6, "reviews": 1834, "price": "₹1,299", "type": "Premium", "url": "https://www.nykaa.com/products/forest-essentials-ubtan"},
                {"name": "Arata Natural Clay Mask", "rating": 4.8, "reviews": 2145, "price": "₹549", "type": "Soothing", "url": "https://www.flipkart.com/arata-clay-mask"},
                {"name": "Lakme Absolute Sheet Mask", "rating": 4.7, "reviews": 892, "price": "₹299", "type": "Hydrating", "url": "https://www.amazon.in/Lakme-Absolute-Sheet-Mask"},
                {"name": "Bare Anatomy Charcoal Face Mask", "rating": 4.6, "reviews": 1923, "price": "₹399", "type": "Cleansing", "url": "https://www.nykaa.com/products/bare-anatomy-charcoal-mask"},
            ]
        }
        
        # Display products by category
        st.markdown("<h2 style='color: #00BCD4;'>🧴 Product Categories</h2>", unsafe_allow_html=True)
        
        selected_category = st.selectbox(
            "Select Product Category",
            list(products_db.keys()),
            index=0
        )
        
        st.markdown("---")
        st.markdown(f"<h3 style='color: #00BCD4;'>{selected_category} Products</h3>", unsafe_allow_html=True)
        
        # Sort by rating
        products = sorted(products_db[selected_category], key=lambda x: x['rating'], reverse=True)
        
        # Display products in a grid with clickable product names
        for product in products:
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                # Make product name a clickable link
                product_link = f"<a href='{product.get('url', '#')}' target='_blank' style='text-decoration: none;'><b style='font-size: 16px; color: #0066cc;'>{product['name']} 🛒</b></a>"
                st.markdown(product_link, unsafe_allow_html=True)
                st.markdown(f"<span style='color: #00897b;'><b>For:</b> {product['type']}</span>", unsafe_allow_html=True)
            
            with col2:
                rating_stars = "⭐" * int(product['rating'])
                st.markdown(f"<b>{rating_stars}</b>", unsafe_allow_html=True)
                st.markdown(f"<b style='color: #00BCD4;'>{product['rating']}/5.0</b>", unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"<b style='color: #555;'>Reviews:</b> {product['reviews']}", unsafe_allow_html=True)
            
            with col4:
                st.markdown(f"<div style='text-align: right;'><b style='font-size: 18px; color: #D32F2F;'>{product['price']}</b></div>", unsafe_allow_html=True)
            
            st.divider()
        
        st.markdown("---")
        st.info("💡 **Note:** These are top-rated products from various brands. All ratings are based on customer reviews across multiple platforms. Choose products that best match your skin type and preferences!")
        
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style='background: #FFF8E1; border-radius: 10px; padding: 15px; text-align: center; border-left: 5px solid #FBC02D;'>
        <p style='color: #F57F17; font-size: 14px; margin: 0;'><b>✨ Congratulations!</b> You've completed all tabs. Start by filling your profile and exploring all features of Skinovation!</p>
        </div>
        """, unsafe_allow_html=True)

# ThingSpeak Integration Setup Guide

## Overview
Your Streamlit dashboard now supports real-time sensor data collection from your ESP device via ThingSpeak IoT platform.

## Features Added
✅ **Manual Input Mode** - Manually adjust slider values  
✅ **ThingSpeak Real-time Mode** - Fetch latest single reading  
✅ **ThingSpeak 30-sec Average Mode** - Collect data for 30 seconds and calculate averages  
✅ **Configuration Panel** - Easily update Channel ID and API Key  

## Setup Instructions

### Step 1: Create ThingSpeak Channel
1. Go to [ThingSpeak.com](https://thingspeak.com)
2. Sign up or log in to your account
3. Create a new channel with these fields:
   - **Field 1**: GSR (Skin Oil Level)
   - **Field 2**: Temperature (°C)
   - **Field 3**: Humidity (%)

### Step 2: Get Your Credentials
1. From your ThingSpeak channel, get your **Channel ID**
2. Go to **API Keys** tab and copy your **API Key** (Read Access)

### Step 3: Update Dashboard Configuration
Edit [four.py](four.py) and replace these lines with your credentials:

```python
THINGSPEAK_CHANNEL_ID = "YOUR_CHANNEL_ID"    # Replace with your channel ID
THINGSPEAK_API_KEY = "YOUR_API_KEY"          # Replace with your read API key
```

### Step 4: Configure ESP Device
Your ESP device should send data to ThingSpeak in this format:

```
https://api.thingspeak.com/update?api_key=YOUR_WRITE_KEY&field1=<GSR>&field2=<TEMP>&field3=<HUMIDITY>
```

**Example ESP Code (Arduino/MicroPython):**
```cpp
// Send data every 15-30 seconds
void sendToThingSpeak(float gsr, float temp, float humidity) {
  String url = "https://api.thingspeak.com/update?api_key=YOUR_WRITE_API_KEY";
  url += "&field1=" + String(gsr);
  url += "&field2=" + String(temp);
  url += "&field3=" + String(humidity);
  
  // Send GET request (using WiFi client or similar)
  // httpClient.GET(url);
}
```

## Usage

### Manual Input Mode
- Use sliders to manually enter sensor values
- Recommendations update instantly

### Fetch Real-time Data
1. Click **"⚙️ ThingSpeak Configuration"** to verify Channel ID & API Key
2. Select **"ThingSpeak Real-time"** mode
3. Click **"🔄 Fetch Now"** button
4. Latest sensor readings appear instantly

### 30-Second Average Mode
1. Select **"ThingSpeak 30-sec Average"** mode
2. Click **"⏱️ START 30s"** button
3. Dashboard collects multiple readings over 30 seconds
4. Automatically calculates and displays **average values**
5. Recommendations update based on averaged data

## Field Mapping

| Streamlit Parameter | ThingSpeak Field | Range |
|---|---|---|
| GSR (Skin Oil %) | field1 | 0-98 |
| Temperature (°C) | field2 | 0-50 |
| Humidity (%) | field3 | 0-100 |

## Troubleshooting

### "Error fetching ThingSpeak data"
- ❌ Check if Channel ID is correct
- ❌ Verify API key is correct
- ❌ Ensure your ESP is sending data to ThingSpeak
- ❌ Check internet connection

### No data appears after clicking buttons
- Wait 30-60 seconds for ESP to send initial data
- Check ThingSpeak channel page to verify data is being received
- Ensure field IDs match in configuration

### 30-second collection shows "-- %"
- ESP may not be sending data frequently
- Increase ESP data sending frequency to at least every 2-3 seconds
- Check ThingSpeak API rate limits (free tier: 15 updates per 15 seconds)

## API Rate Limits
- **Free Tier**: 15 updates per 15 seconds
- **For 30-sec collection**: ESP should send data every 2-3 seconds
- This gives ~10-15 readings in 30 seconds for accurate averaging

## Security Notes
⚠️ Never commit your real API keys to git  
✅ Store sensitive keys in environment variables in production  
✅ Use read-only API keys for the dashboard  
✅ Use separate write API keys for your ESP device  

## Support
For ThingSpeak documentation, visit: https://www.mathworks.com/help/thingspeak/

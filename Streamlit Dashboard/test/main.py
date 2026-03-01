import network
import time
from machine import Pin, ADC
import dht
import urequests as requests

# Blue onboard LED
led = Pin(2, Pin.OUT)
led.value(0)

# WiFi
SSID = "69696969"
PASSWORD = "12345678"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.config(pm = 0xa11140)   # KEEP WIFI ALIVE

def connect_wifi():
    if wlan.isconnected():
        return True
    wlan.connect(SSID, PASSWORD)
    for _ in range(20):
        if wlan.isconnected():
            return True
        time.sleep(1)
    return False

connect_wifi()
time.sleep(5)

# ThingSpeak
API_KEY = "EZJ8FL1GHTIOHNV2"
URL = "http://api.thingspeak.com/update"

# Sensors
gsr = ADC(Pin(34))
gsr.atten(ADC.ATTN_11DB)
gsr.width(ADC.WIDTH_12BIT)

dht_sensor = dht.DHT22(Pin(4))

print("Device running on battery")

while True:
    try:
        if not wlan.isconnected():
            connect_wifi()

        gsr_val = gsr.read()
        dht_sensor.measure()
        temp = dht_sensor.temperature()
        hum = dht_sensor.humidity()

        url = f"{URL}?api_key={API_KEY}&field1={gsr_val}&field2={temp}&field3={hum}"
        r = requests.get(url)
        r.close()

        # heartbeat
        led.value(1)
        time.sleep(0.2)
        led.value(0)

    except Exception as e:
        print("Error:", e)

    time.sleep(15)

import streamlit as st
import requests
import math
import folium
from streamlit.components.v1 import html
from datetime import datetime, timedelta

# API Key
OPENWEATHERMAP_API_KEY = "dce3bdf718a5cad17c786f9438bd7c70"

st.set_page_config(page_title="Green Journey Advisor", layout="wide", page_icon="🌍")

# ---- Helper Functions ----
def normalize_location(name):
    return name.strip().title()

def get_lat_lon(location):
    location = normalize_location(location)
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": location, "format": "json", "limit": 1}
    headers = {"User-Agent": "GreenJourneyApp/1.0"}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        data = response.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        print("Geocoding error:", e)
    return None, None

def get_weather_and_time(lat, lon):
    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHERMAP_API_KEY}&units=metric"
        response = requests.get(url, timeout=10)
        data = response.json()
        if "main" in data:
            weather = data["weather"][0]["description"].title()
            temp = data["main"]["temp"]
            timezone_offset = data.get("timezone", 0)
            local_time = datetime.utcnow() + timedelta(seconds=timezone_offset)
            return f"{weather}, {temp}°C", local_time.strftime('%Y-%m-%d %H:%M:%S')
    except Exception as e:
        print("Weather/time error:", e)
    return "Unavailable", "Unavailable"

def get_osrm_data(lat1, lon1, lat2, lon2):
    try:
        url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
        response = requests.get(url, timeout=10)
        data = response.json()
        if data and data["routes"]:
            route = data["routes"][0]
            return route["distance"] / 1000, route["duration"] / 3600  # in km and hours
    except Exception as e:
        print("OSRM error:", e)
    return None, None

def plot_map(lat1, lon1, lat2, lon2):
    m = folium.Map(location=[(lat1 + lat2) / 2, (lon1 + lon2) / 2], zoom_start=6)
    folium.Marker([lat1, lon1], popup="Start", tooltip="Start").add_to(m)
    folium.Marker([lat2, lon2], popup="Destination", tooltip="Destination").add_to(m)
    folium.PolyLine([[lat1, lon1], [lat2, lon2]], color="green", weight=3).add_to(m)
    return m._repr_html_()

def estimate_cost(distance, mode):
    rates = {
        "Walk": 0,
        "Bike": 0,
        "Electric Car": 0.05,
        "Train": 0.1,
        "Flight": 0.25,
        "Bus": 0.08,
    }
    return distance * rates.get(mode, 0)

def get_mode_tip(mode):
    tips = {
        "Walk": "🚶 Great for short distances and the planet!",
        "Bike": "🚲 Zero emissions and healthy for you!",
        "Electric Car": "⚡ Charge efficiently and reduce emissions.",
        "Train": "🚆 Efficient for long journeys and less impact than flights.",
        "Flight": "✈️ Only use when absolutely necessary.",
        "Bus": "🚌 Affordable and more eco than a car.",
    }
    return tips.get(mode, "")

def get_average_speed(mode):
    speeds = {
        "Walk": 5,
        "Bike": 15,
        "Electric Car": 60,
        "Train": 90,
        "Flight": 800,
        "Bus": 50,
    }
    return speeds.get(mode, 50)

# ---- Streamlit UI ----
st.title("🌿 Green Journey Advisor")
st.markdown("Plan your eco-friendly journey and save the planet 🌍")

if "data_ready" not in st.session_state:
    st.session_state["data_ready"] = False

from_location = st.text_input("Enter starting point", key="from_input")
to_location = st.text_input("Enter destination", key="to_input")

if st.button("Plan My Journey"):
    lat1, lon1 = get_lat_lon(from_location)
    lat2, lon2 = get_lat_lon(to_location)
    if None in (lat1, lon1, lat2, lon2):
        st.error("❌ Could not determine one or both locations. Try a nearby city.")
        st.session_state["data_ready"] = False
    else:
        st.session_state["lat1"], st.session_state["lon1"] = lat1, lon1
        st.session_state["lat2"], st.session_state["lon2"] = lat2, lon2
        st.session_state["data_ready"] = True

if st.session_state["data_ready"]:
    lat1, lon1 = st.session_state["lat1"], st.session_state["lon1"]
    lat2, lon2 = st.session_state["lat2"], st.session_state["lon2"]
    distance, base_duration = get_osrm_data(lat1, lon1, lat2, lon2)
    if not distance:
        distance = math.sqrt((lat2 - lat1)**2 + (lon2 - lon1)**2) * 111
        base_duration = distance / 50

    st.success(f"📏 **Distance:** {distance:.2f} km")

    weather1, time1 = get_weather_and_time(lat1, lon1)
    weather2, time2 = get_weather_and_time(lat2, lon2)

    st.markdown(f"🌦 **Weather in {normalize_location(from_location)}:** {weather1}")
    st.markdown(f"🕓 **Local time in {normalize_location(from_location)}:** {time1}")
    st.markdown(f"🌦 **Weather in {normalize_location(to_location)}:** {weather2}")
    st.markdown(f"🕓 **Local time in {normalize_location(to_location)}:** {time2}")

    mode = st.radio("Select your mode of travel", ["Walk", "Bike", "Electric Car", "Train", "Flight", "Bus"], key="mode_select", horizontal=True)
    speed = get_average_speed(mode)
    adjusted_duration = distance / speed
    emission_rates = {
        "Walk": 0.0,
        "Bike": 0.0,
        "Electric Car": 0.05,
        "Train": 0.06,
        "Flight": 0.18,
        "Bus": 0.08,
    }
    emission = distance * emission_rates.get(mode, 0)
    baseline_emission = distance * 0.2
    saved = baseline_emission - emission
    cost = estimate_cost(distance, mode)

    st.markdown(f"🕓 **Time Estimate ({mode}):** {adjusted_duration:.1f} hours")
    st.markdown(f"🌱 **Estimated CO₂ Emitted:** {emission:.2f} kg")
    st.markdown(f"♻️ **CO₂ Saved vs Petrol Car:** {saved:.2f} kg")
    st.markdown(f"💰 **Estimated Travel Cost:** ${cost:.2f}")
    st.markdown(f"💡 **Suggestion:** {get_mode_tip(mode)}")

    html(plot_map(lat1, lon1, lat2, lon2), height=500)

    st.markdown("### 🗺️ Suggested Modes Based on Distance")
    if distance <= 2:
        st.info("✅ Walk or Bike is best for short trips.")
    elif distance <= 20:
        st.info("✅ Consider Bike, Bus, or Electric Car.")
    elif distance <= 300:
        st.info("✅ Train or Electric Car is efficient.")
    else:
        st.info("✈️ Flight may be necessary, but Train is greener!")

    st.markdown("### ✍️ User Feedback")
    feedback = st.text_area("Share your thoughts or suggestions:")
    if st.button("Submit Feedback"):
        st.success("✅ Thanks for your feedback! 🌿")

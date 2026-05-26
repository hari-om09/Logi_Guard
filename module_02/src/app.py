import os
import math
import joblib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="LogiGuard Spatial Intelligence API", version="1.0")

# Enable CORS so your frontend (HTML/JS) can securely talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Load the AI Hotspots into memory when the server starts
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model_path = os.path.join(base_dir, 'models', 'spatial_hotspots.pkl')

try:
    hotspots = joblib.load(model_path)
    print(f"✅ Loaded {len(hotspots)} AI Hotspots into memory.")
except Exception as e:
    print(f"⚠️ Warning: Could not load hotspots. Run train_spatial.py first! Error: {e}")
    hotspots = []

# 2. Define the input data structure
class LocationRequest(BaseModel):
    latitude: float
    longitude: float

# 3. Helper Function: Calculate real Earth distance in Kilometers
def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0 # Earth radius in kilometers
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

# 4. The Core API Endpoint
@app.post("/api/v1/calculate-risk")
def calculate_spatial_risk(request: LocationRequest):
    user_lat = request.latitude
    user_lng = request.longitude
    
    min_distance = float('inf')
    
    # Find the distance to the closest known Red Zone
    for spot in hotspots:
        dist = calculate_haversine_distance(user_lat, user_lng, spot['lat'], spot['lng'])
        if dist < min_distance:
            min_distance = dist

    # 5. The Business Logic (Geofencing Rules)
    # If within 2km of the hotspot center -> RED ZONE
# 5. The Business Logic (Geofencing Rules)
    # Match the AI: If within 1km of the hotspot center -> RED ZONE
# Match the AI: If within 300 meters (0.3 km) -> RED ZONE
    if min_distance <= 0.3:
        return {
            "status": "RED_ZONE",
            "risk_score": 95,
            "surcharge": 250.00,
            "cod_allowed": False,
            "message": "CRITICAL RISK: Address located inside a hyper-targeted 300m fraud hotspot. Cash on Delivery disabled.",
            "distance_to_hotspot_km": round(min_distance, 3)
        }
    
    # If within 1km (borderline area) -> YELLOW ZONE
    elif min_distance <= 1.0:
        return {
            "status": "YELLOW_ZONE",
            "risk_score": 60,
            "surcharge": 50.00,
            "cod_allowed": True,
            "message": "MODERATE RISK: Address is within 1km of a high-risk block. Standard security protocols apply.",
            "distance_to_hotspot_km": round(min_distance, 3)
        }
    
    # If further than 5km -> GREEN ZONE
    else:
        return {
            "status": "GREEN_ZONE",
            "risk_score": 10,
            "surcharge": 0.00,
            "cod_allowed": True,
            "message": "SAFE: Address is in a historically secure logistics zone.",
            "distance_to_hotspot_km": round(min_distance, 2)
        }
# Add this right above: if __name__ == "__main__":
@app.get("/api/v1/hotspots")
def get_all_hotspots():
    return {"hotspots": hotspots}

if __name__ == "__main__":
    import uvicorn
    # Runs the server on port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
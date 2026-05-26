from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import joblib
import numpy as np
import uvicorn
import os

print("--- LogiGuard: Behavioral Analysis Engine (FastAPI) ---")

app = FastAPI(title="LogiGuard Behavioral Analysis")

# CORS allows the React/HTML frontend to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# 1. DYNAMIC MODEL LOADING
# ==========================================
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model_path = os.path.join(base_dir, 'data', 'processed', 'logiguard_rf_model.pkl')

print("Loading LogiGuard XG BOOST Engine...")
try:
    rf_model = joblib.load(model_path)
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"🚨 Error loading model: {e}")
    rf_model = None

# ==========================================
# 2. REQUEST/RESPONSE MODELS
# ==========================================
class FraudPredictionRequest(BaseModel):
    mouse_trajectory: List[float]
    price_sequence: List[float]
    time_sequence: List[float]

class FraudPredictionResponse(BaseModel):
    status: str
    fraud_probability: float
    is_fraud: bool
    extracted_features: dict

# ==========================================
# 3. API ENDPOINTS
# ==========================================

@app.post("/predict", response_model=FraudPredictionResponse)
async def predict_fraud(request_data: FraudPredictionRequest):
    """
    This endpoint listens for POST requests from the frontend.
    It expects JSON data containing simulated raw mouse and transaction data.
    """
    try:
        if rf_model is None:
            return {
                "status": "error",
                "fraud_probability": 0,
                "is_fraud": False,
                "extracted_features": {}
            }
        
        # Convert to NumPy arrays
        raw_mouse = np.array(request_data.mouse_trajectory)
        raw_price = np.array(request_data.price_sequence)
        raw_time = np.array(request_data.time_sequence)
        
        # Filter out the padding tokens
        valid_mouse = raw_mouse[raw_mouse != 900]
        valid_price = raw_price[raw_price != 1600]
        valid_time = raw_time[raw_time != 1600]
        
        # --- BEHAVIORAL FEATURE EXTRACTION ---
        mouse_moves = len(valid_mouse)
        unique_patches = len(np.unique(valid_mouse))
        patch_diversity = unique_patches / mouse_moves if mouse_moves > 0 else 0
        
        total_price = np.sum(valid_price) if len(valid_price) > 0 else 0
        max_price = np.max(valid_price) if len(valid_price) > 0 else 0
        
        total_time = np.sum(valid_time) if len(valid_time) > 0 else 0
        avg_time = np.mean(valid_time) if len(valid_time) > 0 else 0
        
        # Format the features for the Random Forest
        features = np.array([[mouse_moves, unique_patches, patch_diversity, 
                              total_price, max_price, total_time, avg_time]])
        
        # Make the prediction
        fraud_prob = rf_model.predict_proba(features)[0][1]
        is_fraud = bool(fraud_prob > 0.50)
        
        return {
            "status": "success",
            "fraud_probability": round(fraud_prob * 100, 2),
            "is_fraud": is_fraud,
            "extracted_features": {
                "mouse_moves": int(mouse_moves),
                "total_price": float(total_price),
                "total_time_seconds": float(total_time)
            }
        }

    except Exception as e:
        return {
            "status": "error",
            "fraud_probability": 0,
            "is_fraud": False,
            "extracted_features": {"error": str(e)}
        }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "LogiGuard Behavioral Analysis",
        "model_loaded": rf_model is not None
    }

if __name__ == "__main__":
    # Use environment variable for port, default to 5001
    import os
    port = int(os.getenv('MODULE1_PORT', 5001))
    print(f"🚀 LogiGuard API is running on http://0.0.0.0:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
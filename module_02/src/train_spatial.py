import os
import pandas as pd
import numpy as np
from sklearn.cluster import DBSCAN
import joblib

def train_spatial_model():
    print("🚀 Starting Phase 2: Spatial ML Engine...")
    
    # 1. Setup paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_dir, 'data', 'processed', 'sp_spatial_data.csv')
    model_dir = os.path.join(base_dir, 'models')
    os.makedirs(model_dir, exist_ok=True)
    
    # 2. Load the cleaned data
    print("Loading spatial data...")
    df = pd.read_csv(data_path)
    
    # 3. Filter only the risky orders (Canceled / Unavailable)
    # We want to find clusters of WHERE things go wrong
    risk_df = df[df['is_risk'] == 1].copy()
    print(f"Analyzing {len(risk_df)} high-risk delivery locations...")
    
    # 4. Extract coordinates and convert to radians for real-world Earth distance (Haversine)
    coords = risk_df[['geolocation_lat', 'geolocation_lng']].to_numpy()
    coords_radians = np.radians(coords)
    
    # 5. Configure DBSCAN Algorithm
    # epsilon = 2km in radians (earth radius = 6371 km)
    # min_samples = 15 (Need at least 15 failed deliveries in a 2km radius to be a Hotspot)
   # 1km radius (shrinking the net so clusters don't overlap into a mega-cluster)
    # min_samples = 4 (If 4 packages fail within just 1km, it's a hotspot)
    # 300 meters (0.3 km) radius for hyper-targeted block-level fraud
    # min_samples = 3 (3 failures within 300m is highly suspicious)
    epsilon = 0.3 / 6371.0 
    
    print("Training DBSCAN Clustering Model to detect street-level Red Zones...")
    db = DBSCAN(eps=epsilon, min_samples=3, algorithm='ball_tree', metric='haversine')
    db.fit(coords_radians)
    
    # 6. Extract the clusters
    risk_df['cluster'] = db.labels_
    
    # -1 means "noise" (a random canceled order not part of a bigger pattern). 
    # We only care about actual dense clusters (0, 1, 2, etc.)
    hotspots = risk_df[risk_df['cluster'] != -1]
    
    num_clusters = hotspots['cluster'].nunique()
    print(f"🔥 AI discovered {num_clusters} high-risk 'Red Zone' Hotspots across Brazil!")
    
    # 7. Calculate the center (centroid) of each hotspot so our API can check distances later
    hotspot_centers = []
    for cluster_id in range(num_clusters):
        cluster_points = hotspots[hotspots['cluster'] == cluster_id]
        center_lat = cluster_points['geolocation_lat'].mean()
        center_lng = cluster_points['geolocation_lng'].mean()
        
        # Save the exact coordinates of the danger zone
        hotspot_centers.append({
            'cluster_id': cluster_id,
            'lat': center_lat, 
            'lng': center_lng, 
            'radius_km': 2.0 # The danger radius we defined
        })
    
    # 8. Save the Hotspots for the FastAPI Backend
    model_path = os.path.join(model_dir, 'spatial_hotspots.pkl')
    joblib.dump(hotspot_centers, model_path)
    
    print("\n" + "="*50)
    print("✅ SPATIAL MODEL TRAINING COMPLETE")
    print("="*50)
    print(f"Saved {num_clusters} hotspot centroids to disk.")

if __name__ == "__main__":
    train_spatial_model()
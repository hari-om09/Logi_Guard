import os
import pandas as pd

def build_spatial_dataset():
    print("🚀 Starting Module 2 Data Pipeline...")
    
    # Define paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_dir = os.path.join(base_dir, 'data', 'raw')
    processed_dir = os.path.join(base_dir, 'data', 'processed')
    
    # Ensure processed directory exists
    os.makedirs(processed_dir, exist_ok=True)

    print("Loading Olist datasets...")
    orders = pd.read_csv(os.path.join(raw_dir, 'olist_orders_dataset.csv'))
    customers = pd.read_csv(os.path.join(raw_dir, 'olist_customers_dataset.csv'))
    geo = pd.read_csv(os.path.join(raw_dir, 'olist_geolocation_dataset.csv'))

    print("Fixing geolocation duplicates (averaging coordinates per zip code)...")
    geo_grouped = geo.groupby('geolocation_zip_code_prefix').agg({
        'geolocation_lat': 'mean',
        'geolocation_lng': 'mean'
    }).reset_index()

    print("Merging Orders -> Customers -> Coordinates...")
    df_merged = pd.merge(orders, customers, on='customer_id', how='inner')
    df_final = pd.merge(
        df_merged, 
        geo_grouped, 
        left_on='customer_zip_code_prefix', 
        right_on='geolocation_zip_code_prefix', 
        how='inner'
    )

    print("Generating Risk Labels...")
    # Label 1 (Fraud/Risk) if canceled or unavailable. Label 0 (Safe) if delivered.
    df_final['is_risk'] = df_final['order_status'].apply(
        lambda x: 1 if x in ['canceled', 'unavailable'] else 0
    )

    # Filter for just São Paulo State (SP) to keep our map focused and processing fast
    print("Processing entire country of Brazil...")

    # Keep only the columns necessary for the Spatial ML Model
    ml_data = df_final[['customer_id', 'geolocation_lat', 'geolocation_lng', 'is_risk']]

    # Save to processed folder
    output_path = os.path.join(processed_dir, 'sp_spatial_data.csv')
    ml_data.to_csv(output_path, index=False)
    
    print("\n" + "="*50)
    print("✅ DATA PIPELINE COMPLETE")
    print("="*50)
    print(f"Total São Paulo Deliveries: {len(ml_data)}")
    print(f"Total High-Risk Hotspot Deliveries: {ml_data['is_risk'].sum()}")
    print(f"Cleaned dataset saved to: {output_path}")

if __name__ == "__main__":
    build_spatial_dataset()
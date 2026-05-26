import os
import numpy as np
from dataset import MMBTDataset
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
from imblearn.over_sampling import SMOTE
import xgboost as xgb
import joblib

def extract_features(dataset):
    print("Extracting advanced behavioral features for Model Comparison...")
    features = []
    labels = []
    
    for i in range(len(dataset)):
        data = dataset[i]
        mouse = data['mouse'].numpy()
        price = data['price'].numpy()
        time = data['time'].numpy()
        label = data['label'].item()
        
        valid_mouse = mouse[mouse != 900]
        valid_price = price[price != 1600]
        valid_time = time[time != 1600]
        
        # --- BASE BEHAVIORAL FEATURES ---
        mouse_moves = len(valid_mouse)
        unique_patches = len(np.unique(valid_mouse))
        patch_diversity = unique_patches / mouse_moves if mouse_moves > 0 else 0
        
        total_price = np.sum(valid_price) if len(valid_price) > 0 else 0
        max_price = np.max(valid_price) if len(valid_price) > 0 else 0
        total_time = np.sum(valid_time) if len(valid_time) > 0 else 0
        avg_time = np.mean(valid_time) if len(valid_time) > 0 else 0
        
        # --- NEW ADVANCED KINEMATIC FEATURES ---
        # 1. Hesitation (Max Pause): Bots don't hesitate. Humans stop to read.
        max_time_pause = np.max(valid_time) if len(valid_time) > 0 else 0
        
        # 2. Velocity (Moves per second): Bots move at impossible speeds.
        moves_per_second = mouse_moves / total_time if total_time > 0 else 0
        
        # 3. Spending Rate ($ per second): Bots spend huge amounts instantly.
        price_per_second = total_price / total_time if total_time > 0 else 0
        
        row = [
            mouse_moves, unique_patches, patch_diversity, 
            total_price, max_price, total_time, avg_time,
            max_time_pause, moves_per_second, price_per_second
        ]
        features.append(row)
        labels.append(label)
        
    return np.array(features), np.array(labels)

def run_model_arena():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_dir, 'data', 'processed', 'logiguard_rf_model.pkl')
    
    # 1. Load Data
    full_dataset = MMBTDataset(data_path)
    X, y = extract_features(full_dataset)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # 2. Apply SMOTE
    print("\nApplying SMOTE to balance the dataset...")
    smote = SMOTE(random_state=42)
    X_train_smote, y_train_smote = smote.fit_resample(X_train, y_train)
    
    # 3. Train Upgraded Random Forest
    print("Training Model 1: Tuned Random Forest...")
    rf_model = RandomForestClassifier(
        n_estimators=200,         # Double the trees
        max_depth=15,             # Prevent overfitting by limiting tree depth
        class_weight='balanced',  # Give extra mathematical weight to the fraud class
        random_state=42, 
        n_jobs=-1
    )
    rf_model.fit(X_train_smote, y_train_smote)
    
    # 4. Train Upgraded XGBoost (Gradient Boosting)
    print("Training Model 2: Tuned XGBoost...")
    xgb_model = xgb.XGBClassifier(
        n_estimators=200,         # Double the trees 
        max_depth=5,              # Shallow trees prevent memorizing the data
        learning_rate=0.05,       # Slower learning rate for better generalization
        subsample=0.8,            # Train each tree on a random 80% of data (prevents overfitting)
        colsample_bytree=0.8,     # Use a random 80% of features per tree
        random_state=42, 
        eval_metric='logloss'
    )
    xgb_model.fit(X_train_smote, y_train_smote)
    
    # 5. Evaluate Both Models
    print("\n" + "="*50)
    print("🏆 LOGIGUARD MODEL ARENA RESULTS 🏆")
    print("="*50)
    
    # Random Forest Results
    rf_pred = rf_model.predict(X_test)
    rf_auc = roc_auc_score(y_test, rf_model.predict_proba(X_test)[:, 1])
    print(f"\n[1] TUNED RANDOM FOREST:")
    print(f"Accuracy: {accuracy_score(y_test, rf_pred)*100:.2f}% | AUC: {rf_auc:.4f}")
    print(classification_report(y_test, rf_pred))
    
    # XGBoost Results
    xgb_pred = xgb_model.predict(X_test)
    xgb_auc = roc_auc_score(y_test, xgb_model.predict_proba(X_test)[:, 1])
    print(f"\n[2] TUNED XGBOOST (Gradient Boosting):")
    print(f"Accuracy: {accuracy_score(y_test, xgb_pred)*100:.2f}% | AUC: {xgb_auc:.4f}")
    print(classification_report(y_test, xgb_pred))
    
    # Save the XGBoost model so we have both available
    joblib.dump(xgb_model, os.path.join(base_dir, 'data', 'processed', 'logiguard_xgb_model.pkl'))
    print("\nBoth models successfully evaluated. Upgraded XGBoost saved to disk.")

if __name__ == "__main__":
    run_model_arena()
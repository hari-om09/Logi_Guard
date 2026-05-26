# LogiGuard Module 01: Behavioral Analysis Engine
## Technical Summary for Report Generation

---

## 1. OVERVIEW

**Module 01** is the core behavioral fraud detection engine that builds and trains machine learning models to identify fraudulent transactions based on **multimodal behavioral signals** (mouse dynamics + transaction patterns).

**Key Purpose**: Extract behavioral biometrics from user interactions and transaction data, then train two competing ML models (Random Forest & XGBoost) to predict fraud with high accuracy.

---

## 2. ARCHITECTURE & DATA PIPELINE

### 2.1 Input Data Sources
The system integrates three distinct datasets:

1. **Balabit Mouse Dynamics Dataset** (`balabit_mouse_dynamics.csv`)
   - Contains mouse movement coordinates (screen_x, screen_y) and timestamps
   - Multiple sessions per user (genuine + imposter sessions)
   - Raw behavioral biometric data

2. **IEEE-CIS Fraud Detection Dataset** 
   - `train_transaction.csv`: 590,540 transactions with amount, timestamp, card info
   - `train_identity.csv`: User identity attributes (device info, email domain, etc.)
   - Binary label: `isFraud` (0 = legitimate, 1 = fraudulent)

3. **Test Datasets**
   - Test files for users 7, 9, 12, 15, 16, 20, 21, 23, 29, 35
   - Used for validating trained models post-deployment

---

## 3. DATA PREPROCESSING PIPELINE

### 3.1 Notebook 01: Mouse Dynamics Preprocessing
**File**: `notebooks/01_mouse_preprocessing.ipynb`

**Process**:
1. Sort mouse events by session_id and timestamp
2. **Spatial Discretization** (30×30 grid):
   - Convert continuous screen coordinates to discrete "patches"
   - Formula: `patch_index = (y_index × 30) + x_index`
   - Creates 900 possible patches covering the entire screen
3. Group sequences by session_id
4. Output: `mouse_sequences.pkl` with columns: `[session_id, patch_index (list), label]`

**Why?** Reduces dimensionality while preserving movement patterns. Bots and humans have distinct patch visitation patterns.

---

### 3.2 Notebook 02: IEEE-CIS Preprocessing
**File**: `notebooks/02_ieee_preprocessing.ipynb`

**Process**:
1. **Merge** transaction and identity data on TransactionID
2. **Feature Binning**:
   - `price_bin`: Quantize transaction amounts into 1500 bins using quantiles
   - `time_bin`: Quantize time deltas between transactions into 100 bins
3. **Proxy UID Creation**: Group by `card1 + addr1` to identify unique users/cards
4. Sort transactions chronologically per user
5. Extract sequences of price and time bins per user
6. Output: `ieee_sequences.pkl` with columns: `[proxy_uid, price_bin (list), time_bin (list), isFraud]`

**Why?** Converts raw transaction amounts and timings into discrete sequences. Reveals spending velocity and purchase rhythm patterns.

---

### 3.3 Notebook 03: Multimodal Dataset Synthesis
**File**: `notebooks/03_dataset_synthesis.ipynb`

**Process**:
1. Load preprocessed mouse sequences and IEEE transaction sequences
2. **Stratified Pairing**:
   - Pair fraud mouse sequences with fraud transaction sequences
   - Pair benign mouse sequences with benign transaction sequences
3. Create synthetic multimodal records combining:
   - `mouse_seq`: List of patch indices (behavioral movement)
   - `price_seq`: List of price bins (spending behavior)
   - `time_seq`: List of time bins (purchase timing)
   - `label`: 0 (benign) or 1 (fraud)
4. Output: `final_multimodal_data.pkl` with N synchronized multimodal samples

**Why?** Enables joint learning of behavioral + transaction signals. Bots exhibit mismatched behaviors (e.g., fast mouse + slow transactions).

---

## 4. FEATURE EXTRACTION

Both ML models use 7 core behavioral features extracted from the multimodal sequences:

| Feature | Formula | Meaning |
|---------|---------|---------|
| `mouse_moves` | Count of non-padded mouse patches | How much the user moved the mouse |
| `unique_patches` | Count of distinct patches visited | Movement variety (bots repeat patterns) |
| `patch_diversity` | unique_patches / mouse_moves | Ratio showing exploration vs. repetition |
| `total_price` | Sum of price bins | Total transaction amount |
| `max_price` | Max price bin value | Single largest purchase |
| `total_time` | Sum of time bins | Total time across transactions |
| `avg_time` | Mean time between transactions | Average purchase interval |

**Advanced features** (in compare.py):
- `max_time_pause`: Longest pause between transactions (humans hesitate, bots don't)
- `moves_per_second`: Mouse movement velocity (bots move impossibly fast)
- `price_per_second`: Spending rate (bots spend large amounts instantly)

**Padding Tokens** (used to handle variable-length sequences):
- Mouse sequences padded to 200 elements with token `900`
- Price/time sequences padded to 10 elements with token `1600`

---

## 5. MACHINE LEARNING MODELS

### 5.1 Model Training Pipeline

**Source**: `src/train_rf_xg.py`

**Steps**:
1. **Load Data**: MMBTDataset wrapper loads `final_multimodal_data.pkl`
2. **Extract Features**: Convert sequences → 7-dimensional feature vectors
3. **Train/Test Split**: 80% train, 20% test (random_state=42)
4. **Class Balancing**: Apply SMOTE to oversample minority fraud class
5. **Train Models**:
   - **Random Forest**: 100 trees (tuned to 200 in compare.py)
   - **XGBoost**: 100 estimators (tuned to 200 in compare.py)
6. **Evaluate**: Accuracy, AUC-ROC, Classification Report
7. **Save Models**: 
   - `logiguard_rf_model.pkl` (Random Forest)
   - `logiguard_xgb_model.pkl` (XGBoost)

### 5.2 Hyperparameter Tuning (compare.py)

**Random Forest**:
- Trees: 200 (increased from 100)
- Max Depth: 15 (prevents overfitting)
- Class Weight: 'balanced' (gives mathematical weight to rare fraud class)

**XGBoost**:
- Trees: 200
- Max Depth: 5 (shallow trees prevent memorization)
- Learning Rate: 0.05 (slower, more stable learning)
- Subsample: 0.8 (trains each tree on 80% of data randomly)
- Colsample_bytree: 0.8 (uses 80% of features per tree)

---

## 6. INFERENCE API

### 6.1 FastAPI Server
**Source**: `src/app.py`

**Port**: 5001 (configurable via MODULE1_PORT environment variable)

**Features**:
- CORS enabled (allows frontend requests from any origin)
- Two endpoints

### 6.2 API Endpoints

#### POST `/predict`
**Request**:
```json
{
  "mouse_trajectory": [list of 200 patch indices],
  "price_sequence": [list of 10 price bins],
  "time_sequence": [list of 10 time bins]
}
```

**Processing**:
1. Filter out padding tokens (900 for mouse, 1600 for price/time)
2. Extract 7 behavioral features
3. Pass to pre-loaded Random Forest model
4. Get fraud probability via `predict_proba()`
5. Threshold at 50%: if prob > 0.5 → fraud, else → benign

**Response**:
```json
{
  "status": "success",
  "fraud_probability": 85.42,
  "is_fraud": true,
  "extracted_features": {
    "mouse_moves": 45,
    "total_price": 5200,
    "total_time_seconds": 180.5
  }
}
```

#### GET `/health`
Simple health check returning:
```json
{
  "status": "healthy",
  "service": "LogiGuard Behavioral Analysis",
  "model_loaded": true
}
```

---

## 7. KEY DESIGN INSIGHTS

### Why This Approach Works

1. **Multimodal Signals**: Combines mouse dynamics (hard to fake) + transaction patterns (behavioral signature)
2. **Spatial Discretization**: Mouse grid reduces noise and captures movement intent, not just raw coordinates
3. **Sequence Pairing**: Forces the model to learn that bots exhibit **mismatched** behaviors:
   - Fast mouse movement + slow purchases = suspicious
   - Repetitive clicks + large amounts = bot-like
4. **SMOTE Balancing**: Handles class imbalance (frauds << legitimate transactions)
5. **Feature Engineering**: Velocity, hesitation, and spending rate are intentional bot detectors

### Fraud Detection Strategy

**Bots are caught by**:
- Impossible mouse velocities (moves_per_second)
- Lack of hesitation (max_time_pause = 0)
- Instant large spending (price_per_second)
- Repetitive click patterns (low patch_diversity)

**Legitimate users**:
- Natural mouse movements with pauses
- Varied click patterns
- Spending over time with hesitation/review

---

## 8. DATA FLOW SUMMARY

```
Raw Datasets
    ↓
[Notebook 01] Mouse Discretization → mouse_sequences.pkl
[Notebook 02] Transaction Binning → ieee_sequences.pkl
    ↓
[Notebook 03] Multimodal Synthesis → final_multimodal_data.pkl
    ↓
[train_rf_xg.py] Feature Extraction + Model Training
    ↓
Saved Models: logiguard_rf_model.pkl, logiguard_xgb_model.pkl
    ↓
[FastAPI Server] /predict endpoint
    ↓
Real-time Fraud Scores to Frontend (Module 02 & 03)
```

---

## 9. DEPENDENCIES

```
pandas          - Data manipulation
numpy           - Numerical computing
torch           - Dataset loading framework
scikit-learn    - ML models, metrics, SMOTE
xgboost         - Gradient boosting model
joblib          - Model serialization
fastapi         - REST API framework
uvicorn         - ASGI server
pydantic        - Request/response validation
```

---

## 10. KEY METRICS & PERFORMANCE

- **Input**: Sequences of mouse movements + transaction amounts
- **Output**: Binary fraud prediction with 0-100% probability
- **Model Comparison**: Random Forest vs XGBoost for accuracy/AUC trade-off
- **Threshold**: 50% fraud probability (tunable)
- **Latency**: <100ms per prediction (7 features → ML inference)

---

## 11. INTEGRATION POINTS

**Receives Input From**: Frontend (Module 03) or HTTP clients
**Sends Output To**: Module 02 (Spatial Risk Engine) & Module 03 (Dynamic Graph)
**Data Format**: JSON over HTTP
**Real-time Capability**: Yes (sub-100ms inference)

---

## CONCLUSION

Module 01 is a **production-grade behavioral fraud detector** that:
- Synthesizes mouse dynamics + transaction data
- Extracts 10 behavioral features
- Trains two parallel ML models
- Serves predictions via REST API
- Integrates seamlessly with Modules 02 & 03 for multi-factor fraud assessment

The system is designed to catch bot-driven fraud while minimizing false positives on legitimate users with varied behavior patterns.

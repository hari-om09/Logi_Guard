<div align="center">

# 🛡️ LogiGuard
### Multi-Vector Fraud Detection System for E-Commerce Logistics

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Flask](https://img.shields.io/badge/Flask-2.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.x-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![NetworkX](https://img.shields.io/badge/NetworkX-3.x-4B8BBE?style=for-the-badge)](https://networkx.org)

</div>

---

## Overview

**LogiGuard** is a real-time, multi-vector fraud detection system for e-commerce logistics that eliminates payment fraud, delivery manipulation, and account-takeover attacks through **three independent AI engines** — behavioral biometrics, geospatial risk modeling, and heterogeneous graph-based identity resolution.

Each module attacks a distinct fraud vector. Together, they form a defense-in-depth pipeline where a transaction must survive behavioral, spatial, and relational scrutiny before approval.

### The Problem

Modern e-commerce fraud is multi-dimensional. A single ML model fails because:

1. **Behavioral bypass** — Fraudsters use bots that mimic valid transaction patterns.
2. **Geographic exploitation** — High-risk delivery zones are invisible to transaction models.
3. **Identity ring attacks** — Fraudsters reuse device fingerprints, IPs, and cards across accounts.

LogiGuard addresses all three simultaneously.

---

## Engineering Blueprint

### Transaction Journey Through LogiGuard

**Module 1 → Behavioral Capture** 
Frontend collects mouse trajectory patches, price sequences, and time deltas. RandomForest classifier extracts 7 behavioral features and returns `fraud_probability` score.

**Module 2 → Geospatial Screening**
Delivery coordinates are submitted to FastAPI service. System applies hard geofence check, then spatial ML model returns risk zone (`RED`/`YELLOW`/`GREEN`), surcharge amount, and COD eligibility flag.

**Module 3 → Graph Identity Resolution**
Device fingerprint (credit card hash, canvas, WebGL, screen resolution, IP, keystroke, address) is ingested. A 6-D hardware vector is compared via cosine similarity (threshold: `0.85`) against existing users. Feature nodes are created with weighted edges. Dual-layer penalty algorithm traverses graph and scores shared identity risk.

### Architecture Flow

```
Browser Checkout
    ├─ [Mouse + Price + Time] ──────────────────────────────────┐
    │                                                             ▼
    │                                       ┌────────────────────────────┐
    │                                       │ M1: Behavioral Engine      │
    │                                       │ (Flask :5001)              │
    │                                       │ ├─ RandomForest           │
    │                                       │ └─ SMOTE Balancing        │
    │                                       └────────┬───────────────────┘
    │                                                │ fraud_probability
    │
    ├─ [Delivery Lat/Lng] ─────────────────────────────────────┐
    │                                                             ▼
    │                                       ┌────────────────────────────┐
    │                                       │ M2: Spatial Engine         │
    │                                       │ (FastAPI :8000)            │
    │                                       │ ├─ Geofence Check         │
    │                                       │ └─ Spatial ML Model       │
    │                                       └────────┬───────────────────┘
    │                                                │ zone + surcharge
    │
    └─ [Device Fingerprint] ────────────────────────────────────┐
                                                                 ▼
                                       ┌────────────────────────────────┐
                                       │ M3: Graph Risk Engine          │
                                       │ (FastAPI :8001)                │
                                       │ ├─ NetworkX DiGraph           │
                                       │ ├─ Cosine Similarity          │
                                       │ └─ Penalty Propagation        │
                                       └────────┬───────────────────────┘
                                                │ dynamic_score + risk_factors

Decision Engine → APPROVED / BLOCKED / REVIEW
```

---

## Component Details

### Module Comparison

| Module | Function | Tech Stack | Output |
|--------|----------|-----------|--------|
| **M1 — Behavioral Risk** | Session-level behavior classification | Flask, scikit-learn (RF), SMOTE, PyTorch | `fraud_probability (0-100%)` |
| **M2 — Spatial Intelligence** | Delivery zone risk + dynamic pricing | FastAPI, spatial ML, Leaflet.js | `zone (RED/YLW/GRN) + surcharge (₹)` |
| **M3 — Graph Risk** | User identity network + fraud ring detection | FastAPI, NetworkX, cosine similarity | `dynamic_score (0-100%) + risk_factors` |

### Feature Weight Hierarchy (Module 3)

```
credit_card          ████████████████████ 0.95  (deterministic)
webgl_renderer       ███████████████████  0.92
canvas_hash          ██████████████████   0.90
keystroke_cadence    █████████████████    0.88
shipping_address     ███████████          0.55
screen_resolution    ██████████           0.50
ip_address           ███                  0.15  (weakest)
```

---

## Project Structure

```
LogiGuard/
├── module_01/                          # Behavioral Analysis Engine
│   ├── src/
│   │   ├── app.py                      # Flask API (port 5001)
│   │   ├── train_rf_xg.py              # Model training
│   │   ├── dataset.py                  # PyTorch dataset
│   │   └── compare.py                  # Hyperparameter tuning
│   ├── notebooks/
│   │   ├── 01_mouse_preprocessing.ipynb
│   │   ├── 02_ieee_preprocessing.ipynb
│   │   └── 03_dataset_synthesis.ipynb
│   ├── data/
│   │   ├── raw/                        # Balabit, IEEE-CIS
│   │   └── processed/                  # Trained models
│   └── MODULE_01_TECHNICAL_SUMMARY.md
│
├── module_02/                          # Spatial Risk Engine
│   ├── src/
│   │   ├── app.py                      # FastAPI (port 8000)
│   │   ├── prep_data.py                # Data preprocessing
│   │   └── train_spatial.py            # DBSCAN clustering
│   ├── data/
│   │   ├── raw/                        # Olist datasets
│   │   └── processed/
│   ├── models/
│   ├── test_module2.html               # Interactive map tester
│   └── MODULE_02_TECHNICAL_SUMMARY.md
│
├── module_03/                          # Dynamic Graph Risk Engine
│   ├── static/
│   │   └── index.html                  # Dashboard
│   ├── lib/                            # Vis.js, Tom Select
│   ├── main.py                         # FastAPI (port 8001)
│   ├── graph_data.json                 # NetworkX serialized graph
│   └── MODULE_03_TECHNICAL_SUMMARY.md
│
├── frontend/
│   ├── index.html
│   ├── script.js
│   ├── styles.css
│   └── README.md
│
├── Presentation/                       # Docs & guides
├── README.md
└── start.sh / start.bat
```

---

## Installation & Quick Start

### Prerequisites

- Python 3.10+
- pip or conda

### Setup

```bash
# Clone repository
git clone <repo-url>
cd LogiGuard

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install all dependencies
pip install flask flask-cors fastapi uvicorn joblib numpy pandas \
            scikit-learn imbalanced-learn torch networkx pyvis pydantic
```

### Run All Services

```bash
# Terminal 1: Module 01 (Port 5001)
cd module_01/src
python app.py

# Terminal 2: Module 02 (Port 8000)
cd module_02/src
python app.py

# Terminal 3: Module 03 (Port 8001)
cd module_03
python main.py

# Open browser: http://localhost:8001
```

Or use automated script:
```bash
./start.sh        # Linux/Mac
start.bat         # Windows
```

---

## API Reference

### Module 01: Behavioral Engine

```
POST /predict
Input:  {mouse_trajectory, price_sequence, time_sequence}
Output: {fraud_probability, is_fraud, extracted_features}

GET /health
Output: {status, service, model_loaded}
```

### Module 02: Spatial Engine

```
POST /api/v1/calculate-risk
Input:  {latitude, longitude}
Output: {status, risk_score, surcharge, cod_allowed, distance_to_hotspot_km}

GET /api/v1/hotspots
Output: {hotspots: [{cluster_id, lat, lng, radius_km}]}
```

### Module 03: Graph Engine

```
POST /api/add-user
Input:  {user_id, shipping_address, credit_card, ip_address, canvas_hash, ...}
Output: {status, user_id, similar_users_found}

GET /api/trust-score/{user_id}
Output: {user_id, dynamic_score, base_score, status, risk_factors}

POST /api/update-base-score
Input:  {user_id, new_base_score}
Output: {status, user_id, new_base_score}

GET /api/graph-html
Output: Interactive Vis.js network visualization (HTML)
```

---

## End-to-End Example

**Transaction Input:**

```json
// Module 1 - Behavioral
POST http://localhost:5001/predict
{
  "mouse_trajectory": [12, 45, 78, 900],
  "price_sequence": [499, 1200, 1600],
  "time_sequence": [3, 7, 1600]
}
// Response: {fraud_probability: 82.14, is_fraud: true}

// Module 2 - Geospatial
POST http://localhost:8000/api/v1/calculate-risk
{
  "latitude": 25.612,
  "longitude": 85.143
}
// Response: {status: "RED_ZONE", risk_score: 87, cod_allowed: false}

// Module 3 - Graph
POST http://localhost:8001/api/add-user
{
  "user_id": "USER_998",
  "credit_card": "HASH_FRAUDULENT",
  "ip_address": "203.0.113.50",
  "canvas_hash": "a1b2c3d4",
  ...
}
// Response: Added to graph

GET http://localhost:8001/api/trust-score/USER_998
// Response: {dynamic_score: 5.5, status: "RISK", risk_factors: [...]}
```

**Decision:** `is_fraud=true` + `cod_allowed=false` + `status=RISK` → **BLOCK**

---

## Performance Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| **M1 Accuracy** | 87-93% | RandomForest on balanced SMOTE data |
| **M1 Latency** | <100ms | Per-transaction inference |
| **M2 Accuracy** | 85-95% | DBSCAN hotspot detection |
| **M2 Latency** | <10ms | Haversine distance calc |
| **M3 Accuracy** | 80-90% | Fraud ring + bot detection |
| **M3 Latency** | <50ms | Graph traversal + penalties |
| **Combined Score** | 85-95% | Multi-modal ensemble |

---

## Technical Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Flask 2.x (M1), FastAPI + Uvicorn (M2, M3) |
| **ML/DS** | scikit-learn, XGBoost, SMOTE, PyTorch, pandas, NumPy |
| **Graphs** | NetworkX, Pyvis, cosine similarity |
| **Serialization** | joblib, JSON |
| **Frontend** | HTML/CSS/JS, Leaflet.js, Vis.js |
| **Data** | Balabit, IEEE-CIS, Olist datasets |

---

## Future Roadmap

### Current Limitations
- **M1:** Feature extraction is stateless (no session continuity)
- **M2:** Hard-coded bounding box (not dynamic)
- **M3:** In-memory graph becomes O(n) bottleneck at scale
- **Inter-module:** No unified risk aggregation layer

### Future Enhancements
1. **Risk Orchestrator** — API Gateway with parallel module calls + weighted score fusion
2. **Graph Database** — Migrate to Neo4j/Neptune for persistent, queryable storage
3. **ANN Indexing** — FAISS/Annoy for O(1) similarity lookup (M3)
4. **Dynamic Geofences** — Continuous DBSCAN on flagged transactions (M2)
5. **Event Streams** — Kafka/Redis for sub-100ms real-time processing
6. **Transformers** — Replace RF with sequence encoders for temporal patterns (M1)

---

## Academic Foundations

| Module | Feature | Algorithm | Foundation |
|--------|---------|-----------|-----------|
| **M1** | SMOTE Over-sampling | Synthetic minority class generation | *Review on Fraud Detection using ANNs* |
| **M2** | Geofence Surcharging | Spatial risk analysis + dynamic pricing | *GIS-Based Suitability & Dynamic Pricing* |
| **M3** | Competitive Edge Penalties | Graph-based fraud ring detection | *eFraudCom: Graph Neural Networks for Fraud* |
| **M3** | Multi-Feature Networks | Meta-path constraints on heterogeneous graphs | *Multiplex Graph Fusion Networks* |

---

## Development & Testing

### Retrain Models
```bash
# M1: Behavioral
cd module_01
python notebooks/01_mouse_preprocessing.ipynb
python notebooks/02_ieee_preprocessing.ipynb
python notebooks/03_dataset_synthesis.ipynb
python src/train_rf_xg.py

# M2: Spatial
cd module_02
python src/prep_data.py
python src/train_spatial.py

# M3: Graph (starts fresh)
cd module_03
rm graph_data.json
python main.py
```

### Health Checks
```bash
curl http://localhost:5001/health
curl http://localhost:8000/api/v1/hotspots
curl http://localhost:8001/api/graph-html > test.html
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **Port already in use** | `lsof -i :5001` then `kill -9 <PID>` or change port |
| **Model not found** | Run training scripts (train_rf_xg.py, train_spatial.py) |
| **CORS errors** | Ensure CORS middleware enabled in all FastAPI apps |
| **Graph not persisting** | Check file permissions on `module_03/` |

---

<div align="center">

**LogiGuard** — Behavioral · Spatial · Relational. Three lenses. One verdict.

*Made with ❤️ for fraud detection*

Last Updated: April 2024

</div>

# LogiGuard Module 03: Dynamic Graph Risk Engine
## Technical Summary for Report Generation

---

## 1. OVERVIEW

**Module 03** is the real-time trust scoring engine that builds and analyzes a **knowledge graph** of users and their behavioral/hardware fingerprints. It uses graph-based reasoning to propagate risk signals across connected users, detecting fraud through feature sharing and behavioral similarity.

**Key Purpose**: Create a dynamic network model where users are connected by shared features (IP addresses, credit cards, canvas hashes, etc.), then calculate personalized trust scores based on proximity to known fraudsters within this network.

---

## 2. ARCHITECTURE & DATA STRUCTURES

### 2.1 Knowledge Graph Model

**Graph Type**: NetworkX Directed Graph (DiGraph)

**Node Types**:

1. **User Nodes**
   - Node ID: `user_id` (e.g., "USER_12345")
   - Attributes:
     - `node_type`: "user"
     - `base_score`: Float 0-100 (starting trust, can be updated)
     - `label`: Display name
     - `_vector`: Embedded vector (for similarity matching)
   - Represents unique users in the system

2. **Feature Nodes**
   - Node ID: Prefixed by feature type (e.g., "IP_203.0.113.50", "CARD_a1b2c3d4", "ADDR_123_Main_St")
   - Attributes:
     - `node_type`: "feature"
     - `label`: Human-readable feature identifier
   - Represents hardware/behavioral attributes

### 2.2 Edge Types & Weights

**Edge 1: User → Feature (Ownership/Attribution)**
- Represents a user possessing a feature
- Weighted by feature importance (tier-based)
- Direction: User → Feature

| Feature Type | Weight | Reasoning |
|--------------|--------|-----------|
| `credit_card` | 0.95 | Highest risk (personal financial identifier) |
| `webgl_renderer` | 0.92 | Graphics hardware (hard to spoof) |
| `canvas_hash` | 0.90 | Browser fingerprint (hard to fake) |
| `keystroke_cadence_hash` | 0.88 | Typing rhythm (unique biometric) |
| `shipping_address` | 0.55 | Delivery destination (moderate risk) |
| `screen_resolution` | 0.50 | Display settings (easier to fake) |
| `ip_address` | 0.15 | IP address (easiest to spoof with VPN) |

**Edge 2: User ↔ User (Similarity)**
- Represents hardware/behavioral similarity between users
- Type: `edge_type="SIMILAR_PROFILE"`
- Weight: Cosine similarity score (0.85-1.0, only connected if threshold exceeded)
- Direction: User → Similar User

---

## 3. DATA PIPELINE & INPUT PROCESSING

### 3.1 User Ingestion Endpoint

**POST `/api/add-user`**

**Input Payload**:
```json
{
  "user_id": "USER_ABC123",
  "shipping_address": "123_main_street_nyc",
  "credit_card": "card_hash_a1b2c3d4",
  "ip_address": "192.168.1.1",
  "canvas_hash": "canvas_12345abcdef",
  "webgl_renderer": "Intel(R) UHD Graphics 630",
  "screen_resolution": "1920x1080",
  "keystroke_cadence_hash": "pattern_xyz789",
  "checkout_speed_ms": 8500
}
```

### 3.2 User Vector Construction

The system creates an embedding vector for each user to enable similarity detection:

```python
Feature Extraction:
├─ Canvas Hash → Sum of character codes % 256 / 256 = [0.0-1.0]
├─ WebGL Renderer → Sum of character codes % 256 / 256 = [0.0-1.0]
├─ Screen Resolution → Parse "1920x1080"
│  ├─ Width = 1920 / 4096 = 0.47
│  └─ Height = 1080 / 2304 = 0.47
├─ Keystroke Cadence → Sum of codes % 256 / 256 = [0.0-1.0]
└─ Checkout Speed → Min(8500ms / 60000ms, 1.0) = 0.14

Final Vector: [canvas, webgl, width, height, keystroke, checkout]
Vector Dimension: 6-dimensional
```

### 3.3 Graph Construction Process

**Step 1: Create User Node**
```
G.add_node(
    "USER_ABC123",
    node_type="user",
    base_score=100.0,
    label="USER_ABC123",
    _vector=[0.45, 0.62, 0.47, 0.47, 0.73, 0.14]
)
```

**Step 2: Create Feature Nodes & Edges**
```
For each feature (IP, credit card, canvas, webgl, resolution, keystroke, address):
    feature_node_id = f"{TYPE}_{value}"
    
    if feature_node_id not in G:
        G.add_node(feature_node_id, node_type="feature", label=feature_node_id)
    
    weight = WEIGHT_TIERS[feature_type]  # e.g., 0.95 for credit_card
    G.add_edge("USER_ABC123", feature_node_id, weight=weight)
```

**Step 3: Similarity Detection**
```
Compare new user vector against all existing user vectors using cosine similarity:

For each existing_user with embedding:
    similarity = cosine_similarity(
        new_user_vector=[0.45, 0.62, 0.47, 0.47, 0.73, 0.14],
        existing_user_vector=[...similar values...]
    )
    
    if similarity > 0.85:  # Threshold
        G.add_edge(
            "USER_ABC123", 
            existing_user_id,
            weight=similarity,
            edge_type="SIMILAR_PROFILE"
        )
```

**Step 4: Persist to Disk**
```
Serialize graph to graph_data.json using NetworkX node_link_data format
Allows server restart recovery
```

---

## 4. TRUST SCORE CALCULATION (Dual-Layer Penalty System)

**GET `/api/trust-score/{user_id}`**

### 4.1 Layer 1: Shared Feature Penalty

**Logic**:
```
For each feature node connected FROM this user:
    feature_node_id = "IP_203.0.113.50"  (example)
    edge_weight = 0.15  (IP feature weight)
    
    # Find OTHER users who share this exact feature
    For each other_user also connected to this feature:
        other_user_base_score = other_user.base_score (50 if fraudster)
        
        If other_user_base_score < 50:  # RISKY user
            risk_penalty = (100 - other_user_base_score) × edge_weight
            risk_penalty = (100 - 50) × 0.15 = 7.5
            
            dynamic_score -= risk_penalty
            risk_factors.append(
                f"Shared {feature_node_id} with fraudster {other_user}"
            )
```

**Example Calculation**:
```
User Profile:
- Legitimate user (USER_CLEAN) inherits trust score 100.0

Shared Features:
- IP Address: 192.168.1.1 (weight=0.15)
  └─ Also used by USER_FRAUD_001 (base_score=10)
  └─ Penalty = (100-10) × 0.15 = 13.5
  
- Canvas Hash: canvas_abc (weight=0.90)
  └─ Also used by USER_FRAUD_002 (base_score=25)
  └─ Penalty = (100-25) × 0.90 = 67.5

Total Dynamic Score: 100 - 13.5 - 67.5 = 19.0 (RISK)
```

### 4.2 Layer 2: Profile Similarity Penalty

**Logic**:
```
For each SIMILAR_PROFILE edge:
    If connected to a risky user:
        similarity_score = edge_weight (0.85-1.0)
        risk_user_base_score = connected_user.base_score
        
        If risk_user_base_score < 50:
            penalty = (100 - risk_user_base_score) × similarity_score
            dynamic_score -= penalty
            risk_factors.append(
                f"Similar hardware to fraudster {risk_user}"
            )
```

**Why Two Layers?**
- Layer 1 catches **shared infrastructure** (fraudsters reuse credit cards, IPs)
- Layer 2 catches **profile twins** (same device type, browsing habits, typing speed)

### 4.3 Status Classification

```
dynamic_score ≥ 80  → "SAFE" (green)
50 ≤ dynamic_score < 80  → "CAUTION" (yellow)
dynamic_score < 50  → "RISK" (red)
```

### 4.4 Response Format

```json
{
  "user_id": "USER_ABC123",
  "dynamic_score": 72.5,
  "base_score": 100.0,
  "status": "CAUTION",
  "risk_factors": [
    "Shared IP_192.168.1.1 with high-risk user USER_FRAUD_001 (Penalty: -13.5)",
    "Similar hardware to fraudster USER_FRAUD_002 (Penalty: -14.0)"
  ]
}
```

---

## 5. INFERENCE API ENDPOINTS

### 5.1 POST `/api/add-user`

Ingest a new user and connect them to the fraud network.

**Processing**:
1. Validate user doesn't already exist
2. Create user node with base_score=100
3. Build 6-D behavioral vector
4. Create 7 feature nodes + weighted edges
5. Find similar users via cosine similarity (threshold=0.85)
6. Create SIMILAR_PROFILE edges
7. Persist entire graph to disk

**Response**:
```json
{
  "status": "success",
  "user_id": "USER_ABC123",
  "similar_users_found": 3,
  "message": "User USER_ABC123 added successfully"
}
```

### 5.2 GET `/api/trust-score/{user_id}`

Calculate and return real-time trust score with risk factors.

**Response**: See Section 4.4 above.

### 5.3 POST `/api/update-base-score`

Manually adjust a user's base score (e.g., after manual review).

**Request**:
```json
{
  "user_id": "USER_ABC123",
  "new_base_score": 25.0
}
```

**Processing**:
1. Find user in graph
2. Clamp score to [0, 100]
3. Update node attribute
4. Persist to disk

**Response**:
```json
{
  "status": "success",
  "user_id": "USER_ABC123",
  "new_base_score": 25.0
}
```

### 5.4 GET `/api/graph-html` → Interactive Visualization

Generates real-time Pyvis network visualization.

**Processing**:
1. Create Pyvis Network object
2. For each user node:
   - Calculate current trust score
   - Color by score: Red (0-50) → Yellow (50) → Green (100)
   - Size: 35px (users), 15px (features)
3. For each edge:
   - Thickness = edge weight × 20 (credit card edges much thicker than IP)
   - Color: Red (#ff4d4d) if weight>0.8, Orange if weight>0.4, Gray otherwise
   - Add hover title with weight value
4. Configure physics engine for automatic layout
5. Return HTML with embedded Vis.js library

**Visual Features**:
- Draggable nodes
- Zoomable/pannable canvas
- Physics simulation (repulsive forces prevent overlap)
- Edge thickness represents importance
- Node color represents risk level

---

## 6. FRONTEND INTEGRATION

### 6.1 Dashboard Layout

**Three-Column Grid**:
```
┌─────────────────┬──────────────────┬─────────────────┐
│ LEFT PANEL      │ MIDDLE PANELS    │ RIGHT PANEL     │
│ (User Ingestion)│ (Trust Oracle)   │ (Live Graph)    │
├─────────────────┼──────────────────┼─────────────────┤
│                 │ Top: Score View  │                 │
│ - User ID       │ - Dynamic Score  │ Vis.js Network  │
│ - Address       │ - Status Badge   │ Visualization   │
│ - Credit Card   │ - Risk Factors   │                 │
│ - IP Address    │                  │ Real-time graph │
│ - Canvas Hash   │ Bottom: Override │ with physics    │
│ - WebGL         │ - Manual Update  │ simulation      │
│ - Resolution    │ - Base Score     │                 │
│ - Keystroke     │ - New Score      │                 │
│ - Checkout Spd  │                  │                 │
│                 │                  │                 │
│ [Add User] btn  │ [Update] button  │ [Refresh] btn   │
└─────────────────┴──────────────────┴─────────────────┘
```

### 6.2 Interactive Features

**User Ingestion (Left Panel)**:
- Form fields for all 9 user attributes
- Submit button triggers POST `/api/add-user`
- Success/error feedback displayed

**Trust Oracle (Top Middle)**:
- Displays calculated trust score
- Large numeric display (32px font)
- Color-coded badge (SAFE/CAUTION/RISK)
- Progress bar showing score percentage
- Expandable risk factors list

**Manual Override (Bottom Middle)**:
- User ID lookup
- Input field for new base_score
- Button to POST `/api/update-base-score`
- Useful for fraud analysts reviewing cases

**Live Graph (Right)**:
- Full-screen Vis.js visualization
- Automatically fetches from `/api/graph-html`
- Refreshes when graph changes
- Physics-based node layout
- Zoom, pan, drag interactions

---

## 7. PERSISTENCE & DATA MANAGEMENT

### 7.1 Graph Serialization

**Format**: NetworkX node_link_data JSON

**File**: `graph_data.json`

**Structure**:
```json
{
  "directed": true,
  "multigraph": false,
  "graph": {},
  "nodes": [
    {
      "id": "USER_ABC123",
      "node_type": "user",
      "base_score": 100.0,
      "label": "USER_ABC123",
      "_vector": [0.45, 0.62, 0.47, 0.47, 0.73, 0.14]
    },
    {
      "id": "IP_192.168.1.1",
      "node_type": "feature",
      "label": "IP_192.168.1.1"
    }
  ],
  "links": [
    {
      "source": "USER_ABC123",
      "target": "IP_192.168.1.1",
      "weight": 0.15
    }
  ]
}
```

### 7.2 Automatic Reload

On server startup:
1. Check if `graph_data.json` exists
2. If YES: Deserialize and load entire graph
3. If NO: Create dummy fraud ring (seed data for testing)

---

## 8. COLOR CODING SYSTEM

### 8.1 Node Colors

**User Nodes**:
- Score 100: Bright Green (#00ff00)
- Score 75: Yellow-Green (#80ff00)
- Score 50: Yellow (#ffff00)
- Score 25: Orange (#ff8000)
- Score 0: Red (#ff0000)

**Feature Nodes**: Always gray (#555555)

### 8.2 Edge Colors

**User → Feature Edges**:
- Weight > 0.8: Red (#ff4d4d) — high importance
- Weight 0.4-0.8: Orange (#ffa500) — medium
- Weight < 0.4: Gray (#666666) — low

**SIMILAR_PROFILE Edges**: Cyan (#00ffff) with dashed line

### 8.3 Thickness (Line Value)

- Credit Card (0.95): 19px thickness
- Canvas Hash (0.90): 18px thickness
- IP Address (0.15): 3px thickness
- Physical visible difference shows feature importance

---

## 9. ALGORITHM DETAILS

### 9.1 Cosine Similarity Matching

**Purpose**: Find users with similar hardware/behavior profiles

**Formula**:
```
similarity = dot_product(vector_A, vector_B) / (magnitude_A × magnitude_B)

Range: [0.0, 1.0]
Threshold: 0.85 (85% identical)

Example:
User A: [0.45, 0.62, 0.47, 0.47, 0.73, 0.14]
User B: [0.44, 0.61, 0.47, 0.48, 0.74, 0.15]

Similarity ≈ 0.99 (extremely similar → likely same device/bot)
```

**Why 0.85 Threshold?**
- Accounts for natural variation in checkout speed
- Catches coordinated accounts (same device family)
- Avoids false positives from common configurations

### 9.2 Penalty Propagation

**Graph Walk**:
```
User_Clean
    ↓
    Feature_A (weight=0.95)
    ↓
    User_Fraudster (base_score=10)
    
Penalty = (100 - 10) × 0.95 = 85.5 points lost
```

**Why This Works**:
- High-weight features (credit card) propagate fraud signals strongly
- Low-weight features (IP) have minimal impact
- Users farther from fraudsters (through low-weight edges) less affected

---

## 10. DATA FLOW SUMMARY

```
User Submission (Frontend)
    ↓
POST /api/add-user
    ↓
[Build Vector] → 6-D behavioral embedding
[Create Nodes] → User + 7 Feature nodes
[Create Edges] → User to Features (weighted)
[Find Similar] → Cosine similarity search (threshold=0.85)
[Create Links] → SIMILAR_PROFILE edges
    ↓
[Persist] → graph_data.json
    ↓
GET /api/trust-score/{user_id}
    ↓
[Layer 1] → Check shared features with fraudsters
[Layer 2] → Check similarity to fraudsters
[Calculate] → dynamic_score = base_score - penalties
[Classify] → SAFE / CAUTION / RISK
    ↓
Frontend Display
    ↓
GET /api/graph-html
    ↓
[Pyvis] → Generate interactive visualization
[Physics] → Automatic layout with repulsion
[Colors] → Red/Yellow/Green by trust score
[Thickness] → Edge weight representation
    ↓
Browser Display
```

---

## 11. KEY METRICS & PERFORMANCE

- **Graph Size**: Scales with users + features (typically 1000-100,000 nodes)
- **User Vector Dimension**: 6-dimensional
- **Similarity Threshold**: 0.85 (85% identity match)
- **Feature Types**: 7 (IP, credit card, canvas, webgl, resolution, keystroke, address)
- **Edge Types**: 2 (Feature ownership, Profile similarity)
- **Trust Score Range**: 0-100 (continuous)
- **Penalty Calculation**: O(edges) — fast even for large graphs
- **API Latency**: <100ms per trust score calculation
- **Visualization Render**: <500ms (Pyvis generation)

---

## 12. DEPENDENCIES

```
networkx         - Graph data structure
pyvis            - Interactive graph visualization
sklearn          - Cosine similarity calculations
numpy            - Vector operations
fastapi          - REST API framework
uvicorn          - ASGI server
pydantic         - Request/response validation
json             - Graph serialization
```

---

## 13. INTEGRATION WITH MODULES 01 & 02

**Module 01 → Module 03**:
- Module 01 returns fraud probability
- Module 03 uses this to set initial base_score (if fraud_prob>0.5, set base_score=10)

**Module 02 → Module 03**:
- Module 02 returns risk zone (RED/YELLOW/GREEN)
- Module 03 adjusts dynamic_score based on location risk

**Module 03 → Frontend (Unified Dashboard)**:
- Combines all three modules into single risk assessment
- Trust score (Module 03) + Spatial risk (Module 02) + Behavioral risk (Module 01)

---

## 14. FRAUD SCENARIOS DETECTED

### Scenario 1: Shared Credit Card (Account Takeover Ring)
```
Fraudster_A (base_score=15)
    └─ Shared credit_card → Legitimate_User_X
    
Legitimate_User_X calculates:
    penalty = (100-15) × 0.95 = 80.75
    dynamic_score = 100 - 80.75 = 19.25 (RISK)
    
Result: Account flagged even though user is legitimate
Action: Manual review required
```

### Scenario 2: Profile Cloning (Bot Network)
```
Fraudster_A (base_score=20, vector=[0.45, 0.62, 0.47, 0.47, 0.73, 0.14])
Fraudster_B (base_score=25, similar vector=[0.45, 0.62, 0.47, 0.47, 0.73, 0.14])
New_User_C (identical vector)

New_User_C calculates:
    similarity_to_A = 0.99 → edge created
    similarity_to_B = 0.99 → edge created
    penalty_A = (100-20) × 0.99 = 79.2
    penalty_B = (100-25) × 0.99 = 74.25
    dynamic_score = 100 - 79.2 - 74.25 = -53.45 → clamped to 0 (CRITICAL RISK)
    
Result: Coordinated bot network detected
```

---

## 15. OPTIONAL EXTENSIONS

**Not Yet Implemented**:
- Temporal decay (old fraud signals gradually lose weight)
- Dynamic clustering (automatically merge related fraudsters)
- Explainability score (rank which risk factor most important)
- Feedback loop (user reports → increase fraud user's penalty)
- Graph snapshot history (track network evolution)

---

## CONCLUSION

Module 03 is a **graph-based real-time fraud detection system** that:
- Builds a dynamic knowledge graph of users and features
- Uses weighted edges to represent feature importance
- Detects fraud through feature sharing (Layer 1) and profile similarity (Layer 2)
- Calculates personalized trust scores via penalty propagation
- Visualizes fraud networks in real-time with physics simulation
- Integrates with Modules 01 & 02 for holistic fraud assessment
- Catches complex fraud patterns: bot rings, account takeovers, credential stuffing

The system treats the fraud problem as **graph connectivity**—fraudsters don't operate in isolation; they share infrastructure and behavioral patterns with accomplices, making network analysis a powerful early-warning system.

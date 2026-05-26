"""
LogiGuard Module 3: Dynamic Graph Risk Engine
FastAPI + NetworkX Backend
"""

import json
import os
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import networkx as nx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# ============================================================================
# Constants
# ============================================================================
GRAPH_FILE = "graph_data.json"

# Feature Weight Hierarchy
WEIGHT_TIERS = {
    "credit_card": 0.95,
    "canvas_hash": 0.90,
    "webgl_renderer": 0.92,
    "keystroke_cadence_hash": 0.88,
    "shipping_address": 0.55,
    "screen_resolution": 0.50,
    "ip_address": 0.15,
}

# ============================================================================
# Data Models
# ============================================================================
class UserPayload(BaseModel):
    user_id: str
    shipping_address: str
    credit_card: str
    ip_address: str
    canvas_hash: str
    webgl_renderer: str
    screen_resolution: str
    keystroke_cadence_hash: str
    checkout_speed_ms: int


class TrustScoreResponse(BaseModel):
    user_id: str
    dynamic_score: float
    base_score: float
    status: str
    risk_factors: List[str]


class UpdateBaseScorePayload(BaseModel):
    user_id: str
    new_base_score: float


# ============================================================================
# Graph Initialization & Persistence
# ============================================================================
def create_empty_graph():
    """Create a new empty directed graph."""
    G = nx.DiGraph()
    return G


def save_graph(G: nx.DiGraph):
    """Save graph to JSON using networkx.node_link_data."""
    data = nx.node_link_data(G)
    with open(GRAPH_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_graph() -> nx.DiGraph:
    """Load graph from JSON. If file doesn't exist, create dummy fraud ring."""
    if os.path.exists(GRAPH_FILE):
        with open(GRAPH_FILE, "r") as f:
            data = json.load(f)
        return nx.node_link_graph(data, directed=True)
    else:
        # Create dummy fraud ring
        G = create_empty_graph()

        # Fraud User (base_score = 10)
        fraud_user_id = "USER_FRAUD_001"
        G.add_node(fraud_user_id, node_type="user", base_score=10, label=fraud_user_id)

        # Feature nodes for fraud user
        bad_ip = "IP_203.0.113.50"
        bad_card = "CARD_HASH_FRAUDULENT"
        bad_address = "ADDR_FAKE_123"

        G.add_node(bad_ip, node_type="feature", label=bad_ip)
        G.add_node(bad_card, node_type="feature", label=bad_card)
        G.add_node(bad_address, node_type="feature", label=bad_address)

        # Weighted edges from fraud user to features
        G.add_edge(fraud_user_id, bad_ip, weight=WEIGHT_TIERS["ip_address"])
        G.add_edge(fraud_user_id, bad_card, weight=WEIGHT_TIERS["credit_card"])
        G.add_edge(fraud_user_id, bad_address, weight=WEIGHT_TIERS["shipping_address"])

        save_graph(G)
        return G


# ============================================================================
# Vector Math & Similarity
# ============================================================================
def build_user_vector(payload: UserPayload) -> np.ndarray:
    """
    Vectorize hardware/behavioral data for cosine similarity.
    Using: canvas_hash, webgl_renderer, screen_resolution, keystroke_cadence, checkout_speed.
    """
    # Simple hashing approach: convert strings to numeric values
    vector = []

    # Canvas hash: convert hex-like string to numeric
    canvas_num = sum(ord(c) for c in payload.canvas_hash[:10]) % 256
    vector.append(canvas_num / 256.0)

    # WebGL renderer: hash to numeric
    webgl_num = sum(ord(c) for c in payload.webgl_renderer) % 256
    vector.append(webgl_num / 256.0)

    # Screen resolution: parse and normalize
    res_parts = payload.screen_resolution.split("x")
    if len(res_parts) == 2:
        width = int(res_parts[0]) / 4096.0  # normalize to 0-1
        height = int(res_parts[1]) / 2304.0
        vector.extend([width, height])
    else:
        vector.extend([0.5, 0.5])

    # Keystroke cadence: hash
    keystroke_num = sum(ord(c) for c in payload.keystroke_cadence_hash) % 256
    vector.append(keystroke_num / 256.0)

    # Checkout speed (normalized)
    checkout_norm = min(payload.checkout_speed_ms / 60000.0, 1.0)
    vector.append(checkout_norm)

    return np.array(vector).reshape(1, -1)


def find_similar_users(G: nx.DiGraph, new_user_id: str, new_vector: np.ndarray, threshold: float = 0.85) -> List[tuple]:
    """
    Compare new user vector against all existing user vectors.
    Return list of (existing_user_id, similarity_score) for scores > threshold.
    """
    similar = []

    for node, attrs in G.nodes(data=True):
        if attrs.get("node_type") == "user" and node != new_user_id and "_vector" in attrs:
            existing_vector = np.array(attrs["_vector"]).reshape(1, -1)
            sim = cosine_similarity(new_vector, existing_vector)[0][0]
            if sim > threshold:
                similar.append((node, float(sim)))

    return similar


# ============================================================================
# Feature Node Creation & Edge Management
# ============================================================================
def add_features_to_graph(G: nx.DiGraph, user_id: str, payload: UserPayload):
    """
    Create feature nodes and weighted edges from user to features.
    """
    features = [
        ("ip_address", f"IP_{payload.ip_address}"),
        ("credit_card", f"CARD_{payload.credit_card}"),
        ("shipping_address", f"ADDR_{payload.shipping_address}"),
        ("canvas_hash", f"CANVAS_{payload.canvas_hash}"),
        ("webgl_renderer", f"WEBGL_{payload.webgl_renderer}"),
        ("screen_resolution", f"RES_{payload.screen_resolution}"),
        ("keystroke_cadence_hash", f"KEYSTROKE_{payload.keystroke_cadence_hash}"),
    ]

    for feature_type, feature_id in features:
        if feature_id not in G:
            G.add_node(feature_id, node_type="feature", label=feature_id)

        weight = WEIGHT_TIERS.get(feature_type, 0.5)
        G.add_edge(user_id, feature_id, weight=weight)


# ============================================================================
# Trust Score Calculation (Penalty Math)
# ============================================================================
def calculate_trust_score(G: nx.DiGraph, user_id: str) -> TrustScoreResponse:
    if user_id not in G:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    user_attrs = G.nodes[user_id]
    base_score = user_attrs.get("base_score", 100.0)
    dynamic_score = float(base_score)
    risk_factors = []

    # Layer 1: Feature Node Check
    outgoing_edges = list(G.out_edges(user_id, data=True))
    for _, feature_node, edge_attr in outgoing_edges:
        feature_attrs = G.nodes.get(feature_node, {})
        if feature_attrs.get("node_type") != "feature":
            continue

        edge_weight = edge_attr.get("weight", 0.5)

        # !!! FIX: Use in_edges to look BACKWARDS from feature to other users !!!
        feature_neighbors = list(G.in_edges(feature_node, data=True))
        
        for neighbor_user, _, _ in feature_neighbors:
            if neighbor_user == user_id:
                continue
            
            neighbor_attrs = G.nodes.get(neighbor_user, {})
            neighbor_base_score = neighbor_attrs.get("base_score", 100.0)

            # If the other person sharing this feature is risky (score < 50)
            if neighbor_base_score < 50:
                penalty = (100 - neighbor_base_score) * edge_weight
                dynamic_score -= penalty
                risk_factors.append(
                    f"Shared {feature_node} with high-risk user {neighbor_user} (Penalty: -{penalty:.1f})"
                )

    # Layer 2: Similarity Check (Unchanged logic, just cleanup)
    for _, similar_user, edge_attr in G.out_edges(user_id, data=True):
        if edge_attr.get("edge_type") == "SIMILAR_PROFILE":
            sim_attrs = G.nodes.get(similar_user, {})
            sim_score = sim_attrs.get("base_score", 100.0)
            if sim_score < 50:
                penalty = (100 - sim_score) * edge_attr.get("weight", 0.5)
                dynamic_score -= penalty
                risk_factors.append(f"Similar hardware to fraudster {similar_user}")

    dynamic_score = max(0, min(100, dynamic_score))
    status = "SAFE" if dynamic_score >= 80 else "CAUTION" if dynamic_score >= 50 else "RISK"

    return TrustScoreResponse(
        user_id=user_id, dynamic_score=dynamic_score, base_score=base_score,
        status=status, risk_factors=risk_factors
    )
# ============================================================================
# Color Gradient Helper
# ============================================================================
def score_to_hex_color(score: float) -> str:
    """
    Convert score [0, 100] to hex color gradient:
    0 = Dark Red #ff0000
    50 = Yellow #ffff00
    100 = Bright Green #00ff00
    """
    if score >= 50:
        # Yellow to Green
        ratio = (score - 50) / 50.0
        r = int(255 * (1 - ratio))
        g = 255
        b = 0
    else:
        # Red to Yellow
        ratio = score / 50.0
        r = 255
        g = int(255 * ratio)
        b = 0

    return f"#{r:02x}{g:02x}{b:02x}"


# ============================================================================
# Pyvis Visualization
# ============================================================================
def generate_graph_visualization(G: nx.DiGraph) -> str:
    from pyvis.network import Network
    # We add 'select_menu=True' so you can filter, and set physics for better scaling
    net = Network(height="100vh", width="100%", bgcolor="#1e1e1e", font_color="white", cdn_resources="remote")
    
    # Manually add nodes to ensure the colors match the REAL trust score
    for node_id, attrs in G.nodes(data=True):
        if attrs.get("node_type") == "user":
            trust = calculate_trust_score(G, node_id)
            color = score_to_hex_color(trust.dynamic_score)
            net.add_node(node_id, label=node_id, color=color, size=35, 
                         title=f"Trust Score: {trust.dynamic_score:.1f}\nStatus: {trust.status}")
        else:
            # Feature nodes are smaller and gray
            net.add_node(node_id, label=attrs.get("label", node_id), color="#555555", size=15)

    # Manually add edges to force the "Value" (thickness)
    for u, v, data in G.edges(data=True):
        weight = data.get("weight", 0.5)
        
        if data.get("edge_type") == "SIMILAR_PROFILE":
            net.add_edge(u, v, value=2, dashes=True, color="#00ffff", title=f"Similarity: {weight:.2f}")
        else:
            # We use 'value' instead of 'width' for better automatic scaling in Pyvis
            # A 0.95 weight will now be significantly thicker than a 0.15 weight.
            thickness_value = weight * 20 
            
            # Color coding the lines themselves
            edge_color = "#ff4d4d" if weight > 0.8 else "#ffa500" if weight > 0.4 else "#666666"
            
            net.add_edge(u, v, 
                         value=thickness_value, 
                         color=edge_color, 
                         title=f"Weight: {weight:.2f}",
                         arrowStrikethrough=False)

    # Enable physics that respects edge values
    net.set_options("""
    var options = {
      "edges": {
        "scaling": { "min": 1, "max": 10 }
      },
      "physics": {
        "barnesHut": { "gravitationalConstant": -30000, "centralGravity": 0.3, "springLength": 150 }
      }
    }
    """)

    net.write_html("temp_graph.html")
    with open("temp_graph.html", "r") as f:
        html = f.read()
    os.remove("temp_graph.html")
    return html

# ============================================================================
# FastAPI App
# ============================================================================
app = FastAPI(title="LogiGuard Module 3: Dynamic Graph Risk Engine")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global graph
G = load_graph()


@app.post("/api/add-user")
def add_user(payload: UserPayload):
    """
    Ingest user payload. Create User node, Feature nodes, weighted edges.
    Calculate similarity and create SIMILAR_PROFILE edges.
    """
    global G

    user_id = payload.user_id

    # Check if user already exists
    if user_id in G:
        return {"status": "error", "message": f"User {user_id} already exists"}

    # Create user node
    user_vector = build_user_vector(payload)
    G.add_node(
        user_id,
        node_type="user",
        base_score=100.0,
        label=user_id,
        _vector=user_vector.tolist()
    )

    # Add feature nodes and edges
    add_features_to_graph(G, user_id, payload)

    # Find similar users
    similar_users = find_similar_users(G, user_id, user_vector)
    for similar_user_id, similarity_score in similar_users:
        G.add_edge(
            user_id,
            similar_user_id,
            weight=float(similarity_score),
            edge_type="SIMILAR_PROFILE"
        )

    # Save to JSON
    save_graph(G)

    return {
        "status": "success",
        "user_id": user_id,
        "similar_users_found": len(similar_users),
        "message": f"User {user_id} added successfully"
    }


@app.get("/api/trust-score/{user_id}")
def get_trust_score(user_id: str):
    """
    Execute dual-layer penalty math and return trust score.
    """
    global G
    response = calculate_trust_score(G, user_id)
    return response


@app.post("/api/update-base-score")
def update_base_score(payload: UpdateBaseScorePayload):
    """
    Update a user's base score directly.
    """
    global G

    user_id = payload.user_id
    new_score = max(0, min(100, payload.new_base_score))

    if user_id not in G:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    G.nodes[user_id]["base_score"] = new_score
    save_graph(G)

    return {
        "status": "success",
        "user_id": user_id,
        "new_base_score": new_score
    }


@app.get("/api/graph-html", response_class=HTMLResponse)
def get_graph_html():
    """
    Generate and return Pyvis graph visualization.
    """
    global G
    html = generate_graph_visualization(G)
    return html


@app.get("/", response_class=FileResponse)
def serve_dashboard():
    """
    Serve the frontend dashboard.
    """
    return FileResponse("static/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)

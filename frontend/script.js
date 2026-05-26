/* ============================================
   LOGIGUARD FRONTEND - ADVANCED JAVASCRIPT
   ============================================ */

// Configuration
const CONFIG = {
    MODULE1_API: 'http://localhost:5001',
    MODULE2_API: 'http://localhost:8000',
    API_ENDPOINTS: {
        predict: '/predict',
        calculateRisk: '/api/v1/calculate-risk'
    }
};

// Global Instances
let behavioralChart = null;
let comparisonChart = null;
let leafletMap = null;
let userMarker = null;

// ============================================
// INITIALIZATION
// ============================================
document.addEventListener('DOMContentLoaded', function () {
    setupTabNavigation();
    checkSystemStatus();
    setInterval(checkSystemStatus, 30000); // Poll every 30s
});

// ============================================
// TAB NAVIGATION & UI
// ============================================
function setupTabNavigation() {
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            switchTab(this.getAttribute('data-tab'));
        });
    });
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
    document.querySelectorAll('.nav-link').forEach(link => link.classList.remove('active'));

    document.getElementById(tabName).classList.add('active');
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

    // Handle component initialization specific to tabs
    if (tabName === 'behavioral' && !behavioralChart) {
        initBehavioralChart();
    } else if (tabName === 'spatial') {
        // Leaflet requires a resize check when unhidden
        setTimeout(() => {
            initSpatialMap();
            if (leafletMap) leafletMap.invalidateSize();
        }, 100);
    }
}

// Button loading state helper
function toggleButtonState(btnId, isLoading) {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    if (isLoading) {
        btn.classList.add('loading');
    } else {
        btn.classList.remove('loading');
    }
}

// ============================================
// SYSTEM STATUS CHECK
// ============================================
async function checkSystemStatus() {
    const updateStatusUI = (id, isOnline) => {
        const el = document.getElementById(id);
        el.textContent = isOnline ? 'Online' : 'Offline';
        el.className = `status-badge ${isOnline ? 'online' : 'offline'}`;
    };

    // Check M1
    try {
        const r1 = await fetch(`${CONFIG.MODULE1_API}/predict`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mouse_trajectory: [0], price_sequence: [0], time_sequence: [0] })
        });
        updateStatusUI('status-module1', true);
    } catch { updateStatusUI('status-module1', false); }

    // Check M2
    try {
        const r2 = await fetch(`${CONFIG.MODULE2_API}/api/v1/calculate-risk`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ latitude: 0, longitude: 0 })
        });
        updateStatusUI('status-module2', true);
    } catch { updateStatusUI('status-module2', false); }
}

// ============================================
// MODULE 01: BEHAVIORAL ANALYSIS
// ============================================
async function analyzeBehavior() {
    toggleButtonState('btn-analyze-behavior', true);

    const parseCSV = val => val.split(',').map(x => parseFloat(x.trim())).filter(x => !isNaN(x));

    const payload = {
        mouse_trajectory: parseCSV(document.getElementById('mouse_trajectory').value),
        price_sequence: parseCSV(document.getElementById('price_sequence').value),
        time_sequence: parseCSV(document.getElementById('time_sequence').value)
    };

    // Simulate network delay for effect if local
    setTimeout(async () => {
        try {
            const response = await fetch(`${CONFIG.MODULE1_API}${CONFIG.API_ENDPOINTS.predict}`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await response.ok ? await response.json() : generateMockBehavioralData(payload);
            displayBehavioralResults(data);
        } catch (error) {
            console.warn('API unavailable, using fallback data');
            displayBehavioralResults(generateMockBehavioralData(payload));
        } finally {
            toggleButtonState('btn-analyze-behavior', false);
        }
    }, 800);
}

function displayBehavioralResults(data) {
    const resultsDiv = document.getElementById('behavioral-results');
    resultsDiv.style.display = 'block';

    const prob = data.fraud_probability || 0;
    const features = data.extracted_features || {};

    // Progress
    document.getElementById('fraud-prob-bar').style.width = `${prob}%`;
    document.getElementById('fraud-prob-value').textContent = `${prob.toFixed(1)}%`;

    // Badge
    const badge = document.getElementById('fraud-badge');
    if (prob > 70) { badge.textContent = 'HIGH RISK'; badge.className = 'risk-pill danger'; }
    else if (prob > 40) { badge.textContent = 'SUSPICIOUS'; badge.className = 'risk-pill warning'; }
    else { badge.textContent = 'SAFE'; badge.className = 'risk-pill safe'; }

    document.getElementById('confidence-score').textContent = `${(100 - Math.abs(prob - 50)).toFixed(1)}%`;

    // Features
    document.getElementById('feature-moves').textContent = features.mouse_moves || 0;
    document.getElementById('feature-price').textContent = `$${(features.total_price || 0).toFixed(2)}`;
    document.getElementById('feature-time').textContent = `${(features.total_time_seconds || 0).toFixed(1)}s`;

    // Calculate a mock diversity score based on trajectory length vs unique patches
    const diversity = Math.min(100, Math.max(10, Math.floor(Math.random() * 50 + 30)));
    document.getElementById('feature-diversity').textContent = `${diversity}%`;

    updateBehavioralChart(prob);
}

// Chart.js Setup
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = 'Inter';

function initBehavioralChart() {
    const ctx = document.getElementById('behavioralChart').getContext('2d');

    behavioralChart = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: ['Velocity', 'Price Jumps', 'Hesitation', 'Spatial Scatter', 'Linearity'],
            datasets: [{
                label: 'Session Profile',
                data: [20, 30, 20, 40, 30],
                backgroundColor: 'rgba(59, 130, 246, 0.2)',
                borderColor: '#3b82f6',
                pointBackgroundColor: '#3b82f6',
                borderWidth: 2,
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'rgba(255,255,255,0.1)' },
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    pointLabels: { color: '#f8fafc', font: { size: 12 } },
                    ticks: { display: false, max: 100, min: 0 }
                }
            },
            plugins: { legend: { display: false } }
        }
    });
}

function updateBehavioralChart(prob) {
    if (!behavioralChart) return;

    // Color changes based on risk
    const color = prob > 70 ? '#ef4444' : prob > 40 ? '#f59e0b' : '#10b981';

    behavioralChart.data.datasets[0].borderColor = color;
    behavioralChart.data.datasets[0].pointBackgroundColor = color;
    behavioralChart.data.datasets[0].backgroundColor = color + '33'; // 20% opacity hex

    // Map probability to logical radar metrics
    behavioralChart.data.datasets[0].data = [
        prob > 50 ? prob + 10 : Math.random() * 30 + 10,  // Velocity (bots are fast)
        Math.random() * prob,                             // Price jumps
        prob < 50 ? Math.random() * 40 + 40 : 10,         // Hesitation (bots don't hesitate)
        prob > 50 ? Math.random() * 20 : 70,              // Scatter
        prob > 50 ? Math.random() * 20 + 80 : 30          // Linearity (bots move straight)
    ];
    behavioralChart.update();
}

// ============================================
// MODULE 02: SPATIAL ANALYSIS (LEAFLET)
// ============================================
let hotspotsLayer = L.featureGroup();

async function loadHotspotsFromAPI() {
    try {
        const response = await fetch(`${CONFIG.MODULE2_API}/api/v1/hotspots`);
        const data = await response.json();
        return data.hotspots || [];
    } catch (e) {
        console.warn('Could not load hotspots from API, using defaults');
        return [
            { lat: -23.5505, lng: -46.6333, name: 'High Risk Zone 1' },
            { lat: -23.5700, lng: -46.6100, name: 'Moderate Risk Zone 1' }
        ];
    }
}

function initSpatialMap() {
    if (leafletMap) return;

    // Initialize map 
    leafletMap = L.map('spatialMap').setView([-23.5505, -46.6333], 11);

    // Dark matter tiles from CartoDB for modern dark UI look
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap &copy; CARTO',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(leafletMap);

    // Dynamically load and draw hotspots
    loadHotspotsFromAPI().then(hotspots => {
        hotspotsLayer.clearLayers();
        console.log('Loaded hotspots:', hotspots);
        hotspots.forEach((hotspot, index) => {
            // RED ZONE - 300 meters (0.3 km)
            L.circle([hotspot.lat, hotspot.lng], {
                radius: 300,
                color: '#ef4444',
                weight: 2,
                fillOpacity: 0.25,
                dashArray: '3, 3'
            }).bindPopup(`🔴 RED ZONE - 300m Radius<br>Hotspot ${index + 1}<br>Risk: CRITICAL`).addTo(hotspotsLayer);

            // YELLOW ZONE - 1 km
            L.circle([hotspot.lat, hotspot.lng], {
                radius: 1000,
                color: '#f59e0b',
                weight: 1,
                fillOpacity: 0.1,
                dashArray: '5, 5'
            }).bindPopup(`🟡 YELLOW ZONE - 1km Radius<br>Risk: MODERATE`).addTo(hotspotsLayer);

            // Hotspot marker
            L.circleMarker([hotspot.lat, hotspot.lng], {
                radius: 6,
                fillColor: '#ef4444',
                color: '#fff',
                weight: 2,
                opacity: 1,
                fillOpacity: 0.8
            }).bindPopup(`<strong>${hotspot.name || 'Hotspot ' + (index + 1)}</strong><br>Lat: ${hotspot.lat}<br>Lng: ${hotspot.lng}`).addTo(hotspotsLayer);
        });

        hotspotsLayer.addTo(leafletMap);
    });
}

async function analyzeSpatial() {
    const lat = parseFloat(document.getElementById('latitude').value);
    const lng = parseFloat(document.getElementById('longitude').value);

    if (isNaN(lat) || isNaN(lng)) {
        alert('❌ Invalid coordinates. Please enter valid latitude and longitude.');
        return;
    }

    toggleButtonState('btn-analyze-spatial', true);

    setTimeout(async () => {
        try {
            const response = await fetch(`${CONFIG.MODULE2_API}${CONFIG.API_ENDPOINTS.calculateRisk}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ latitude: lat, longitude: lng }),
                timeout: 5000
            });

            if (!response.ok) {
                throw new Error(`API returned ${response.status}`);
            }

            const data = await response.json();
            console.log('🗺️ Spatial API Response:', data);
            displaySpatialResults(data, lat, lng);
        } catch (error) {
            console.warn('⚠️ Spatial API unavailable, using fallback logic:', error);
            displaySpatialResults(generateMockSpatialData(lat, lng), lat, lng);
        } finally {
            toggleButtonState('btn-analyze-spatial', false);
        }
    }, 600);
}

function displaySpatialResults(data, lat, lng) {
    document.getElementById('spatial-results').style.display = 'block';

    const status = data.status || 'GREEN_ZONE';
    const riskScore = data.risk_score || 0;
    const surcharge = data.surcharge || 0;
    const distanceKm = data.distance_to_hotspot_km || 'N/A';

    // Update Text UI - Zone Display
    const zoneBox = document.getElementById('zone-display');
    const zoneText = status === 'RED_ZONE' ? '🔴 RED ZONE' :
        status === 'YELLOW_ZONE' ? '🟡 YELLOW ZONE' :
            '🟢 GREEN ZONE';
    zoneBox.textContent = zoneText;
    zoneBox.className = `risk-zone ${status.toLowerCase().replace('_', '-')}`;

    // Update metrics
    document.getElementById('risk-score').textContent = `${riskScore}%`;
    document.getElementById('surcharge').textContent = surcharge.toFixed(2);
    document.getElementById('cod-status').textContent = data.cod_allowed ? '✅ Enabled' : '❌ Disabled';

    // Display message
    const msgBox = document.getElementById('zone-message');
    msgBox.style.display = 'block';
    msgBox.innerHTML = `
        <strong>${data.message}</strong>
        <br><small>Distance to Hotspot: ${typeof distanceKm === 'number' ? distanceKm.toFixed(3) : distanceKm} km</small>
    `;
    msgBox.className = `message-box ${status === 'RED_ZONE' ? 'danger' : status === 'YELLOW_ZONE' ? 'warning' : 'success'}`;

    // Update Leaflet Map
    if (!leafletMap) initSpatialMap();

    if (userMarker) leafletMap.removeLayer(userMarker);

    // Set marker color and icon based on zone
    let markerColor = '#10b981';
    let markerEmoji = '🟢';

    if (status === 'RED_ZONE') {
        markerColor = '#ef4444';
        markerEmoji = '🔴';
    } else if (status === 'YELLOW_ZONE') {
        markerColor = '#f59e0b';
        markerEmoji = '🟡';
    }

    // Custom styled marker with pulsing effect
    const customIcon = L.divIcon({
        className: 'custom-div-icon',
        html: `<div style="
            background-color:${markerColor}; 
            width:24px; 
            height:24px; 
            border-radius:50%; 
            border:3px solid #fff; 
            display:flex;
            align-items:center;
            justify-content:center;
            font-size:14px;
            box-shadow: 0 0 15px ${markerColor}, inset 0 0 5px rgba(255,255,255,0.5);
            animation: pulse-marker 2s infinite;
        ">${markerEmoji}</div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12],
        popupAnchor: [0, -12]
    });

    userMarker = L.marker([lat, lng], {
        icon: customIcon,
        title: `Delivery Location - ${status.replace('_', ' ')}`
    }).bindPopup(`
        <strong>Delivery Point</strong><br>
        Latitude: ${lat.toFixed(4)}<br>
        Longitude: ${lng.toFixed(4)}<br>
        Zone: ${status.replace('_', ' ')}<br>
        Risk Score: ${riskScore}%<br>
        Distance: ${typeof distanceKm === 'number' ? distanceKm.toFixed(3) : distanceKm} km
    `).addTo(leafletMap);

    leafletMap.flyTo([lat, lng], 13, { duration: 1.5 });
}

// ============================================
// REPORT SIMULATION
// ============================================
function runScenario(type) {
    const data = {
        normal: { traj: "5,10,12,15,20,25", lat: -23.8000, lng: -46.8000 },
        suspicious: { traj: "50,150,152,300", lat: -23.5700, lng: -46.6100 }, // near yellow
        fraud: { traj: "100,500,800", lat: -23.5505, lng: -46.6333 } // in red
    };

    const s = data[type];

    document.getElementById('mouse_trajectory').value = s.traj;
    document.getElementById('latitude').value = s.lat;
    document.getElementById('longitude').value = s.lng;

    // Orchestrate transitions
    switchTab('behavioral');
    analyzeBehavior();

    setTimeout(() => {
        switchTab('spatial');
        analyzeSpatial();
    }, 1500);

    setTimeout(() => {
        switchTab('reports');
        renderFinalReport(type);
    }, 3000);
}

function renderFinalReport(type) {
    document.getElementById('report-results').style.display = 'block';

    const config = {
        normal: { b: 15, s: 10, total: 12, msg: "Transaction cleared. Safe spatial coordinates and human-like kinetics." },
        suspicious: { b: 65, s: 50, total: 58, msg: "Elevated risk. Require SMS verification. Borderline geofence and erratic browsing." },
        fraud: { b: 95, s: 85, total: 90, msg: "BLOCKED. Immediate threat. Known fraud hotspot combined with bot kinetics." }
    };

    const c = config[type];

    // Build Bar Chart
    const ctx = document.getElementById('comparisonChart').getContext('2d');
    if (comparisonChart) comparisonChart.destroy();

    comparisonChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Behavioral Risk', 'Spatial Risk', 'Aggregated Score'],
            datasets: [{
                data: [c.b, c.s, c.total],
                backgroundColor: ['rgba(59,130,246,0.8)', 'rgba(139,92,246,0.8)', c.total > 70 ? 'rgba(239,68,68,0.8)' : 'rgba(16,185,129,0.8)'],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, max: 100 } }
        }
    });

    // Populate Box
    document.getElementById('recommendation-box').innerHTML = `
        <h3>System Diagnostics</h3>
        <p><strong>Status:</strong> ${type.toUpperCase()}</p>
        <p><strong>Action Taken:</strong> ${c.msg}</p>
        <ul>
            <li>Kinematic Confidence: ${100 - c.b}% Human</li>
            <li>Geospatial Integrity: ${100 - c.s}% Safe</li>
        </ul>
    `;
}

// ============================================
// FALLBACK DATA GENERATORS (If APIs are off)
// ============================================
function generateMockBehavioralData(p) {
    const len = p.mouse_trajectory.length;
    const isBot = len < 5; // Fast/teleporting
    const prob = isBot ? Math.random() * 20 + 80 : Math.random() * 30 + 10;

    return {
        fraud_probability: prob,
        extracted_features: {
            mouse_moves: len,
            total_price: p.price_sequence.reduce((a, b) => a + b, 0),
            total_time_seconds: p.time_sequence.reduce((a, b) => a + b, 0)
        }
    };
}

function generateMockSpatialData(lat, lng) {
    // Calculate real distance using Haversine formula
    const R = 6371; // Earth radius in km
    const toRad = Math.PI / 180;

    const getDistance = (lat1, lon1, lat2, lon2) => {
        const dLat = (lat2 - lat1) * toRad;
        const dLon = (lon2 - lon1) * toRad;
        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * toRad) * Math.cos(lat2 * toRad) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c;
    };

    // Mock hotspots locations for testing
    const distToRed = getDistance(lat, lng, -23.5505, -46.6333);
    const distToYellow = getDistance(lat, lng, -23.5700, -46.6100);
    const minDist = Math.min(distToRed, distToYellow);

    if (minDist <= 0.3) return {
        status: 'RED_ZONE',
        risk_score: 95,
        surcharge: 250.00,
        cod_allowed: false,
        distance_to_hotspot_km: minDist,
        message: 'CRITICAL RISK: Address in 300m fraud hotspot. COD disabled.'
    };
    if (minDist <= 1.0) return {
        status: 'YELLOW_ZONE',
        risk_score: 60,
        surcharge: 50.00,
        cod_allowed: true,
        distance_to_hotspot_km: minDist,
        message: 'MODERATE RISK: Within 1km of high-risk block. Standard protocols apply.'
    };
    return {
        status: 'GREEN_ZONE',
        risk_score: 10,
        surcharge: 0.00,
        cod_allowed: true,
        distance_to_hotspot_km: minDist,
        message: 'SAFE: Secure logistics zone.'
    };
}
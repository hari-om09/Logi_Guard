#!/bin/bash

# ============================================
# LogiGuard - Quick Start Script
# ============================================
# This script starts all modules and opens the frontend

echo "╔════════════════════════════════════════╗"
echo "║     LogiGuard - Fraud Detection        ║"
echo "║            Quick Start                 ║"
echo "╚════════════════════════════════════════╝"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo -e "${BLUE}📁 Working directory: $SCRIPT_DIR${NC}"
echo ""

# ============================================
# Directory Checks
# ============================================
if [ ! -d "module_01" ]; then
    echo -e "${RED}❌ Error: module_01 directory not found${NC}"
    echo "Please run this script from the LogiGuard root directory"
    exit 1
fi

if [ ! -d "module_02" ]; then
    echo -e "${RED}❌ Error: module_02 directory not found${NC}"
    echo "Please run this script from the LogiGuard root directory"
    exit 1
fi

if [ ! -d "module_03" ]; then
    echo -e "${RED}❌ Error: module_03 directory not found${NC}"
    echo "Please run this script from the LogiGuard root directory"
    exit 1
fi

if [ ! -d "frontend" ]; then
    echo -e "${RED}❌ Error: frontend directory not found${NC}"
    echo "Frontend files may not be installed"
    exit 1
fi

# ============================================
# Python Environment Check
# ============================================
echo -e "${YELLOW}⚙️  Checking Python environment...${NC}"

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8 or higher${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓ Found Python $PYTHON_VERSION${NC}"

# ============================================
# Package Checks
# ============================================
echo ""
echo -e "${YELLOW}📦 Checking required packages...${NC}"

# FastAPI + Uvicorn
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo -e "${RED}FastAPI not found. Installing...${NC}"
    pip install fastapi uvicorn
else
    echo -e "${GREEN}✓ FastAPI installed${NC}"
fi

# scikit-learn
if ! python3 -c "import sklearn" 2>/dev/null; then
    echo -e "${RED}scikit-learn not found. Installing...${NC}"
    pip install scikit-learn joblib numpy pandas
else
    echo -e "${GREEN}✓ scikit-learn installed${NC}"
fi

# NetworkX (required by module_03)
if ! python3 -c "import networkx" 2>/dev/null; then
    echo -e "${RED}networkx not found. Installing...${NC}"
    pip install networkx
else
    echo -e "${GREEN}✓ networkx installed${NC}"
fi

# Pyvis (required by module_03 for graph visualization)
if ! python3 -c "import pyvis" 2>/dev/null; then
    echo -e "${RED}pyvis not found. Installing...${NC}"
    pip install pyvis
else
    echo -e "${GREEN}✓ pyvis installed${NC}"
fi

# ============================================
# Start Modules
# ============================================
echo ""
echo -e "${YELLOW}🚀 Starting modules...${NC}"
echo ""

# --- Module 01 ---
echo -e "${BLUE}Starting Module 01 (Behavioral Analysis - FastAPI :5001)${NC}"
cd "$SCRIPT_DIR/module_01/src"
python3 app.py > /tmp/module1.log 2>&1 &
MODULE1_PID=$!
echo "PID: $MODULE1_PID"
sleep 2

if ps -p $MODULE1_PID > /dev/null; then
    echo -e "${GREEN}✓ Module 01 started (PID: $MODULE1_PID)${NC}"
else
    echo -e "${RED}❌ Failed to start Module 01${NC}"
    cat /tmp/module1.log
    exit 1
fi

echo ""

# --- Module 02 ---
echo -e "${BLUE}Starting Module 02 (Spatial Intelligence - FastAPI :8000)${NC}"
cd "$SCRIPT_DIR/module_02/src"
python3 app.py > /tmp/module2.log 2>&1 &
MODULE2_PID=$!
echo "PID: $MODULE2_PID"
sleep 2

if ps -p $MODULE2_PID > /dev/null; then
    echo -e "${GREEN}✓ Module 02 started (PID: $MODULE2_PID)${NC}"
else
    echo -e "${RED}❌ Failed to start Module 02${NC}"
    cat /tmp/module2.log
    kill $MODULE1_PID
    exit 1
fi

echo ""

# --- Module 03 ---
echo -e "${BLUE}Starting Module 03 (Dynamic Graph Risk Engine - FastAPI :8001)${NC}"
cd "$SCRIPT_DIR/module_03"
python3 main.py > /tmp/module3.log 2>&1 &
MODULE3_PID=$!
echo "PID: $MODULE3_PID"
sleep 2

if ps -p $MODULE3_PID > /dev/null; then
    echo -e "${GREEN}✓ Module 03 started (PID: $MODULE3_PID)${NC}"
else
    echo -e "${RED}❌ Failed to start Module 03${NC}"
    cat /tmp/module3.log
    kill $MODULE1_PID $MODULE2_PID
    exit 1
fi

# ============================================
# Summary
# ============================================
echo ""
echo "╔════════════════════════════════════════╗"
echo "║      ✓ All modules started!            ║"
echo "╚════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}API Endpoints:${NC}"
echo "  Module 01 (Behavioral Analysis):    http://localhost:5001"
echo "  Module 02 (Spatial Intelligence):   http://localhost:8000"
echo "  Module 03 (Graph Risk Engine):      http://localhost:8001"
echo "  Module 03 (Graph Visualization):    http://localhost:8001/api/graph-html"
echo ""
echo -e "${YELLOW}Frontend: file://$SCRIPT_DIR/frontend/indexV2.html${NC}"
echo ""

# Open frontend in browser
if command -v open &> /dev/null; then
    echo "Opening frontend in browser..."
    open "file://$SCRIPT_DIR/frontend/index.html"
elif command -v xdg-open &> /dev/null; then
    echo "Opening frontend in browser..."
    xdg-open "file://$SCRIPT_DIR/frontend/index.html"
elif command -v start &> /dev/null; then
    echo "Opening frontend in browser..."
    start "file://$SCRIPT_DIR/frontend/index.html"
else
    echo -e "${YELLOW}⚠️  Please open the frontend manually:${NC}"
    echo "file://$SCRIPT_DIR/frontend/index.html"
fi

echo ""
echo -e "${BLUE}📊 LogiGuard is running!${NC}"
echo ""
echo -e "${YELLOW}Logs:${NC}"
echo "  Module 01: tail -f /tmp/module1.log"
echo "  Module 02: tail -f /tmp/module2.log"
echo "  Module 03: tail -f /tmp/module3.log"
echo ""
echo -e "${YELLOW}To stop:${NC}"
echo "  Press Ctrl+C or run: kill $MODULE1_PID $MODULE2_PID $MODULE3_PID"
echo ""

# Graceful shutdown for all three modules
trap "
    echo -e '${YELLOW}Shutting down all modules...${NC}'
    kill $MODULE1_PID $MODULE2_PID $MODULE3_PID 2>/dev/null
    wait $MODULE1_PID $MODULE2_PID $MODULE3_PID 2>/dev/null
    echo -e '${GREEN}✓ Shutdown complete${NC}'
    exit 0
" SIGINT SIGTERM

wait $MODULE1_PID $MODULE2_PID $MODULE3_PID

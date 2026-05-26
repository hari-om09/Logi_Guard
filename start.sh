#!/bin/bash

# ============================================
# LogiGuard - Quick Start Script
# ============================================
# This script starts both modules and opens the frontend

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

# Check if modules exist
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

if [ ! -d "frontend" ]; then
    echo -e "${RED}❌ Error: frontend directory not found${NC}"
    echo "Frontend files may not be installed"
    exit 1
fi

echo -e "${YELLOW}⚙️  Checking Python environment...${NC}"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8 or higher${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓ Found Python $PYTHON_VERSION${NC}"

echo ""
echo -e "${YELLOW}📦 Checking required packages...${NC}"

# Check FastAPI
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo -e "${RED}FastAPI not found. Installing...${NC}"
    pip install fastapi uvicorn
else
    echo -e "${GREEN}✓ FastAPI installed${NC}"
fi

# Check scikit-learn
if ! python3 -c "import sklearn" 2>/dev/null; then
    echo -e "${RED}scikit-learn not found. Installing...${NC}"
    pip install scikit-learn joblib numpy pandas
else
    echo -e "${GREEN}✓ scikit-learn installed${NC}"
fi

echo ""
echo -e "${YELLOW}🚀 Starting modules...${NC}"
echo ""

# Start Module 01 (FastAPI) in background
echo -e "${BLUE}Starting Module 01 (Behavioral Analysis - FastAPI)${NC}"
cd "$SCRIPT_DIR/module_01/src"
python3 app.py > /tmp/module1.log 2>&1 &
MODULE1_PID=$!
echo "PID: $MODULE1_PID"

# Wait a bit for Module 01 to start
sleep 2

# Check if Module 01 started successfully
if ps -p $MODULE1_PID > /dev/null; then
    echo -e "${GREEN}✓ Module 01 started (PID: $MODULE1_PID)${NC}"
else
    echo -e "${RED}❌ Failed to start Module 01${NC}"
    cat /tmp/module1.log
    exit 1
fi

echo ""

# Start Module 02 (FastAPI) in background
echo -e "${BLUE}Starting Module 02 (Spatial Intelligence - FastAPI)${NC}"
cd "$SCRIPT_DIR/module_02/src"
python3 app.py > /tmp/module2.log 2>&1 &
MODULE2_PID=$!
echo "PID: $MODULE2_PID"

# Wait a bit for Module 02 to start
sleep 2

# Check if Module 02 started successfully
if ps -p $MODULE2_PID > /dev/null; then
    echo -e "${GREEN}✓ Module 02 started (PID: $MODULE2_PID)${NC}"
else
    echo -e "${RED}❌ Failed to start Module 02${NC}"
    cat /tmp/module2.log
    kill $MODULE1_PID
    exit 1
fi

echo ""
echo "╔════════════════════════════════════════╗"
echo "║      ✓ All modules started!            ║"
echo "╚════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}API Endpoints:${NC}"
echo "  Module 01 (FastAPI): http://localhost:5001"
echo "  Module 02 (FastAPI): http://localhost:8000"
echo ""
echo -e "${YELLOW}Frontend: file://$SCRIPT_DIR/frontend/index.html${NC}"
echo ""

# Try to open the frontend in default browser
if command -v open &> /dev/null; then
    # macOS
    echo "Opening frontend in browser..."
    open "file://$SCRIPT_DIR/frontend/index.html"
elif command -v xdg-open &> /dev/null; then
    # Linux
    echo "Opening frontend in browser..."
    xdg-open "file://$SCRIPT_DIR/frontend/index.html"
elif command -v start &> /dev/null; then
    # Windows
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
echo ""
echo -e "${YELLOW}To stop:${NC}"
echo "  Press Ctrl+C or run: kill $MODULE1_PID $MODULE2_PID"
echo ""

# Keep script running and handle graceful shutdown
trap "
    echo -e '${YELLOW}Shutting down...${NC}'
    kill $MODULE1_PID $MODULE2_PID 2>/dev/null
    wait $MODULE1_PID $MODULE2_PID 2>/dev/null
    echo -e '${GREEN}✓ Shutdown complete${NC}'
    exit 0
" SIGINT SIGTERM

# Wait for both processes
wait $MODULE1_PID $MODULE2_PID

#!/bin/bash
# ============================================
# Local Development Setup Script
# Runs backend and frontend locally (no Docker)
# ============================================

set -e

echo "🚀 Starting Spinach Knowledge Bot - Local Development Mode"
echo "==========================================================="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Change to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)

# ============================================
# 1. Check Prerequisites
# ============================================
echo -e "\n${BLUE}📋 Checking prerequisites...${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}⚠️  Python 3 not found. Please install Python 3.9+${NC}"
    exit 1
fi
echo "✓ Python 3 found: $(python3 --version)"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}⚠️  Node.js not found. Please install Node.js 18+${NC}"
    exit 1
fi
echo "✓ Node.js found: $(node --version)"

# Check npm
if ! command -v npm &> /dev/null; then
    echo -e "${YELLOW}⚠️  npm not found. Please install npm${NC}"
    exit 1
fi
echo "✓ npm found: $(npm --version)"

# ============================================
# 2. Backend Setup
# ============================================
echo -e "\n${BLUE}🐍 Setting up backend...${NC}"

cd "$PROJECT_ROOT/backend"

# Check for .env file
if [ ! -f .env ]; then
    if [ -f .env.local ]; then
        echo "📝 Copying .env.local to .env"
        cp .env.local .env
    else
        echo -e "${YELLOW}⚠️  No .env or .env.local found. Please create one from .env.example${NC}"
        echo "   Run: cp .env.example .env.local && cp .env.local .env"
        exit 1
    fi
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip3 install -r requirements.txt

echo -e "${GREEN}✓ Backend setup complete${NC}"

# ============================================
# 3. Frontend Setup
# ============================================
echo -e "\n${BLUE}⚛️  Setting up frontend...${NC}"

cd "$PROJECT_ROOT/frontend"

# Check for .env file
if [ ! -f .env ]; then
    if [ -f .env.local ]; then
        echo "📝 Copying .env.local to .env"
        cp .env.local .env
    else
        echo -e "${YELLOW}⚠️  No .env or .env.local found. Please create one from .env.example${NC}"
        echo "   Run: cp .env.example .env.local && cp .env.local .env"
        exit 1
    fi
fi

# Install Node dependencies
echo "📦 Installing Node dependencies..."
npm install

echo -e "${GREEN}✓ Frontend setup complete${NC}"

# ============================================
# 4. Start Services
# ============================================
echo -e "\n${BLUE}🚀 Starting services...${NC}"
echo "Press Ctrl+C to stop all services"
echo ""

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Stopping services...${NC}"
    kill 0
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start backend in background
cd "$PROJECT_ROOT/backend"
echo -e "${GREEN}▶️  Starting backend on http://localhost:8000${NC}"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend in background
cd "$PROJECT_ROOT/frontend"
echo -e "${GREEN}▶️  Starting frontend on http://localhost:5173${NC}"
npm run dev &
FRONTEND_PID=$!

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID

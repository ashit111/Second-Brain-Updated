#!/bin/bash
# ============================================
# Docker Development Setup Script
# Runs backend and frontend using Docker Compose
# ============================================

set -e

echo "🐳 Starting Spinach Knowledge Bot - Docker Development Mode"
echo "============================================================"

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

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}⚠️  Docker not found. Please install Docker Desktop${NC}"
    exit 1
fi
echo "✓ Docker found: $(docker --version)"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${YELLOW}⚠️  Docker Compose not found. Please install Docker Compose${NC}"
    exit 1
fi
echo "✓ Docker Compose found"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Docker is not running. Please start Docker Desktop${NC}"
    exit 1
fi
echo "✓ Docker is running"

# ============================================
# 2. Environment Setup
# ============================================
echo -e "\n${BLUE}🔧 Setting up environment...${NC}"

cd "$PROJECT_ROOT"

# Backend environment
if [ ! -f backend/.env.docker ]; then
    echo -e "${YELLOW}⚠️  backend/.env.docker not found. Please create it from backend/.env.example${NC}"
    exit 1
fi
echo "✓ Backend environment configured"

# Frontend environment
if [ ! -f frontend/.env.docker ]; then
    echo -e "${YELLOW}⚠️  frontend/.env.docker not found. Please create it from frontend/.env.example${NC}"
    exit 1
fi
echo "✓ Frontend environment configured"

# ============================================
# 3. Build and Start Services
# ============================================
echo -e "\n${BLUE}🏗️  Building Docker images...${NC}"

# Build images with development target
docker-compose build

echo -e "\n${BLUE}🚀 Starting services...${NC}"
echo "Press Ctrl+C to stop all services"
echo ""

# Start services
docker-compose up

# Note: docker-compose up blocks until Ctrl+C
# Cleanup happens automatically when you stop the containers

#!/bin/bash
# ============================================
# Environment Setup Script
# Creates environment files for different modes
# ============================================

set -e

echo "🔧 Environment Setup for Spinach Knowledge Bot"
echo "==============================================="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Change to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)

# ============================================
# Helper function to prompt for environment type
# ============================================
prompt_env_type() {
    echo -e "\n${BLUE}Which environment do you want to set up?${NC}"
    echo "1) Local development (no Docker)"
    echo "2) Docker development"
    echo "3) Render production"
    echo "4) All environments"
    echo ""
    read -p "Enter your choice (1-4): " choice
    echo ""

    case $choice in
        1) setup_local ;;
        2) setup_docker ;;
        3) setup_render ;;
        4) setup_all ;;
        *) echo -e "${YELLOW}Invalid choice${NC}"; exit 1 ;;
    esac
}

# ============================================
# Local Development Setup
# ============================================
setup_local() {
    echo -e "${BLUE}📝 Setting up local development environment...${NC}\n"

    # Backend
    cd "$PROJECT_ROOT/backend"
    if [ -f .env.local ]; then
        echo "✓ backend/.env.local already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.local
        echo -e "${GREEN}✓ Created backend/.env.local from .env.example${NC}"
        echo -e "${YELLOW}  ⚠️  Please edit backend/.env.local and add your API keys${NC}"
    fi

    # Copy to .env for immediate use
    if [ ! -f .env ]; then
        cp .env.local .env
        echo -e "${GREEN}✓ Created backend/.env${NC}"
    fi

    # Frontend
    cd "$PROJECT_ROOT/frontend"
    if [ -f .env.local ]; then
        echo "✓ frontend/.env.local already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.local
        echo -e "${GREEN}✓ Created frontend/.env.local from .env.example${NC}"
    fi

    # Copy to .env for immediate use
    if [ ! -f .env ]; then
        cp .env.local .env
        echo -e "${GREEN}✓ Created frontend/.env${NC}"
    fi

    echo -e "\n${GREEN}✓ Local environment setup complete!${NC}"
    echo -e "Next steps:"
    echo "  1. Edit backend/.env and add your API keys (ANTHROPIC_API_KEY, PINECONE_API_KEY, ACCESS_TOKEN)"
    echo "  2. Run: ./scripts/dev-local.sh"
}

# ============================================
# Docker Development Setup
# ============================================
setup_docker() {
    echo -e "${BLUE}📝 Setting up Docker development environment...${NC}\n"

    # Backend
    cd "$PROJECT_ROOT/backend"
    if [ -f .env.docker ]; then
        echo "✓ backend/.env.docker already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.docker
        # Update Redis URL for Docker
        sed -i.bak 's|REDIS_URL=redis://localhost:6379|REDIS_URL=redis://redis:6379|g' .env.docker
        rm .env.docker.bak 2>/dev/null || true
        echo -e "${GREEN}✓ Created backend/.env.docker from .env.example${NC}"
        echo -e "${YELLOW}  ⚠️  Please edit backend/.env.docker and add your API keys${NC}"
    fi

    # Frontend
    cd "$PROJECT_ROOT/frontend"
    if [ -f .env.docker ]; then
        echo "✓ frontend/.env.docker already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.docker
        echo -e "${GREEN}✓ Created frontend/.env.docker from .env.example${NC}"
    fi

    echo -e "\n${GREEN}✓ Docker environment setup complete!${NC}"
    echo -e "Next steps:"
    echo "  1. Edit backend/.env.docker and add your API keys"
    echo "  2. Run: ./scripts/dev-docker.sh"
}

# ============================================
# Render Production Setup
# ============================================
setup_render() {
    echo -e "${BLUE}📝 Setting up Render production environment...${NC}\n"

    # Backend
    cd "$PROJECT_ROOT/backend"
    if [ -f .env.render ]; then
        echo "✓ backend/.env.render already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.render
        echo -e "${GREEN}✓ Created backend/.env.render from .env.example${NC}"
    fi

    # Frontend
    cd "$PROJECT_ROOT/frontend"
    if [ -f .env.render ]; then
        echo "✓ frontend/.env.render already exists"
    elif [ -f .env.example ]; then
        cp .env.example .env.render
        echo -e "${GREEN}✓ Created frontend/.env.render from .env.example${NC}"
    fi

    echo -e "\n${GREEN}✓ Render environment setup complete!${NC}"
    echo -e "Next steps:"
    echo "  1. Edit backend/.env.render and frontend/.env.render with production values"
    echo "  2. Add environment variables in Render Dashboard"
    echo "  3. See DEPLOYMENT.md for detailed Render setup instructions"
}

# ============================================
# Setup All Environments
# ============================================
setup_all() {
    setup_local
    echo ""
    setup_docker
    echo ""
    setup_render
}

# ============================================
# Main
# ============================================
prompt_env_type

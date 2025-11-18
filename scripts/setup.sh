#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}🥬 Setting up Spinach Knowledge Bot...${NC}"
echo ""

# Get the project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Check prerequisites
echo -e "${BLUE}📋 Checking prerequisites...${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    echo -e "${YELLOW}Please install Python 3.11 or higher${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✅ Python $PYTHON_VERSION${NC}"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js is not installed${NC}"
    echo -e "${YELLOW}Please install Node.js 20 or higher${NC}"
    exit 1
fi
NODE_VERSION=$(node --version)
echo -e "${GREEN}✅ Node.js $NODE_VERSION${NC}"

# Check npm
if ! command -v npm &> /dev/null; then
    echo -e "${RED}❌ npm is not installed${NC}"
    exit 1
fi
NPM_VERSION=$(npm --version)
echo -e "${GREEN}✅ npm $NPM_VERSION${NC}"

echo ""

# Backend setup
echo -e "${BLUE}🔧 Setting up backend...${NC}"
cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating Python virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate || . venv/Scripts/activate 2>/dev/null || true

# Install dependencies
echo -e "${YELLOW}Installing Python dependencies...${NC}"
pip install --upgrade pip > /dev/null
pip install -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating backend/.env from .env.example...${NC}"
    cp .env.example .env
    
    # Generate a secure access token
    echo -e "${YELLOW}Generating secure ACCESS_TOKEN...${NC}"
    TOKEN=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    
    # Update .env with generated token
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/ACCESS_TOKEN=.*/ACCESS_TOKEN=$TOKEN/" .env
    else
        # Linux
        sed -i "s/ACCESS_TOKEN=.*/ACCESS_TOKEN=$TOKEN/" .env
    fi
    
    echo -e "${GREEN}✅ Generated ACCESS_TOKEN: ${YELLOW}$TOKEN${NC}"
    echo -e "${RED}⚠️  Save this token! You'll need it to login.${NC}"
    echo ""
    echo -e "${YELLOW}⚠️  IMPORTANT: Update backend/.env with your API keys:${NC}"
    echo -e "   - ANTHROPIC_API_KEY (get from https://console.anthropic.com/)"
    echo -e "   - PINECONE_API_KEY (get from https://app.pinecone.io/)"
    echo ""
else
    echo -e "${GREEN}✅ backend/.env already exists${NC}"
fi

cd ..
echo -e "${GREEN}✅ Backend setup complete${NC}"
echo ""

# Frontend setup
echo -e "${BLUE}🎨 Setting up frontend...${NC}"
cd frontend

# Install dependencies
echo -e "${YELLOW}Installing Node.js dependencies...${NC}"
npm install

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating frontend/.env from .env.example...${NC}"
    cp .env.example .env
    echo -e "${GREEN}✅ Created frontend/.env${NC}"
else
    echo -e "${GREEN}✅ frontend/.env already exists${NC}"
fi

cd ..
echo -e "${GREEN}✅ Frontend setup complete${NC}"
echo ""

# Create logs directory
mkdir -p logs

# Summary
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ Setup complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}📝 Next steps:${NC}"
echo ""
echo -e "1. ${BLUE}Update backend/.env with your API keys:${NC}"
echo -e "   ${YELLOW}nano backend/.env${NC}"
echo -e "   Or: ${YELLOW}code backend/.env${NC}"
echo ""
echo -e "   Required keys:"
echo -e "   - ANTHROPIC_API_KEY  (https://console.anthropic.com/)"
echo -e "   - PINECONE_API_KEY   (https://app.pinecone.io/)"
echo ""
echo -e "2. ${BLUE}Start the servers:${NC}"
echo -e "   ${YELLOW}bash scripts/start.sh${NC}"
echo ""
echo -e "3. ${BLUE}Open in browser:${NC}"
echo -e "   ${YELLOW}http://localhost:5173${NC}"
echo ""
echo -e "4. ${BLUE}Login with your ACCESS_TOKEN:${NC}"
echo -e "   ${YELLOW}$TOKEN${NC}"
echo ""
echo -e "${YELLOW}💡 Tip: Run './scripts/health-check.sh' to validate your setup${NC}"
echo ""

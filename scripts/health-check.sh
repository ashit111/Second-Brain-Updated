#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}🥬 Spinach Knowledge Bot - Health Check${NC}"
echo ""

# Get the project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

PASSED=0
FAILED=0

# Function to check a condition
check() {
    local name=$1
    local command=$2
    
    echo -n "Checking $name... "
    
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ PASS${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}❌ FAIL${NC}"
        ((FAILED++))
        return 1
    fi
}

# Check prerequisites
echo -e "${BLUE}📋 Prerequisites${NC}"
check "Python 3" "command -v python3"
check "Node.js" "command -v node"
check "npm" "command -v npm"
echo ""

# Check project structure
echo -e "${BLUE}📁 Project Structure${NC}"
check "backend directory" "[ -d backend ]"
check "frontend directory" "[ -d frontend ]"
check "backend requirements.txt" "[ -f backend/requirements.txt ]"
check "frontend package.json" "[ -f frontend/package.json ]"
echo ""

# Check environment files
echo -e "${BLUE}🔐 Environment Configuration${NC}"
check "backend .env" "[ -f backend/.env ]"
check "frontend .env" "[ -f frontend/.env ]"

if [ -f backend/.env ]; then
    check "ANTHROPIC_API_KEY" "grep -q 'ANTHROPIC_API_KEY=sk-ant-' backend/.env"
    check "PINECONE_API_KEY" "grep -q 'PINECONE_API_KEY=.\\{10,\\}' backend/.env"
    check "ACCESS_TOKEN" "grep -q 'ACCESS_TOKEN=.\\{20,\\}' backend/.env"
fi
echo ""

# Check backend
echo -e "${BLUE}🔧 Backend Services${NC}"

# Check if backend is running
if curl -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Backend is running${NC}"
    ((PASSED++))
    
    # Get health status
    HEALTH_JSON=$(curl -s http://localhost:8000/api/v1/health)
    
    # Check LLM service
    if echo "$HEALTH_JSON" | grep -q '"llm":true'; then
        echo -e "${GREEN}✅ LLM service healthy${NC}"
        ((PASSED++))
    else
        echo -e "${RED}❌ LLM service unhealthy${NC}"
        ((FAILED++))
    fi
    
    # Check Vector Store
    if echo "$HEALTH_JSON" | grep -q '"vector_store":true'; then
        echo -e "${GREEN}✅ Vector store healthy${NC}"
        ((PASSED++))
    else
        echo -e "${RED}❌ Vector store unhealthy${NC}"
        ((FAILED++))
    fi
    
    # Check Cache
    if echo "$HEALTH_JSON" | grep -q '"cache":true'; then
        echo -e "${GREEN}✅ Cache healthy${NC}"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠️  Cache not available (optional)${NC}"
    fi
else
    echo -e "${RED}❌ Backend is not running${NC}"
    echo -e "${YELLOW}   Start with: bash scripts/start.sh${NC}"
    ((FAILED++))
fi
echo ""

# Check frontend
echo -e "${BLUE}🎨 Frontend Services${NC}"
if curl -f http://localhost:5173 > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Frontend is running${NC}"
    ((PASSED++))
else
    echo -e "${RED}❌ Frontend is not running${NC}"
    echo -e "${YELLOW}   Start with: bash scripts/start.sh${NC}"
    ((FAILED++))
fi
echo ""

# Check dependencies
echo -e "${BLUE}📦 Dependencies${NC}"
if [ -d "backend/venv" ]; then
    echo -e "${GREEN}✅ Python virtual environment exists${NC}"
    ((PASSED++))
else
    echo -e "${YELLOW}⚠️  Python virtual environment not found${NC}"
    echo -e "${YELLOW}   Run: cd backend && python3 -m venv venv${NC}"
fi

if [ -d "frontend/node_modules" ]; then
    echo -e "${GREEN}✅ Node modules installed${NC}"
    ((PASSED++))
else
    echo -e "${RED}❌ Node modules not installed${NC}"
    echo -e "${YELLOW}   Run: cd frontend && npm install${NC}"
    ((FAILED++))
fi
echo ""

# Summary
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Summary${NC}"
echo -e "${GREEN}✅ Passed: $PASSED${NC}"
if [ $FAILED -gt 0 ]; then
    echo -e "${RED}❌ Failed: $FAILED${NC}"
fi
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 All checks passed! System is healthy.${NC}"
    echo ""
    echo -e "${BLUE}Next steps:${NC}"
    echo -e "  • Open http://localhost:5173 in your browser"
    echo -e "  • Login with your ACCESS_TOKEN from backend/.env"
    echo -e "  • Start asking questions!"
    echo ""
    exit 0
else
    echo -e "${YELLOW}⚠️  Some checks failed. Please review the errors above.${NC}"
    echo ""
    echo -e "${BLUE}Common fixes:${NC}"
    echo -e "  • Update backend/.env with API keys"
    echo -e "  • Run: bash scripts/setup.sh"
    echo -e "  • Run: bash scripts/start.sh"
    echo -e "  • Check logs/ directory for error details"
    echo ""
    exit 1
fi

#!/bin/bash
set -e

echo "🥬 Setting up Spinach Knowledge Bot development environment..."

# Install Python dependencies
echo "📦 Installing Python dependencies..."
cd backend
pip install --upgrade pip
pip install -r requirements.txt
cd ..

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
cd frontend
npm install
cd ..

# Copy environment files if they don't exist
if [ ! -f "backend/.env" ]; then
    echo "📄 Creating backend .env file from .env.example..."
    cp backend/.env.example backend/.env
    echo "⚠️  Please update backend/.env with your actual API keys and tokens!"
fi

if [ ! -f "frontend/.env" ]; then
    echo "📄 Creating frontend .env file from .env.example..."
    cp frontend/.env.example frontend/.env
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Update backend/.env with your API keys:"
echo "   - ANTHROPIC_API_KEY"
echo "   - PINECONE_API_KEY"
echo "   - ACCESS_TOKEN (generate with: python3 -c \"import secrets; print(secrets.token_urlsafe(32))\")"
echo ""
echo "2. Start the servers:"
echo "   Backend:  cd backend && python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo "   Frontend: cd frontend && npm run dev"
echo ""
echo "   Or use: bash scripts/start.sh"
echo ""
echo "3. Open http://localhost:5173 in your browser"
echo ""

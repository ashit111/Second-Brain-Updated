# 🥬 Spinach Knowledge Bot

An intelligent AI assistant for Rezo.ai's internal operations platform, Spinach. Built with Claude Sonnet 4.5, this RAG-powered chatbot helps team members access and understand Standard Operating Procedures (SOPs) in multiple languages.

## ✨ Features

- **🤖 AI-Powered Q&A**: Get instant answers about SOPs using Claude Sonnet 4.5
- **🔍 RAG Architecture**: Retrieval-Augmented Generation for accurate, context-aware responses
- **🎯 Team-Specific Context**: Tailored responses based on your team and role
- **🌐 Multilingual Support**: Ask in English, Hindi, or Hinglish - get responses in the same language
- **🎤 Voice Input**: Speech-to-text input for hands-free interaction
- **🖼️ Image Support**: Upload screenshots and annotated images for visual SOPs
- **💬 Conversation Memory**: Maintains context across the session
- **⚡ Semantic Caching**: Fast responses with intelligent caching
- **🔐 Secure Authentication**: Token-based access control

## 🏗️ Architecture

- **Frontend**: React + TypeScript + Vite + Ant Design
- **Backend**: FastAPI + Python 3.11
- **LLM**: Claude Sonnet 4.5 (Anthropic)
- **Vector Store**: Pinecone
- **Embeddings**: sentence-transformers (local, no API key needed!)
- **Caching**: Redis
- **Deployment**: Docker + GitHub Codespaces

## 🚀 Quick Start

### Option 1: GitHub Codespaces (Recommended)

1. Click "Code" → "Codespaces" → "Create codespace on main"
2. Wait for the environment to initialize
3. Update `backend/.env` with your API keys
4. Run: `bash scripts/start.sh`
5. Open the forwarded port for frontend (5173)

### Option 2: Docker Compose

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd Spinach-Knowledge-Bot

# 2. Set up environment variables
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 3. Update backend/.env with your keys:
#    - ANTHROPIC_API_KEY
#    - PINECONE_API_KEY
#    - ACCESS_TOKEN

# 4. Start with Docker Compose
docker-compose up -d

# 5. Open http://localhost in your browser
```

### Option 3: Local Development

#### Prerequisites

- Python 3.11+
- Node.js 20+
- Redis (optional, for caching)

#### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your API keys

# Run the server
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Set up environment
cp .env.example .env

# Run dev server
npm run dev
```

Open http://localhost:5173 in your browser.

## 🔑 Environment Variables

### Backend (`backend/.env`)

```env
# Required
ANTHROPIC_API_KEY=your_anthropic_api_key
PINECONE_API_KEY=your_pinecone_api_key
ACCESS_TOKEN=your_secure_token  # Generate: python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Pinecone
PINECONE_INDEX_NAME=spinach-kb
PINECONE_ENVIRONMENT=us-east-1

# Redis (optional)
REDIS_URL=redis://localhost:6379

# LLM Settings
CLAUDE_MODEL=claude-sonnet-4-5-20250929
CLAUDE_TEMPERATURE=0.1
CLAUDE_MAX_TOKENS=2000
```

### Frontend (`frontend/.env`)

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_ENABLE_VOICE_INPUT=true
VITE_ENABLE_IMAGE_UPLOAD=true
VITE_ENABLE_FEEDBACK=true
```

## 📚 Documentation

- [Deployment Guide](DEPLOYMENT.md) - Deploy to various platforms
- [User Guide](USER_GUIDE.md) - How to use the bot
- [Architecture](ARCHITECTURE.md) - Technical architecture details

## 🛠️ Development

### Project Structure

```
Spinach-Knowledge-Bot/
├── backend/              # FastAPI backend
│   ├── app/
│   │   ├── main.py      # FastAPI app
│   │   ├── config.py    # Configuration
│   │   ├── models/      # Pydantic models
│   │   ├── routers/     # API endpoints
│   │   ├── services/    # Business logic
│   │   └── middleware/  # Auth middleware
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/            # React frontend
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── services/    # API client
│   │   ├── store/       # State management
│   │   └── utils/       # Utilities
│   ├── Dockerfile
│   └── package.json
├── .devcontainer/       # GitHub Codespaces config
├── scripts/             # Utility scripts
├── docker-compose.yml
└── README.md
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Code Quality

```bash
# Backend
cd backend
black .
pylint app/

# Frontend
cd frontend
npm run lint
npm run format
```

## 🔐 Security

- Token-based authentication
- Environment variables for secrets
- CORS configuration
- Input validation
- Rate limiting (recommended in production)

## 📈 Monitoring

The bot includes built-in monitoring:

- Health check endpoint: `/api/v1/health`
- System stats: `/api/v1/stats`
- Cache statistics
- Query performance metrics

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

[MIT License](LICENSE)

## 🆘 Support

For issues or questions:

1. Check the [User Guide](USER_GUIDE.md)
2. Review [Deployment Guide](DEPLOYMENT.md)
3. Contact your team administrator

## 🙏 Acknowledgments

- Built with [Claude](https://anthropic.com/claude) by Anthropic
- Powered by [Pinecone](https://www.pinecone.io/) vector database
- UI components from [Ant Design](https://ant.design/)
- Icons from [Ant Design Icons](https://ant.design/components/icon/)

---

Made with 💚 by the Rezo.ai team

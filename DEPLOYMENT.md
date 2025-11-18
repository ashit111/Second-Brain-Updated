# 🚀 Deployment Guide

This comprehensive guide covers all deployment options for Spinach Knowledge Bot, from local development to production hosting.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Local Development (No Docker)](#local-development-no-docker)
- [Docker Development](#docker-development)
- [Production Deployment](#production-deployment)
  - [Render](#render-recommended-for-production)
  - [Railway](#railway)
  - [Self-Hosted Docker](#self-hosted-docker-production)
- [Environment Configuration](#environment-configuration)
- [Helper Scripts](#helper-scripts)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)

---

## Prerequisites

Before deploying, ensure you have:

1. **Anthropic API Key**: Get it from [console.anthropic.com](https://console.anthropic.com/)
2. **Pinecone Account**: Sign up at [pinecone.io](https://www.pinecone.io/)
3. **Pinecone Index**: Create an index named `spinach-kb` with dimension 384
4. **Access Token**: Generate a secure token for authentication

### Generate Access Token

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Quick Start

Choose your development approach:

### Option 1: Local Development (Fastest for iteration)
```bash
# Setup environment
./scripts/setup-env.sh

# Start servers
./scripts/dev-local.sh
```

### Option 2: Docker Development (Test production setup locally)
```bash
# Setup environment
./scripts/setup-env.sh

# Start with Docker
./scripts/dev-docker.sh
```

### Option 3: Production Deployment
See [Render](#render-recommended-for-production) section below.

---

## Local Development (No Docker)

**Best for**: Fast iteration, debugging, local testing
**Requirements**: Python 3.9+, Node.js 18+

### Advantages
- Fastest hot-reload
- Direct access to logs and debugger
- No Docker overhead
- Easy dependency management

### Setup

1. **Environment Setup**
   ```bash
   # Automated setup
   ./scripts/setup-env.sh
   # Choose option 1 for local development

   # Or manual setup
   cp backend/.env.example backend/.env.local
   cp backend/.env.local backend/.env
   cp frontend/.env.example frontend/.env.local
   cp frontend/.env.local frontend/.env
   ```

2. **Edit Environment Variables**
   ```bash
   # Edit backend/.env
   nano backend/.env
   ```

   Add your API keys:
   ```env
   ANTHROPIC_API_KEY=your_key_here
   PINECONE_API_KEY=your_key_here
   ACCESS_TOKEN=your_token_here
   REDIS_URL=redis://localhost:6379  # For local development
   ```

3. **Install Dependencies**
   ```bash
   # Backend
   cd backend
   pip3 install -r requirements.txt

   # Frontend
   cd ../frontend
   npm install
   ```

4. **Start Services (Manual)**
   ```bash
   # Terminal 1: Backend
   cd backend
   python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

   # Terminal 2: Frontend
   cd frontend
   npm run dev
   ```

   **Or use the helper script:**
   ```bash
   ./scripts/dev-local.sh
   ```

5. **Access Application**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Stopping Services

If using the script: Press `Ctrl+C` (it will stop both services)

If running manually: Stop each terminal with `Ctrl+C`

---

## Docker Development

**Best for**: Testing production setup locally, team consistency
**Requirements**: Docker 20.10+, Docker Compose 2.0+

### Advantages
- Matches production environment
- Isolated dependencies
- Easy team onboarding
- Hot-reload enabled (volume mounts)

### Setup

1. **Environment Setup**
   ```bash
   ./scripts/setup-env.sh
   # Choose option 2 for Docker development
   ```

2. **Edit Environment Variables**
   ```bash
   # Backend
   nano backend/.env.docker
   # Frontend
   nano frontend/.env.docker
   ```

3. **Start with Docker Compose**
   ```bash
   # Using helper script (recommended)
   ./scripts/dev-docker.sh

   # Or manually
   docker-compose up

   # Or in detached mode
   docker-compose up -d
   ```

4. **Access Application**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - Redis: localhost:6379

### Docker Commands

```bash
# View logs
docker-compose logs -f

# Rebuild containers
docker-compose build

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Check service status
docker-compose ps
```

---

## Production Deployment

---

## Render (Recommended for Production)

**Best for**: Production deployments with automatic scaling
**Cost**: Free tier available, $7/month for production instances
**Deploy Time**: ~5-10 minutes initial build

### Why Render?
- Free tier with no credit card required
- Automatic HTTPS/SSL certificates
- Built-in health checks
- Automatic deploys from GitHub
- Easy environment variable management

### Backend Deployment

1. **Create New Web Service**
   - Go to [render.com](https://render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub repository

2. **Configure Service**
   ```yaml
   Name: spinach-backend
   Environment: Docker
   Region: Select closest to you (e.g., Oregon US West)
   Branch: main
   Root Directory: backend
   Dockerfile Path: backend/Dockerfile
   Docker Build Context: backend
   Docker Command: (leave empty, uses Dockerfile CMD)
   Instance Type: Free (or Starter for production)
   ```

3. **Advanced Settings**
   - Health Check Path: `/api/v1/health`
   - Auto-Deploy: Yes

4. **Environment Variables**
   Add in Render dashboard (refer to `backend/.env.render` for reference):

   **Required:**
   ```
   ANTHROPIC_API_KEY=your_anthropic_key_here
   PINECONE_API_KEY=your_pinecone_key_here
   ACCESS_TOKEN=your_secure_token_here
   PINECONE_INDEX_NAME=spinach-kb
   PINECONE_ENVIRONMENT=us-east-1
   ```

   **Optional (with defaults):**
   ```
   CLAUDE_MODEL=claude-sonnet-4-5-20250929
   EMBEDDING_MODEL=all-MiniLM-L6-v2
   ENVIRONMENT=production
   LOG_LEVEL=INFO
   ```

   **Redis (Optional - for caching):**
   If using Render's Redis:
   ```
   REDIS_URL=<your-render-redis-internal-url>
   ENABLE_CACHE=True
   ```

5. **Deploy**
   - Click "Create Web Service"
   - Wait for build (~5-8 minutes first time)
   - Note the deployed URL (e.g., `https://spinach-backend.onrender.com`)

### Frontend Deployment

1. **Create Static Site**
   - Click "New +" → "Static Site"
   - Connect your GitHub repository

2. **Configure Build**
   ```yaml
   Name: spinach-frontend
   Branch: main
   Root Directory: frontend
   Build Command: npm install && npm run build
   Publish Directory: dist
   ```

3. **Environment Variables**
   Add in Render dashboard:
   ```
   VITE_API_BASE_URL=https://spinach-backend.onrender.com
   VITE_ENABLE_VOICE_INPUT=true
   VITE_ENABLE_IMAGE_UPLOAD=true
   VITE_ENABLE_FEEDBACK=true
   ```

4. **Deploy**
   - Click "Create Static Site"
   - Wait for build (~2-3 minutes)
   - Access your deployed frontend URL (e.g., `https://spinach-frontend.onrender.com`)

### Post-Deployment Verification

```bash
# Check backend health
curl https://spinach-backend.onrender.com/api/v1/health

# Expected response:
{
  "status": "healthy",
  "services": {
    "pinecone": "healthy",
    "redis": "healthy",
    "claude": "healthy"
  }
}
```

### Render Tips

1. **Free Tier Limitations**
   - Services spin down after 15 min of inactivity
   - First request after spin-down takes ~30 seconds
   - Solution: Use Starter plan ($7/mo) for always-on

2. **Build Time Optimization**
   - Multi-stage Dockerfiles already optimized
   - Layer caching enabled
   - Subsequent builds: ~2-3 minutes

3. **Monitoring**
   - View logs in Render dashboard
   - Set up Uptime monitoring (free tier)
   - Use Render's built-in metrics

---

## Railway

**Best for**: Quick deployments with databases
**Cost**: $5/month credit included

### Deploy with One Click

1. **Backend**
   ```bash
   # Install Railway CLI
   npm install -g @railway/cli

   # Login
   railway login

   # Deploy backend
   cd backend
   railway init
   railway up
   ```

2. **Add Environment Variables**
   ```bash
   railway variables set ANTHROPIC_API_KEY=your_key
   railway variables set PINECONE_API_KEY=your_key
   railway variables set ACCESS_TOKEN=your_token
   ```

3. **Frontend**
   ```bash
   cd ../frontend
   railway init
   railway up
   railway variables set VITE_API_BASE_URL=your_backend_url
   ```

---

## Self-Hosted Docker Production

**Best for**: On-premise deployments, VPS hosting
**Requirements**: Docker 20.10+, Docker Compose 2.0+

### Setup

1. **Clone Repository**
   ```bash
   git clone <your-repo-url>
   cd Spinach-Knowledge-Bot
   ```

2. **Configure Environment**
   ```bash
   # Use setup script
   ./scripts/setup-env.sh
   # Choose option 3 for Render/production

   # Or manually
   cp backend/.env.example backend/.env.render
   cp frontend/.env.example frontend/.env.render

   # Edit with your production values
   nano backend/.env.render
   ```

3. **Update docker-compose.yml for Production**
   Create `docker-compose.prod.yml`:
   ```yaml
   version: '3.8'

   services:
     backend:
       build:
         context: ./backend
         dockerfile: Dockerfile
         target: production  # Use production stage
       env_file:
         - ./backend/.env.render
       restart: always

     frontend:
       build:
         context: ./frontend
         dockerfile: Dockerfile
         target: production  # Use production stage
       env_file:
         - ./frontend/.env.render
       restart: always
   ```

4. **Deploy**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

5. **Verify**
   ```bash
   # Check container status
   docker-compose -f docker-compose.prod.yml ps

   # View logs
   docker-compose -f docker-compose.prod.yml logs -f

   # Health check
   curl http://localhost:8000/api/v1/health
   ```

---

## Environment Configuration

The project uses different environment files for different contexts:

### Environment File Structure

```
backend/
  ├── .env.example      # Template with all variables
  ├── .env.local        # Local development (no Docker)
  ├── .env.docker       # Docker Compose development
  └── .env.render       # Render production reference

frontend/
  ├── .env.example      # Template
  ├── .env.local        # Local development
  ├── .env.docker       # Docker development
  └── .env.render       # Render production reference
```

### Key Differences

| Environment | Redis URL | API Host | Purpose |
|-------------|-----------|----------|---------|
| Local | `redis://localhost:6379` | `0.0.0.0` | Fast local iteration |
| Docker | `redis://redis:6379` | `0.0.0.0` | Test Docker setup |
| Render | Render Internal URL | `0.0.0.0` | Production deployment |

### Setup Script

Use the automated setup script:

```bash
./scripts/setup-env.sh

# Interactive menu:
# 1) Local development (no Docker)
# 2) Docker development
# 3) Render production
# 4) All environments
```

This script:
- Copies example files to environment-specific files
- Updates Redis URLs for Docker
- Guides you on next steps

---

## Helper Scripts

The `scripts/` directory contains helpful automation:

### `dev-local.sh`
Starts both backend and frontend locally (no Docker)

```bash
./scripts/dev-local.sh

# What it does:
# - Checks prerequisites (Python, Node.js)
# - Installs dependencies
# - Starts both servers
# - Handles graceful shutdown with Ctrl+C
```

### `dev-docker.sh`
Starts services using Docker Compose

```bash
./scripts/dev-docker.sh

# What it does:
# - Checks Docker installation
# - Verifies environment files
# - Builds and starts containers
# - Shows logs
```

### `setup-env.sh`
Interactive environment configuration

```bash
./scripts/setup-env.sh

# Interactive menu guides you through:
# - Choosing environment type
# - Creating appropriate .env files
# - Copying from templates
# - Next steps instructions
```

---

## Environment Variables Reference

### Backend Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Claude API key | `sk-ant-...` |
| `PINECONE_API_KEY` | Pinecone API key | `xxx-xxx-xxx` |
| `ACCESS_TOKEN` | Auth token | Generate with secrets |
| `PINECONE_INDEX_NAME` | Index name | `spinach-kb` |
| `PINECONE_ENVIRONMENT` | Pinecone region | `us-east-1` |

### Backend Optional Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379` | Redis connection |
| `CLAUDE_MODEL` | `claude-sonnet-4-5-20250929` | Model version |
| `CLAUDE_TEMPERATURE` | `0.1` | Response randomness |
| `RETRIEVAL_TOP_K` | `5` | Retrieved chunks |
| `ENABLE_CACHE` | `True` | Enable caching |

### Frontend Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `VITE_API_BASE_URL` | Backend URL | `http://localhost:8000` |
| `VITE_ENABLE_VOICE_INPUT` | Voice input | `true` |
| `VITE_ENABLE_IMAGE_UPLOAD` | Image support | `true` |

---

## Post-Deployment

### 1. Verify Health

```bash
curl https://your-backend-url/api/v1/health
```

Expected response:
```json
{
  "status": "healthy",
  "services": {
    "llm": true,
    "vector_store": true,
    "cache": true
  }
}
```

### 2. Test Authentication

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
     https://your-backend-url/api/v1/teams
```

### 3. Monitor Logs

**Render**: Dashboard → Logs
**Railway**: `railway logs`
**Docker**: `docker-compose logs -f`

### 4. Set Up Monitoring

Consider adding:
- **Uptime monitoring**: UptimeRobot, Better Uptime
- **Error tracking**: Sentry
- **Analytics**: LangSmith (optional)

---

## Troubleshooting

### Backend Won't Start

1. **Check environment variables**
   ```bash
   # Verify all required vars are set
   env | grep -E 'ANTHROPIC|PINECONE|ACCESS'
   ```

2. **Check Pinecone connection**
   ```bash
   # Test Pinecone API
   curl -H "Api-Key: YOUR_PINECONE_KEY" \
        https://api.pinecone.io/indexes
   ```

3. **Check logs**
   ```bash
   docker-compose logs backend
   ```

### Frontend Shows 401 Errors

1. Verify ACCESS_TOKEN is set correctly in backend
2. Check CORS_ORIGINS includes your frontend URL
3. Clear browser localStorage and login again

### Slow Response Times

1. **Enable Redis caching**
   ```env
   ENABLE_CACHE=True
   REDIS_URL=your_redis_url
   ```

2. **Adjust retrieval settings**
   ```env
   RETRIEVAL_TOP_K=3  # Reduce from 5
   ```

3. **Use prompt caching**
   ```env
   ENABLE_PROMPT_CACHING=True
   ```

---

## Security Best Practices

1. **Use HTTPS in production**
2. **Set strong ACCESS_TOKEN** (min 32 characters)
3. **Restrict CORS_ORIGINS** to your domains only
4. **Keep dependencies updated**
5. **Enable rate limiting** (add in production)
6. **Monitor API usage** to detect abuse
7. **Rotate tokens regularly**

---

## Cost Optimization

### Free Tier Strategy

1. **Render**: Use free tier for backend ($0/month)
2. **Vercel/Netlify**: Free tier for frontend
3. **Pinecone**: Starter plan (free)
4. **Upstash Redis**: Free tier (10K commands/day)

**Estimated monthly cost**: $0-5

### Paid Tier (Better Performance)

1. **Render**: Starter plan ($7/month)
2. **Railway**: Hobby plan ($5/month)
3. **Pinecone**: Standard plan ($70/month)

**Estimated monthly cost**: $82/month

### Usage-Based Costs

- **Claude API**: ~$3 per million input tokens, ~$15 per million output tokens
- Typical query: 1000 input + 500 output tokens = ~$0.01
- **Estimated**: $10-50/month depending on usage

---

## Scaling

### Horizontal Scaling

```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      replicas: 3
    environment:
      - ENABLE_CACHE=True  # Important for multi-instance
```

### Load Balancing

Use nginx or cloud provider load balancer:

```nginx
upstream backend {
    server backend-1:8000;
    server backend-2:8000;
    server backend-3:8000;
}
```

---

## Next Steps

1. ✅ Deploy to chosen platform
2. ✅ Verify health checks
3. ✅ Test authentication
4. ✅ Share access tokens with team
5. ✅ Set up monitoring
6. ✅ Review [USER_GUIDE.md](USER_GUIDE.md)

---

For issues or questions, check:
- [README.md](README.md)
- [USER_GUIDE.md](USER_GUIDE.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)

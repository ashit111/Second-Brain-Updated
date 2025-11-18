# Spinach Knowledge Bot - Frontend

React + TypeScript frontend for the Spinach Knowledge Bot, built with Vite and Ant Design.

## 🚀 Quick Start

### Prerequisites
- Node.js 18+ and npm

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The app will be available at http://localhost:5173

## 📦 Tech Stack

- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **UI Library**: Ant Design 5
- **State Management**: Zustand
- **API Client**: Axios + React Query
- **Markdown Rendering**: react-markdown
- **Diagrams**: Mermaid.js (for future diagram rendering)

## 🏗️ Project Structure

```
frontend/
├── src/
│   ├── components/          # React components
│   │   ├── Chat/           # Chat input component
│   │   ├── TeamTabs/       # Team tabs with quick actions
│   │   ├── ResponseDisplay/ # Answer display with sources
│   │   └── FeedbackWidget/ # User feedback widget
│   ├── services/           # API service layer
│   │   └── api.ts          # Axios API client
│   ├── store/              # Zustand state management
│   │   └── useAppStore.ts  # Global app state
│   ├── types/              # TypeScript type definitions
│   │   └── index.ts        # API and UI types
│   ├── App.tsx             # Main app component
│   ├── App.css             # Global styles
│   └── main.tsx            # App entry point
├── public/                 # Static assets
├── .env.example            # Environment variables template
└── package.json            # Dependencies and scripts
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file (optional):

```bash
cp .env.example .env
```

Edit `.env`:
```bash
# Backend API URL (default: http://localhost:8000)
VITE_API_BASE_URL=http://localhost:8000
```

Note: If `.env` is not created, the app will use `http://localhost:8000` by default.

## 🎯 Features

### Current Features ✅
- **Team Tabs**: 15 teams with quick action buttons
- **Chat Interface**: Query input with real-time responses
- **Response Display**: Formatted answers with:
  - Confidence scores
  - Response time
  - Cache indicators
  - Source citations
- **Feedback System**: Thumbs up/down with detailed feedback
- **State Management**: Query history and user preferences
- **Error Handling**: Backend connection status and error messages
- **Responsive Design**: Works on desktop and mobile

### Planned Features 🚧
- Diagram rendering with Mermaid.js
- Query suggestions (autocomplete)
- Dark mode toggle
- Export responses to PDF/Markdown
- Query history sidebar
- Multi-language support

## 🧪 Development

### Available Scripts

```bash
# Start development server (with hot reload)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Development Mode

The app runs in development mode with hot module replacement (HMR). Any changes to files will automatically reload in the browser.

## 🔌 API Integration

The frontend connects to the backend API at `http://localhost:8000` by default.

### API Endpoints Used

- `GET /api/v1/teams` - Fetch teams and quick actions
- `POST /api/v1/query` - Submit user queries
- `POST /api/v1/feedback` - Submit feedback
- `GET /api/v1/health` - Check backend health
- `GET /api/v1/suggestions` - Get query suggestions (planned)

### Backend Connection

The app will show a warning if the backend is not available. You can test the frontend without the backend:

```bash
# Just start the frontend
npm run dev

# A warning will appear: "Backend API is not available"
# You can still explore the UI and team tabs
```

To test with full functionality:

1. Start the backend server first (see backend README)
2. Then start the frontend: `npm run dev`

## 📱 Usage

### Asking Questions

1. **Using Quick Actions**:
   - Click on a team tab
   - Click any quick action button
   - The query will be automatically submitted

2. **Manual Query**:
   - Type your question in the input box at the bottom
   - Press Enter or click Send
   - Wait for the AI to process your query

### Understanding Responses

- **Confidence**: High (green), Medium (yellow), Low (red)
- **Response Time**: Shows how fast the query was processed
- **Cached**: Blue tag if answer was cached (faster response)
- **Sources**: Click "View Sources" to see where the information came from

### Providing Feedback

After each response:
- Click "Yes" if the answer was helpful
- Click "No" to provide detailed feedback (rating + comments)

## 🚀 Deployment

### Build for Production

```bash
npm run build
```

This creates an optimized build in the `dist/` folder.

### Deploy to Netlify

1. Push your code to GitHub
2. Connect repository to Netlify
3. Configure build settings:
   - Build command: `npm run build`
   - Publish directory: `dist`
   - Environment variables: `VITE_API_BASE_URL=your-backend-url`

### Deploy to Vercel

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

## 🐛 Troubleshooting

### Backend Connection Failed

**Error**: "Failed to load teams" or "Backend API is not available"

**Solution**: This is expected if the backend is not running. You can still explore the frontend UI.

### Port Already in Use

**Error**: "Port 5173 is already in use"

**Solution**:
```bash
# Kill the process
lsof -ti:5173 | xargs kill -9

# Or use a different port
npm run dev -- --port 3000
```

## 🔗 Related

- **Backend**: `../backend/` - FastAPI backend with RAG pipeline
- **Documentation**: `../ANTHROPIC-ONLY-SETUP.md` - Backend setup guide
- **Phase 3 Complete**: `../PHASE-3-COMPLETE.md` - Full phase 3 documentation

---

**Frontend Version**: 1.0.0
**Last Updated**: November 6, 2025
**Built with**: ⚛️ React + TypeScript + Vite

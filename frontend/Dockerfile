# ============================================
# Frontend Dockerfile for Spinach Knowledge Bot
# Multi-stage build: development and production
# ============================================

# ============================================
# Development stage (hot-reload enabled)
# ============================================
FROM node:20-alpine AS development

WORKDIR /app

# Copy package files first for better layer caching
COPY package*.json ./

# Install dependencies (including dev dependencies)
RUN npm install

# Copy application code (will be overridden by volume mount in docker-compose)
COPY . .

# Expose Vite dev server port
EXPOSE 5173

# Run with hot-reload
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# ============================================
# Builder stage (for production build)
# ============================================
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies (production only)
RUN npm ci --only=production

# Copy source code
COPY . .

# Build the application
RUN npm run build

# ============================================
# Production stage (optimized, nginx)
# ============================================
FROM nginx:alpine AS production

# Copy built assets from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]

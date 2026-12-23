# Frontend Dockerfile for AI Healthcare Assistant
# Multi-stage build for optimized production image

# Stage 1: Build
FROM node:18-alpine AS build

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy source code
COPY . .

# Build the application
RUN npm run build

# Stage 2: Production
FROM nginx:alpine

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built application from build stage
COPY --from=build /app/build /usr/share/nginx/html

# Create a script to inject environment variables at runtime
RUN echo '#!/bin/sh' > /docker-entrypoint.d/50-inject-env.sh && \
    echo 'cat <<EOF > /usr/share/nginx/html/env-config.js' >> /docker-entrypoint.d/50-inject-env.sh && \
    echo 'window._env_ = {' >> /docker-entrypoint.d/50-inject-env.sh && \
    echo '  REACT_APP_API_URL: "${REACT_APP_API_URL}",' >> /docker-entrypoint.d/50-inject-env.sh && \
    echo '  REACT_APP_API_TIMEOUT: "${REACT_APP_API_TIMEOUT}"' >> /docker-entrypoint.d/50-inject-env.sh && \
    echo '}' >> /docker-entrypoint.d/50-inject-env.sh && \
    echo 'EOF' >> /docker-entrypoint.d/50-inject-env.sh && \
    chmod +x /docker-entrypoint.d/50-inject-env.sh

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:80/ || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]

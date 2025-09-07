# Setup and Installation Guide

## Prerequisites

### System Requirements
- **Operating System**: Windows, macOS, or Linux
- **Python**: Version 3.11 or 3.12 (recommended: 3.12)
- **Memory**: Minimum 4GB RAM (8GB recommended for production)
- **Storage**: At least 2GB free space
- **Network**: Internet connectivity for external service integrations

### Required External Services
- **Supabase Account**: PostgreSQL database hosting
- **OpenAI Account**: API access for AI assistant functionality
- **Redis Instance**: Local or cloud-based (Redis Cloud, AWS ElastiCache)
- **OTPless Account**: Phone-based authentication service

### Development Tools (Optional)
- **Git**: Version control
- **Docker**: Containerization (optional)
- **VS Code**: Recommended IDE with Python extension
- **Postman**: API testing

## Local Development Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd Ratan-v1
```

### 2. Python Environment Setup

#### Option A: Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Verify Python version
python --version  # Should be 3.11+ or 3.12+
```

#### Option B: Conda Environment
```bash
# Create conda environment
conda create -n astro-ratan python=3.12
conda activate astro-ratan
```

### 3. Install Dependencies
```bash
# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi  # Should show FastAPI installation
```

### 4. Environment Configuration

#### Create Environment File
```bash
# Copy sample environment file
cp env.sample .env

# Edit .env with your actual values
```

#### Required Environment Variables
```bash
# Database configuration (REQUIRED)
DB_HOST=your_supabase_host.supabase.co
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_NAME=postgres
DB_PORT=5432

# Supabase configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key

# OpenAI configuration
OPENAI_API_KEY=sk-your_openai_api_key
OPENAI_ASSISTANT_ID=asst_your_assistant_id
OPENAI_MODEL=gpt-4o-mini

# OTPless configuration
CLIENT_ID_OTP=your_otpless_client_id
CLIENT_SECRET_OTP=your_otpless_client_secret
APP_ID_OTP=your_otpless_app_id

# Redis configuration
REDIS_URL=redis://localhost:6379/0

# JWT Security (Generate secure secrets)
JWT_SECRET=your_very_secure_secret_key_here
JWT_ALGORITHM=HS256
JWT_ISSUER=astro-ratan-v02
JWT_EXPIRATION_HOURS=24

# Application settings
LOG_LEVEL=INFO
RATE_LIMIT=60
MAX_CHART_TOKENS=500
```

### 5. Database Setup

#### Supabase Database Setup
1. **Create Supabase Project**: Visit [supabase.com](https://supabase.com) and create new project
2. **Run SQL Scripts**:
   ```sql
   -- Execute in Supabase SQL editor
   -- Run scripts in order:
   \i sql/create_table_only.sql
   \i sql/create_indexes.sql
   \i sql/create_trigger.sql
   \i sql/interpreted_charts_schema.sql
   ```
3. **Verify Tables**: Ensure all tables are created successfully

### 6. Redis Setup

#### Option A: Local Redis Installation
```bash
# Windows (using Chocolatey)
choco install redis-64

# macOS (using Homebrew)
brew install redis

# Ubuntu/Debian
sudo apt-get install redis-server

# Start Redis service
redis-server

# Verify Redis connection
redis-cli ping  # Should return PONG
```

#### Option B: Redis Cloud
1. **Create Account**: Visit [redis.com](https://redis.com)
2. **Create Database**: Follow cloud setup instructions
3. **Update REDIS_URL**: Use provided connection string

### 7. External Service Configuration

#### OpenAI Assistant Setup
1. **Create Assistant**: Use OpenAI Playground or API
2. **Configure Assistant**: Add astrological expertise instructions
3. **Note Assistant ID**: Update OPENAI_ASSISTANT_ID in .env

#### OTPless Setup
1. **Create Account**: Visit [otpless.com](https://otpless.com)
2. **Create App**: Follow registration process
3. **Get Credentials**: Note Client ID, Client Secret, and App ID
4. **Configure WhatsApp**: Set up WhatsApp Business for OTP delivery

## Running the Application

### Development Mode
```bash
# Start the application
python main.py

# Alternative using uvicorn directly
uvicorn main:app --reload --port 8000 --log-level info

# Application will be available at:
# - API: http://localhost:8000
# - Documentation: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
```

### Health Check Verification
```bash
# Test basic health endpoint
curl http://localhost:8000/health

# Test readiness check
curl http://localhost:8000/health/readiness

# Expected response:
{
  "status": "healthy",
  "timestamp": "2025-09-06T...",
  "services": {
    "database": "connected",
    "redis": "connected",
    "external_apis": "available"
  }
}
```

## Docker Deployment

### Docker Setup

#### Build and Run with Docker Compose
```bash
# Build and start all services
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop services
docker-compose down
```

#### Manual Docker Commands
```bash
# Build image
docker build -t astro-ratan .

# Run container
docker run -p 8000:8000 --env-file .env astro-ratan

# Run with Redis link
docker run -p 8000:8000 --link redis:redis --env-file .env astro-ratan
```

### Docker Configuration Details
- **Base Image**: Python 3.12-slim for optimal performance
- **Security**: Non-root user execution
- **Health Checks**: Built-in container health monitoring
- **Volume Mounting**: Logs and data persistence
- **Multi-stage Build**: Optimized image size

## Production Deployment

### Environment Preparation
```bash
# Set production environment
export ENVIRONMENT=production

# Use production database URLs
export DB_HOST=your-production-db-host
export SUPABASE_URL=your-production-supabase-url

# Set secure JWT secrets
export JWT_SECRET=$(openssl rand -base64 32)

# Configure Redis for production
export REDIS_URL=redis://your-production-redis:6379/0
```

### Production Server Configuration
```bash
# Install Gunicorn for production WSGI server
pip install gunicorn

# Run with Gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# With configuration file
gunicorn main:app -c gunicorn.conf.py
```

### Performance Optimization
- **Worker Processes**: 4-8 workers based on CPU cores
- **Connection Pooling**: Redis and database connection pools
- **Memory Management**: Proper memory limits and monitoring
- **Logging**: Structured logging for production monitoring

## Testing Setup

### Running Tests
```bash
# Install test dependencies (included in requirements.txt)
pip install pytest pytest-asyncio

# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_core_services.py

# Run with verbose output
pytest -v -s
```

### Test Configuration
```bash
# Create test environment file
cp .env .env.test

# Modify for test database
DB_NAME=postgres_test
REDIS_URL=redis://localhost:6379/1  # Different Redis DB for tests
```

## Troubleshooting Common Issues

### Database Connection Issues
```bash
# Test database connectivity
python -c "
import asyncpg
import asyncio
async def test():
    conn = await asyncpg.connect('postgresql://user:pass@host:5432/db')
    print('Database connected successfully')
    await conn.close()
asyncio.run(test())
"
```

### Redis Connection Issues
```bash
# Test Redis connectivity
python -c "
import redis
r = redis.from_url('redis://localhost:6379/0')
print(r.ping())  # Should print True
"
```

### OpenAI API Issues
```bash
# Test OpenAI API key
python -c "
from openai import OpenAI
client = OpenAI(api_key='your-api-key')
print('OpenAI client initialized successfully')
"
```

### Port Conflicts
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # macOS/Linux

# Use alternative port
uvicorn main:app --port 8001
```

### Permission Issues (Docker)
```bash
# Fix file permissions
sudo chown -R $USER:$USER .

# Rebuild Docker image
docker-compose build --no-cache
```

## Development Workflow

### Code Quality Tools
```bash
# Format code with Black
black app/

# Sort imports with isort
isort app/

# Lint with flake8
flake8 app/

# Type checking with mypy
mypy app/
```

### Git Workflow
```bash
# Create feature branch
git checkout -b feature/new-feature

# Commit changes
git add .
git commit -m "feat: add new feature"

# Push and create PR
git push origin feature/new-feature
```

### Environment Management
- **Development**: Use `.env` with local services
- **Testing**: Use `.env.test` with test databases
- **Staging**: Use `.env.staging` with staging services
- **Production**: Use environment variables or secure vault

## Monitoring and Logging

### Application Logs
```bash
# View application logs
tail -f logs/app.log

# Filter by level
grep "ERROR" logs/app.log

# Real-time monitoring
journalctl -f -u astro-ratan  # systemd service
```

### Performance Monitoring
- **Health Endpoints**: Monitor `/health` and `/health/readiness`
- **Metrics Collection**: Consider integrating Prometheus/Grafana
- **Error Tracking**: Implement Sentry for production error monitoring
- **Database Monitoring**: Monitor Supabase metrics and query performance

This setup guide provides comprehensive instructions for getting the Astro Ratan application running in development, testing, and production environments with proper configuration, monitoring, and troubleshooting support.

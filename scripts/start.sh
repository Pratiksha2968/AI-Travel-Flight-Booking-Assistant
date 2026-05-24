#!/bin/bash

# AI Travel Booking Assistant - Startup Script for macOS

echo "=================================================="
echo "  AI Travel Flight Booking Assistant"
echo "  Starting application..."
echo "=================================================="

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$( cd "$SCRIPT_DIR/.." && pwd )"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python installation
check_python() {
    echo -e "${YELLOW}Checking Python installation...${NC}"
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
        echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"
        return 0
    else
        echo -e "${RED}✗ Python 3 not found. Please install Python 3.11+${NC}"
        return 1
    fi
}

# Check and create virtual environment
setup_venv() {
    echo -e "${YELLOW}Setting up virtual environment...${NC}"
    
    cd "$PROJECT_DIR/backend"
    
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
        echo -e "${GREEN}✓ Virtual environment created${NC}"
    else
        echo -e "${GREEN}✓ Virtual environment exists${NC}"
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment activated${NC}"
}

# Install dependencies
install_deps() {
    echo -e "${YELLOW}Installing dependencies...${NC}"
    
    cd "$PROJECT_DIR/backend"
    
    pip install --upgrade pip
    pip install -r requirements.txt
    
    echo -e "${GREEN}✓ Dependencies installed${NC}"
}

# Check and create .env file
setup_env() {
    echo -e "${YELLOW}Checking environment configuration...${NC}"
    
    cd "$PROJECT_DIR/backend"
    
    if [ ! -f ".env" ]; then
        echo "Creating .env file..."
        cat > .env << EOF
# Flask Configuration
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your-super-secret-key-change-in-production-2024
JWT_SECRET_KEY=jwt-secret-key-change-in-production-2024

# Database
DATABASE_URL=sqlite:///travel_booking.db

# JWT Configuration
JWT_ACCESS_TOKEN_EXPIRES=86400
JWT_REFRESH_TOKEN_EXPIRES=2592000

# Email Configuration (SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=noreply@travelbooking.com

# API Configuration
API_RATE_LIMIT=100
API_RATE_LIMIT_PERIOD=3600

# Application Settings
APP_NAME=AI Travel Booking
APP_VERSION=1.0.0
DEBUG=True
EOF
        echo -e "${GREEN}✓ .env file created${NC}"
    else
        echo -e "${GREEN}✓ .env file exists${NC}"
    fi
}

# Initialize database
init_db() {
    echo -e "${YELLOW}Initializing database...${NC}"
    
    cd "$PROJECT_DIR/backend"
    
    # Run Flask app to initialize database with sample data
    python3 -c "
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    from app.utils.seed_data import initialize_data
    initialize_data()
print('Database initialized successfully')
"
    
    echo -e "${GREEN}✓ Database initialized${NC}"
}

# Start backend server
start_backend() {
    echo -e "${YELLOW}Starting backend server...${NC}"
    
    cd "$PROJECT_DIR/backend"
    
    # Start Flask server (port 5001 — macOS often uses 5000 for AirPlay)
    FLASK_PORT="${FLASK_PORT:-5001}" python3 run.py &
    BACKEND_PID=$!
    
    echo $BACKEND_PID > "$PROJECT_DIR/.backend.pid"
    
    sleep 3
    
    export FLASK_PORT="${FLASK_PORT:-5001}"
    echo -e "${GREEN}✓ Backend server started on http://localhost:${FLASK_PORT}${NC}"
}

# Open frontend
open_frontend() {
    echo -e "${YELLOW}Opening frontend...${NC}"
    
    local port="${FLASK_PORT:-5001}"
    local app_url="http://localhost:${port}/"
    
    if command -v open &> /dev/null; then
        open "$app_url"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "$app_url"
    else
        echo -e "${YELLOW}Please open ${app_url} in your browser${NC}"
    fi
    
    echo -e "${GREEN}✓ Frontend opened at ${app_url}${NC}"
}

# Main execution
main() {
    echo ""
    
    # Check Python
    if ! check_python; then
        exit 1
    fi
    
    # Setup virtual environment
    setup_venv
    
    # Install dependencies
    install_deps
    
    # Setup environment
    setup_env
    
    # Initialize database
    init_db
    
    echo ""
    echo -e "${GREEN}=================================================="
    echo "  Setup Complete!"
    echo "==================================================${NC}"
    echo ""
    echo "  App UI:      http://localhost:5001/"
    echo "  Backend API: http://localhost:5001/api"
    echo "  API Docs:    http://localhost:5001/apidocs"
    echo "  Health:      http://localhost:5001/api/health"
    echo ""
    echo "  Sample User Accounts:"
    echo "  - demo@example.com / demo123"
    echo "  - john@example.com / john123"
    echo "  - jane@example.com / jane123"
    echo ""
    
    # Start server
    start_backend
    
    # Open frontend
    sleep 2
    open_frontend
    
    echo ""
    echo -e "${GREEN}Application is running!${NC}"
    echo "Press Ctrl+C to stop the server"
    echo ""
    
    # Keep script running
    wait
}

# Run main function
main

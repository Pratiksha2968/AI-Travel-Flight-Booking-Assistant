# AI Travel Flight Booking Assistant

A comprehensive, AI-powered flight booking application built for macOS M4 with modern technologies and intelligent recommendations.

## Features

### Core Features
- **Flight Search & Booking** - Search 10,000+ flights from 20+ airlines
- **AI Recommendations** - Personalized flight suggestions using collaborative and content-based filtering
- **Natural Language Chatbot** - Search flights conversationally with AI assistance
- **Price Prediction** - Know when to book with ML-powered price forecasting
- **Price Alerts** - Get notified when prices drop

### User Features
- User authentication (JWT-based)
- Social login ready (Google, Apple stubs)
- User profiles with travel preferences
- Loyalty points system
- Booking management (view, modify, cancel)

### Additional Features
- Hotel search integration
- Car rental search
- Weather information
- Currency converter
- Travel guides
- Travel advisories
- Dark mode
- Voice input support

## Tech Stack

### Backend
- Python 3.11+
- Flask 3.0
- SQLAlchemy ORM
- SQLite database
- JWT authentication
- Swagger/OpenAPI documentation

### Frontend
- HTML5, CSS3, JavaScript (Vanilla)
- Modern responsive design
- Dark/Light mode
- Voice input (Web Speech API)

### ML/AI
- Collaborative filtering
- Content-based filtering
- Price prediction algorithms
- Natural language processing

## Quick Start

### Prerequisites
- macOS M4 (Apple Silicon)
- Python 3.11+
- pip package manager

### Installation

1. **Clone or download the project**

2. **Run the startup script:**
```bash
cd travel_booking_app
chmod +x scripts/start.sh
./scripts/start.sh
```

The script will:
- Create a Python virtual environment
- Install all dependencies
- Initialize the database with sample data
- Start the Flask backend server
- Open the frontend in your browser

### Manual Setup

If you prefer manual setup:

```bash
# Navigate to backend
cd travel_booking_app/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python3 -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"

# Run server
python3 run.py
```

Then open `frontend/index.html` in your browser.

## API Documentation

Once the server is running, access the Swagger API documentation at:
```
http://localhost:5000/apidocs
```

### Key API Endpoints

#### Authentication
- `POST /api/auth/signup` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/me` - Get current user

#### Flights
- `POST /api/flights/search` - Search flights
- `GET /api/flights/<id>` - Get flight details
- `GET /api/flights/airports` - Get airports
- `POST /api/flights/price-prediction` - Price prediction

#### Bookings
- `POST /api/bookings/create` - Create booking
- `GET /api/bookings` - Get user bookings
- `POST /api/bookings/<ref>/cancel` - Cancel booking

#### Chatbot
- `POST /api/chatbot/session` - Create chat session
- `POST /api/chatbot/message` - Send message

#### Recommendations
- `GET /api/recommendations/personalized` - Get recommendations
- `GET /api/recommendations/deals` - Get deals

## Sample User Accounts

For testing, use these pre-created accounts:

| Email | Password | Role |
|-------|----------|------|
| demo@example.com | demo123 | Demo User |
| john@example.com | john123 | Business Traveler |
| jane@example.com | jane123 | Economy Traveler |

## Project Structure

```
travel_booking_app/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask app factory
│   │   ├── auth/
│   │   │   └── routes.py        # Authentication routes
│   │   ├── models/
│   │   │   └── models.py        # Database models
│   │   ├── routes/
│   │   │   ├── flights.py       # Flight routes
│   │   │   ├── bookings.py      # Booking routes
│   │   │   ├── chatbot.py       # Chatbot routes
│   │   │   ├── users.py         # User routes
│   │   │   ├── recommendations.py # ML recommendations
│   │   │   ├── hotels.py        # Hotel routes
│   │   │   ├── cars.py          # Car rental routes
│   │   │   └── misc.py          # Weather, currency, etc.
│   │   ├── ml/
│   │   │   └── recommendations.py # ML engine
│   │   └── utils/
│   │       └── seed_data.py     # Sample data
│   ├── requirements.txt
│   ├── run.py                   # Entry point
│   └── .env                     # Configuration
├── frontend/
│   ├── index.html               # Main page
│   ├── css/
│   │   └── styles.css           # Styles
│   └── js/
│       ├── config.js            # Configuration
│       ├── api.js               # API service
│       ├── app.js               # Main application
│       └── chatbot.js           # Chatbot module
├── scripts/
│   ├── start.sh                 # Startup script
│   └── stop.sh                  # Stop script
└── README.md
```

## Configuration

Edit `backend/.env` for configuration:

```env
FLASK_ENV=development
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret
DATABASE_URL=sqlite:///travel_booking.db
```

## Features in Detail

### AI Recommendations

The recommendation engine uses two approaches:

1. **Collaborative Filtering** - Recommends flights based on similar users' preferences
2. **Content-Based Filtering** - Analyzes flight features (airline, duration, stops) against user preferences

### Chatbot

The AI chatbot can:
- Understand natural language queries
- Search for flights conversationally
- Provide recommendations
- Answer travel questions
- Support voice input

Example queries:
- "Find flights from Delhi to New York next weekend"
- "What's the cheapest flight to London?"
- "I need a non-stop flight under $800"

### Price Prediction

The ML model predicts whether prices will rise, fall, or stay stable based on:
- Demand factors
- Days until departure
- Seasonal trends
- Historical patterns

## Testing

Run the test suite:

```bash
cd backend
source venv/bin/activate
pytest tests/
```

## Stopping the Application

```bash
./scripts/stop.sh
```

Or press `Ctrl+C` in the terminal running the server.

## Browser Support

- Chrome (recommended)
- Firefox
- Safari
- Edge

## Contributing

This is a demonstration project. Feel free to extend and modify.

## License

MIT License

## Acknowledgments

- Flask framework
- SQLAlchemy ORM
- Font Awesome icons
- Inter font family
- Unsplash for images

---

**Built with ❤️ for macOS M4**

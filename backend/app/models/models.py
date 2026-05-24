"""
Database Models for AI Travel Booking Assistant
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import json
from app import db

class User(db.Model):
    """User model for authentication and profiles"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    avatar_url = db.Column(db.String(500))
    
    # Travel preferences
    preferred_airline = db.Column(db.String(50))
    preferred_class = db.Column(db.String(20), default='economy')
    preferred_seat = db.Column(db.String(20), default='window')
    meal_preference = db.Column(db.String(50), default='regular')
    home_airport = db.Column(db.String(10))
    
    # Loyalty
    loyalty_points = db.Column(db.Integer, default=0)
    membership_tier = db.Column(db.String(20), default='bronze')
    
    # Settings
    currency = db.Column(db.String(3), default='USD')
    language = db.Column(db.String(5), default='en')
    dark_mode = db.Column(db.Boolean, default=False)
    
    # Social auth
    google_id = db.Column(db.String(100), unique=True, nullable=True)
    apple_id = db.Column(db.String(100), unique=True, nullable=True)
    
    # Metadata
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    bookings = db.relationship('Booking', backref='user', lazy='dynamic')
    searches = db.relationship('SearchHistory', backref='user', lazy='dynamic')
    price_alerts = db.relationship('PriceAlert', backref='user', lazy='dynamic')
    feedback = db.relationship('UserFeedback', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'phone': self.phone,
            'avatar_url': self.avatar_url,
            'preferences': {
                'preferred_airline': self.preferred_airline,
                'preferred_class': self.preferred_class,
                'preferred_seat': self.preferred_seat,
                'meal_preference': self.meal_preference,
                'home_airport': self.home_airport
            },
            'loyalty_points': self.loyalty_points,
            'membership_tier': self.membership_tier,
            'currency': self.currency,
            'language': self.language,
            'dark_mode': self.dark_mode
        }


class Airport(db.Model):
    """Airport information"""
    __tablename__ = 'airports'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    country = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    timezone = db.Column(db.String(50))
    
    # Additional info
    terminals = db.Column(db.Integer)
    is_international = db.Column(db.Boolean, default=True)
    
    def to_dict(self):
        return {
            'code': self.code,
            'name': self.name,
            'city': self.city,
            'country': self.country,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'timezone': self.timezone,
            'terminals': self.terminals,
            'is_international': self.is_international
        }


class Airline(db.Model):
    """Airline information"""
    __tablename__ = 'airlines'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    logo_url = db.Column(db.String(500))
    country = db.Column(db.String(100))
    
    # Quality metrics
    rating = db.Column(db.Float, default=3.5)
    on_time_performance = db.Column(db.Float, default=80.0)
    baggage_handling = db.Column(db.Float, default=85.0)
    service_quality = db.Column(db.Float, default=3.5)
    
    # Features
    wifi_available = db.Column(db.Boolean, default=False)
    meals_included = db.Column(db.Boolean, default=True)
    entertainment = db.Column(db.Boolean, default=True)
    
    # Alliance
    alliance = db.Column(db.String(50))
    
    def to_dict(self):
        return {
            'code': self.code,
            'name': self.name,
            'logo_url': self.logo_url,
            'country': self.country,
            'rating': self.rating,
            'on_time_performance': self.on_time_performance,
            'baggage_handling': self.baggage_handling,
            'service_quality': self.service_quality,
            'features': {
                'wifi_available': self.wifi_available,
                'meals_included': self.meals_included,
                'entertainment': self.entertainment
            },
            'alliance': self.alliance
        }


class Flight(db.Model):
    """Flight information"""
    __tablename__ = 'flights'
    
    id = db.Column(db.Integer, primary_key=True)
    flight_number = db.Column(db.String(20), nullable=False, index=True)
    airline_code = db.Column(db.String(10), db.ForeignKey('airlines.code'), nullable=False)
    
    # Route
    origin_code = db.Column(db.String(10), db.ForeignKey('airports.code'), nullable=False)
    destination_code = db.Column(db.String(10), db.ForeignKey('airports.code'), nullable=False)
    
    # Schedule
    departure_time = db.Column(db.DateTime, nullable=False)
    arrival_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    
    # Stops
    stops = db.Column(db.Integer, default=0)
    stop_codes = db.Column(db.Text)  # JSON array of stop airport codes
    stop_durations = db.Column(db.Text)  # JSON array of stop durations
    
    # Pricing
    base_price_economy = db.Column(db.Float, nullable=False)
    base_price_business = db.Column(db.Float)
    base_price_first = db.Column(db.Float)
    
    # Available seats
    total_seats_economy = db.Column(db.Integer, default=180)
    total_seats_business = db.Column(db.Integer, default=30)
    total_seats_first = db.Column(db.Integer, default=10)
    available_seats_economy = db.Column(db.Integer, default=180)
    available_seats_business = db.Column(db.Integer, default=30)
    available_seats_first = db.Column(db.Integer, default=10)
    
    # Aircraft
    aircraft_type = db.Column(db.String(50))
    
    # Status
    status = db.Column(db.String(20), default='scheduled')  # scheduled, delayed, cancelled, departed, arrived
    
    # Dynamic pricing
    demand_factor = db.Column(db.Float, default=1.0)
    
    # Relationships
    airline = db.relationship('Airline', backref='flights')
    origin = db.relationship('Airport', foreign_keys=[origin_code])
    destination = db.relationship('Airport', foreign_keys=[destination_code])
    
    def get_price(self, travel_class='economy', booking_date=None):
        """Calculate dynamic price based on demand and time"""
        from datetime import datetime
        import random
        
        base_price = {
            'economy': self.base_price_economy,
            'business': self.base_price_business or self.base_price_economy * 2.5,
            'first': self.base_price_first or self.base_price_economy * 4.0
        }.get(travel_class, self.base_price_economy)
        
        # Apply demand factor
        price = base_price * self.demand_factor
        
        # Seasonal variation
        if booking_date:
            month = booking_date.month
            if month in [6, 7, 8, 12]:  # Peak seasons
                price *= 1.2
            elif month in [1, 2, 9, 10]:  # Off-peak
                price *= 0.9
        
        # Add some randomness for price prediction demo
        price *= (0.95 + random.random() * 0.1)
        
        return round(price, 2)
    
    def to_dict(self, travel_class='economy', booking_date=None):
        return {
            'id': self.id,
            'flight_number': self.flight_number,
            'airline': self.airline.to_dict() if self.airline else None,
            'origin': self.origin.to_dict() if self.origin else None,
            'destination': self.destination.to_dict() if self.destination else None,
            'departure_time': self.departure_time.isoformat() if self.departure_time else None,
            'arrival_time': self.arrival_time.isoformat() if self.arrival_time else None,
            'duration_minutes': self.duration_minutes,
            'stops': self.stops,
            'stop_codes': json.loads(self.stop_codes) if self.stop_codes else [],
            'stop_durations': json.loads(self.stop_durations) if self.stop_durations else [],
            'price': self.get_price(travel_class, booking_date),
            'travel_class': travel_class,
            'available_seats': {
                'economy': self.available_seats_economy,
                'business': self.available_seats_business,
                'first': self.available_seats_first
            },
            'aircraft_type': self.aircraft_type,
            'status': self.status
        }


class Booking(db.Model):
    """Flight booking information"""
    __tablename__ = 'bookings'
    
    id = db.Column(db.Integer, primary_key=True)
    booking_reference = db.Column(db.String(10), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    flight_id = db.Column(db.Integer, db.ForeignKey('flights.id'), nullable=False)
    
    # Return flight (for round-trip)
    return_flight_id = db.Column(db.Integer, db.ForeignKey('flights.id'))
    
    # Trip details
    trip_type = db.Column(db.String(20), default='one-way')  # one-way, round-trip, multi-city
    travel_class = db.Column(db.String(20), default='economy')
    
    # Passenger info (JSON)
    passengers = db.Column(db.Text, nullable=False)  # JSON array of passenger details
    
    # Seat selections (JSON)
    seat_selections = db.Column(db.Text)  # JSON object
    
    # Add-ons
    meal_preferences = db.Column(db.Text)  # JSON
    special_requests = db.Column(db.Text)
    travel_insurance = db.Column(db.Boolean, default=False)
    
    # Payment
    total_price = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='USD')
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded
    payment_method = db.Column(db.String(50))
    
    # Loyalty points
    points_earned = db.Column(db.Integer, default=0)
    points_used = db.Column(db.Integer, default=0)
    
    # Status
    status = db.Column(db.String(20), default='confirmed')  # confirmed, cancelled, completed
    cancellation_reason = db.Column(db.Text)
    
    # Timestamps
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    modified_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    flight = db.relationship('Flight', foreign_keys=[flight_id])
    return_flight = db.relationship('Flight', foreign_keys=[return_flight_id])
    
    def generate_booking_reference(self):
        import random
        import string
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    def to_dict(self):
        return {
            'id': self.id,
            'booking_reference': self.booking_reference,
            'flight': self.flight.to_dict(self.travel_class) if self.flight else None,
            'return_flight': self.return_flight.to_dict(self.travel_class) if self.return_flight else None,
            'trip_type': self.trip_type,
            'travel_class': self.travel_class,
            'passengers': json.loads(self.passengers) if self.passengers else [],
            'seat_selections': json.loads(self.seat_selections) if self.seat_selections else {},
            'meal_preferences': json.loads(self.meal_preferences) if self.meal_preferences else {},
            'special_requests': self.special_requests,
            'travel_insurance': self.travel_insurance,
            'total_price': self.total_price,
            'currency': self.currency,
            'payment_status': self.payment_status,
            'points_earned': self.points_earned,
            'points_used': self.points_used,
            'status': self.status,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'modified_at': self.modified_at.isoformat() if self.modified_at else None
        }


class SearchHistory(db.Model):
    """User search history for ML recommendations"""
    __tablename__ = 'search_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Search parameters
    origin = db.Column(db.String(10))
    destination = db.Column(db.String(10))
    departure_date = db.Column(db.Date)
    return_date = db.Column(db.Date)
    passengers = db.Column(db.Integer, default=1)
    travel_class = db.Column(db.String(20), default='economy')
    budget_max = db.Column(db.Float)
    
    # Filters used
    preferred_airlines = db.Column(db.Text)  # JSON array
    max_stops = db.Column(db.Integer)
    departure_time_preference = db.Column(db.String(20))  # morning, afternoon, evening
    
    # Result interaction
    results_count = db.Column(db.Integer)
    selected_flight_id = db.Column(db.Integer, db.ForeignKey('flights.id'))
    
    # Timestamp
    searched_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'origin': self.origin,
            'destination': self.destination,
            'departure_date': self.departure_date.isoformat() if self.departure_date else None,
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'passengers': self.passengers,
            'travel_class': self.travel_class,
            'budget_max': self.budget_max,
            'selected_flight_id': self.selected_flight_id,
            'searched_at': self.searched_at.isoformat() if self.searched_at else None
        }


class PriceAlert(db.Model):
    """Price alert for flights"""
    __tablename__ = 'price_alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    origin = db.Column(db.String(10), nullable=False)
    destination = db.Column(db.String(10), nullable=False)
    
    target_price = db.Column(db.Float, nullable=False)
    current_price = db.Column(db.Float)
    
    # Date flexibility
    departure_date_from = db.Column(db.Date)
    departure_date_to = db.Column(db.Date)
    
    # Alert settings
    travel_class = db.Column(db.String(20), default='economy')
    is_active = db.Column(db.Boolean, default=True)
    
    # Notification
    last_notified = db.Column(db.DateTime)
    notification_count = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'origin': self.origin,
            'destination': self.destination,
            'target_price': self.target_price,
            'current_price': self.current_price,
            'departure_date_from': self.departure_date_from.isoformat() if self.departure_date_from else None,
            'departure_date_to': self.departure_date_to.isoformat() if self.departure_date_to else None,
            'travel_class': self.travel_class,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class UserFeedback(db.Model):
    """User feedback for ML recommendations"""
    __tablename__ = 'user_feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    flight_id = db.Column(db.Integer, db.ForeignKey('flights.id'))
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'))
    
    # Ratings
    overall_rating = db.Column(db.Integer)  # 1-5
    price_rating = db.Column(db.Integer)
    service_rating = db.Column(db.Integer)
    comfort_rating = db.Column(db.Integer)
    
    # Feedback
    comment = db.Column(db.Text)
    would_recommend = db.Column(db.Boolean)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ChatSession(db.Model):
    """Chatbot session"""
    __tablename__ = 'chat_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Context
    search_context = db.Column(db.Text)  # JSON object with current search params
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_message_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Messages relationship
    messages = db.relationship('ChatMessage', backref='session', lazy='dynamic')


class ChatMessage(db.Model):
    """Chatbot messages"""
    __tablename__ = 'chat_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.id'))
    
    message = db.Column(db.Text, nullable=False)
    sender = db.Column(db.String(20), nullable=False)  # user, bot
    
    # Intent detected
    intent = db.Column(db.String(50))
    entities = db.Column(db.Text)  # JSON object
    
    # Suggested actions
    suggestions = db.Column(db.Text)  # JSON array
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'message': self.message,
            'sender': self.sender,
            'intent': self.intent,
            'entities': json.loads(self.entities) if self.entities else {},
            'suggestions': json.loads(self.suggestions) if self.suggestions else [],
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Hotel(db.Model):
    """Hotel information"""
    __tablename__ = 'hotels'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    country = db.Column(db.String(100), nullable=False)
    
    # Details
    rating = db.Column(db.Float, default=3.5)
    star_rating = db.Column(db.Integer, default=3)
    description = db.Column(db.Text)
    
    # Pricing
    price_per_night = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='USD')
    
    # Amenities
    amenities = db.Column(db.Text)  # JSON array
    
    # Images
    image_url = db.Column(db.String(500))
    
    # Availability
    available_rooms = db.Column(db.Integer, default=10)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'city': self.city,
            'country': self.country,
            'rating': self.rating,
            'star_rating': self.star_rating,
            'description': self.description,
            'price_per_night': self.price_per_night,
            'currency': self.currency,
            'amenities': json.loads(self.amenities) if self.amenities else [],
            'image_url': self.image_url,
            'available_rooms': self.available_rooms
        }


class CarRental(db.Model):
    """Car rental information"""
    __tablename__ = 'car_rentals'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    car_type = db.Column(db.String(50), nullable=False)  # compact, sedan, suv, luxury
    
    # Details
    make = db.Column(db.String(50))
    model = db.Column(db.String(50))
    year = db.Column(db.Integer)
    seats = db.Column(db.Integer, default=5)
    transmission = db.Column(db.String(20), default='automatic')
    
    # Pricing
    price_per_day = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='USD')
    
    # Location
    pickup_city = db.Column(db.String(100), nullable=False)
    
    # Features
    features = db.Column(db.Text)  # JSON array
    
    # Availability
    is_available = db.Column(db.Boolean, default=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'car_type': self.car_type,
            'make': self.make,
            'model': self.model,
            'year': self.year,
            'seats': self.seats,
            'transmission': self.transmission,
            'price_per_day': self.price_per_day,
            'currency': self.currency,
            'pickup_city': self.pickup_city,
            'features': json.loads(self.features) if self.features else [],
            'is_available': self.is_available
        }


class WeatherInfo(db.Model):
    """Cached weather information"""
    __tablename__ = 'weather_info'
    
    id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(100), unique=True, nullable=False)
    
    temperature = db.Column(db.Float)
    condition = db.Column(db.String(50))
    humidity = db.Column(db.Integer)
    wind_speed = db.Column(db.Float)
    
    forecast = db.Column(db.Text)  # JSON array
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class TravelAdvisory(db.Model):
    """Travel advisories and restrictions"""
    __tablename__ = 'travel_advisories'
    
    id = db.Column(db.Integer, primary_key=True)
    country = db.Column(db.String(100), nullable=False, index=True)
    
    advisory_level = db.Column(db.Integer, default=1)  # 1-4
    advisory_text = db.Column(db.Text)
    
    # COVID specific
    covid_status = db.Column(db.String(50))
    vaccination_required = db.Column(db.Boolean, default=False)
    test_required = db.Column(db.Boolean, default=False)
    quarantine_required = db.Column(db.Boolean, default=False)
    
    # General requirements
    visa_required = db.Column(db.Boolean, default=True)
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'country': self.country,
            'advisory_level': self.advisory_level,
            'advisory_text': self.advisory_text,
            'covid_status': self.covid_status,
            'requirements': {
                'vaccination_required': self.vaccination_required,
                'test_required': self.test_required,
                'quarantine_required': self.quarantine_required,
                'visa_required': self.visa_required
            },
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

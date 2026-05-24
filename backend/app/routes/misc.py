"""
Miscellaneous Routes - Weather, Currency, Travel Guides, etc.
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from app.models.models import db, WeatherInfo, TravelAdvisory, Airport
import random
import json

misc_bp = Blueprint('misc', __name__)

# Mock currency exchange rates
EXCHANGE_RATES = {
    'USD': 1.0,
    'EUR': 0.85,
    'GBP': 0.73,
    'INR': 83.12,
    'JPY': 149.50,
    'AUD': 1.53,
    'CAD': 1.36,
    'CHF': 0.88,
    'CNY': 7.24,
    'SGD': 1.34,
    'AED': 3.67,
    'THB': 35.50
}

# Weather conditions by city
WEATHER_CONDITIONS = {
    'New York': {'temp_range': (5, 30), 'conditions': ['Sunny', 'Cloudy', 'Rainy', 'Snow']},
    'London': {'temp_range': (5, 25), 'conditions': ['Rainy', 'Cloudy', 'Sunny']},
    'Paris': {'temp_range': (5, 28), 'conditions': ['Sunny', 'Cloudy', 'Rainy']},
    'Dubai': {'temp_range': (20, 45), 'conditions': ['Sunny', 'Clear']},
    'Singapore': {'temp_range': (25, 35), 'conditions': ['Sunny', 'Rainy', 'Cloudy']},
    'Sydney': {'temp_range': (15, 35), 'conditions': ['Sunny', 'Cloudy', 'Rainy']},
    'Tokyo': {'temp_range': (5, 32), 'conditions': ['Sunny', 'Cloudy', 'Rainy']},
    'Delhi': {'temp_range': (15, 45), 'conditions': ['Sunny', 'Clear', 'Hazy']},
    'Mumbai': {'temp_range': (22, 38), 'conditions': ['Sunny', 'Humid', 'Rainy']}
}

# Destination guides
DESTINATION_GUIDES = {
    'New York': {
        'description': 'The city that never sleeps - iconic skyline, Broadway, and world-class dining.',
        'highlights': ['Times Square', 'Central Park', 'Statue of Liberty', 'Empire State Building', 'Broadway'],
        'best_time': 'Spring (Apr-Jun) and Fall (Sep-Nov)',
        'avg_daily_cost': 250,
        'visa_required': True,
        'language': 'English',
        'timezone': 'EST (UTC-5)'
    },
    'London': {
        'description': 'Historic landmarks, royal palaces, and vibrant cultural scene.',
        'highlights': ['Big Ben', 'Tower of London', 'Buckingham Palace', 'British Museum', 'Hyde Park'],
        'best_time': 'May to September',
        'avg_daily_cost': 200,
        'visa_required': False,
        'language': 'English',
        'timezone': 'GMT (UTC+0)'
    },
    'Paris': {
        'description': 'City of Light - romance, art, fashion, and gastronomy.',
        'highlights': ['Eiffel Tower', 'Louvre Museum', 'Notre-Dame', 'Champs-Élysées', 'Montmartre'],
        'best_time': 'April to June, September to October',
        'avg_daily_cost': 180,
        'visa_required': False,
        'language': 'French',
        'timezone': 'CET (UTC+1)'
    },
    'Dubai': {
        'description': 'Modern marvel with luxury shopping, desert adventures, and stunning architecture.',
        'highlights': ['Burj Khalifa', 'Dubai Mall', 'Palm Jumeirah', 'Desert Safari', 'Dubai Marina'],
        'best_time': 'November to March',
        'avg_daily_cost': 220,
        'visa_required': True,
        'language': 'Arabic, English',
        'timezone': 'GST (UTC+4)'
    },
    'Singapore': {
        'description': 'Garden city with futuristic architecture, diverse cuisine, and vibrant culture.',
        'highlights': ['Marina Bay Sands', 'Gardens by the Bay', 'Sentosa Island', 'Orchard Road', 'Little India'],
        'best_time': 'February to April',
        'avg_daily_cost': 150,
        'visa_required': False,
        'language': 'English, Mandarin, Malay, Tamil',
        'timezone': 'SGT (UTC+8)'
    },
    'Sydney': {
        'description': 'Harbor city with iconic landmarks, beautiful beaches, and outdoor lifestyle.',
        'highlights': ['Sydney Opera House', 'Harbour Bridge', 'Bondi Beach', 'Taronga Zoo', 'Blue Mountains'],
        'best_time': 'September to November, March to May',
        'avg_daily_cost': 180,
        'visa_required': True,
        'language': 'English',
        'timezone': 'AEST (UTC+10)'
    },
    'Delhi': {
        'description': 'Historic capital with Mughal monuments, vibrant markets, and rich culture.',
        'highlights': ['Red Fort', 'Qutub Minar', 'India Gate', 'Humayun\'s Tomb', 'Chandni Chowk'],
        'best_time': 'October to March',
        'avg_daily_cost': 60,
        'visa_required': False,
        'language': 'Hindi, English',
        'timezone': 'IST (UTC+5:30)'
    },
    'Tokyo': {
        'description': 'Ultra-modern metropolis blending ancient temples with cutting-edge technology.',
        'highlights': ['Tokyo Tower', 'Senso-ji Temple', 'Shibuya Crossing', 'Meiji Shrine', 'Akihabara'],
        'best_time': 'March to May, September to November',
        'avg_daily_cost': 200,
        'visa_required': True,
        'language': 'Japanese',
        'timezone': 'JST (UTC+9)'
    }
}


@misc_bp.route('/weather/<city>', methods=['GET'])
def get_weather(city):
    """Get weather information for a city"""
    # Check cache first
    cached = WeatherInfo.query.filter_by(city=city).first()
    
    if cached and (datetime.utcnow() - cached.updated_at) < timedelta(hours=3):
        return jsonify({
            'city': city,
            'temperature': cached.temperature,
            'condition': cached.condition,
            'humidity': cached.humidity,
            'wind_speed': cached.wind_speed,
            'forecast': json.loads(cached.forecast) if cached.forecast else [],
            'updated_at': cached.updated_at.isoformat()
        }), 200
    
    # Generate mock weather data
    city_weather = WEATHER_CONDITIONS.get(city, {'temp_range': (10, 30), 'conditions': ['Sunny', 'Cloudy']})
    
    temp = random.randint(*city_weather['temp_range'])
    condition = random.choice(city_weather['conditions'])
    humidity = random.randint(40, 80)
    wind_speed = round(random.uniform(5, 25), 1)
    
    # Generate 5-day forecast
    forecast = []
    for i in range(5):
        forecast.append({
            'date': (datetime.utcnow() + timedelta(days=i+1)).strftime('%Y-%m-%d'),
            'temp_high': random.randint(temp, temp + 5),
            'temp_low': random.randint(temp - 10, temp - 5),
            'condition': random.choice(city_weather['conditions']),
            'precipitation': random.randint(0, 60)
        })
    
    # Update cache
    if cached:
        cached.temperature = temp
        cached.condition = condition
        cached.humidity = humidity
        cached.wind_speed = wind_speed
        cached.forecast = json.dumps(forecast)
        cached.updated_at = datetime.utcnow()
    else:
        cached = WeatherInfo(
            city=city,
            temperature=temp,
            condition=condition,
            humidity=humidity,
            wind_speed=wind_speed,
            forecast=json.dumps(forecast)
        )
        db.session.add(cached)
    
    db.session.commit()
    
    return jsonify({
        'city': city,
        'temperature': temp,
        'condition': condition,
        'humidity': humidity,
        'wind_speed': wind_speed,
        'forecast': forecast,
        'updated_at': datetime.utcnow().isoformat()
    }), 200


@misc_bp.route('/currency/convert', methods=['POST'])
def convert_currency():
    """Convert currency"""
    data = request.get_json()
    
    amount = data.get('amount', 1)
    from_currency = data.get('from', 'USD').upper()
    to_currency = data.get('to', 'EUR').upper()
    
    if from_currency not in EXCHANGE_RATES:
        return jsonify({'error': f'Currency {from_currency} not supported'}), 400
    
    if to_currency not in EXCHANGE_RATES:
        return jsonify({'error': f'Currency {to_currency} not supported'}), 400
    
    # Convert to USD first, then to target currency
    usd_amount = amount / EXCHANGE_RATES[from_currency]
    converted_amount = usd_amount * EXCHANGE_RATES[to_currency]
    
    return jsonify({
        'amount': amount,
        'from': from_currency,
        'to': to_currency,
        'converted_amount': round(converted_amount, 2),
        'rate': round(EXCHANGE_RATES[to_currency] / EXCHANGE_RATES[from_currency], 4),
        'timestamp': datetime.utcnow().isoformat()
    }), 200


@misc_bp.route('/currency/rates', methods=['GET'])
def get_exchange_rates():
    """Get all exchange rates"""
    base = request.args.get('base', 'USD').upper()
    
    if base not in EXCHANGE_RATES:
        return jsonify({'error': f'Currency {base} not supported'}), 400
    
    rates = {}
    for currency, rate in EXCHANGE_RATES.items():
        rates[currency] = round(rate / EXCHANGE_RATES[base], 4)
    
    return jsonify({
        'base': base,
        'rates': rates,
        'timestamp': datetime.utcnow().isoformat()
    }), 200


@misc_bp.route('/guide/<city>', methods=['GET'])
def get_destination_guide(city):
    """Get travel guide for a destination"""
    guide = DESTINATION_GUIDES.get(city)
    
    if not guide:
        return jsonify({'error': 'Guide not available for this city'}), 404
    
    return jsonify({
        'city': city,
        'guide': guide
    }), 200


@misc_bp.route('/guides', methods=['GET'])
def get_all_guides():
    """Get list of available destination guides"""
    guides = []
    for city, guide in DESTINATION_GUIDES.items():
        guides.append({
            'city': city,
            'description': guide['description'],
            'best_time': guide['best_time'],
            'avg_daily_cost': guide['avg_daily_cost']
        })
    
    return jsonify({'guides': guides}), 200


@misc_bp.route('/advisory/<country>', methods=['GET'])
def get_travel_advisory(country):
    """Get travel advisory for a country"""
    advisory = TravelAdvisory.query.filter_by(country=country).first()
    
    if not advisory:
        # Generate mock advisory
        advisory_data = {
            'country': country,
            'advisory_level': random.randint(1, 3),
            'advisory_text': 'Exercise normal precautions',
            'covid_status': 'Open for travel',
            'requirements': {
                'vaccination_required': False,
                'test_required': False,
                'quarantine_required': False,
                'visa_required': True
            },
            'updated_at': datetime.utcnow().isoformat()
        }
    else:
        advisory_data = advisory.to_dict()
    
    return jsonify(advisory_data), 200


@misc_bp.route('/advisories', methods=['GET'])
def get_all_advisories():
    """Get all travel advisories"""
    advisories = TravelAdvisory.query.all()
    
    result = []
    for advisory in advisories:
        result.append(advisory.to_dict())
    
    return jsonify({'advisories': result}), 200


@misc_bp.route('/calculate-trip-cost', methods=['POST'])
def calculate_trip_cost():
    """Calculate estimated trip cost"""
    data = request.get_json()
    
    destination = data.get('destination')
    duration_days = data.get('duration_days', 7)
    travelers = data.get('travelers', 1)
    travel_class = data.get('travel_class', 'economy')
    include_hotel = data.get('include_hotel', True)
    include_car = data.get('include_car', False)
    
    guide = DESTINATION_GUIDES.get(destination)
    
    if not guide:
        return jsonify({'error': 'Destination not found'}), 404
    
    # Calculate costs
    daily_cost = guide['avg_daily_cost']
    
    flight_cost = {
        'economy': 600,
        'business': 2000,
        'first': 4000
    }.get(travel_class, 600) * travelers
    
    accommodation_cost = daily_cost * 0.4 * duration_days if include_hotel else 0
    food_cost = daily_cost * 0.25 * duration_days
    activities_cost = daily_cost * 0.25 * duration_days
    transport_cost = daily_cost * 0.1 * duration_days
    car_rental_cost = 50 * duration_days if include_car else 0
    
    total_cost = (
        flight_cost + 
        accommodation_cost + 
        food_cost + 
        activities_cost + 
        transport_cost + 
        car_rental_cost
    )
    
    return jsonify({
        'destination': destination,
        'duration_days': duration_days,
        'travelers': travelers,
        'breakdown': {
            'flights': round(flight_cost, 2),
            'accommodation': round(accommodation_cost, 2),
            'food': round(food_cost, 2),
            'activities': round(activities_cost, 2),
            'local_transport': round(transport_cost, 2),
            'car_rental': round(car_rental_cost, 2)
        },
        'total_estimated_cost': round(total_cost, 2),
        'cost_per_person': round(total_cost / travelers, 2),
        'currency': 'USD'
    }), 200


@misc_bp.route('/nearby-airports', methods=['GET'])
def get_nearby_airports():
    """Get airports near a location"""
    lat = request.args.get('lat', type=float)
    lng = request.args.get('lng', type=float)
    radius = request.args.get('radius', 200, type=int)  # km
    
    if not lat or not lng:
        return jsonify({'error': 'Latitude and longitude required'}), 400
    
    import math
    
    airports = Airport.query.all()
    nearby = []
    
    for airport in airports:
        if airport.latitude and airport.longitude:
            # Haversine formula
            R = 6371  # Earth's radius in km
            
            lat1, lon1, lat2, lon2 = map(math.radians, [lat, lng, airport.latitude, airport.longitude])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            distance = R * c
            
            if distance <= radius:
                nearby.append({
                    'airport': airport.to_dict(),
                    'distance_km': round(distance, 1)
                })
    
    nearby.sort(key=lambda x: x['distance_km'])
    
    return jsonify({
        'airports': nearby,
        'search_location': {'lat': lat, 'lng': lng},
        'radius_km': radius
    }), 200


@misc_bp.route('/app-info', methods=['GET'])
def get_app_info():
    """Get application information"""
    return jsonify({
        'name': 'AI Travel Booking Assistant',
        'version': '1.0.0',
        'description': 'AI-powered flight booking with personalized recommendations',
        'features': [
            'Flight Search & Booking',
            'AI Recommendations',
            'Natural Language Chatbot',
            'Price Prediction',
            'Price Alerts',
            'Travel Guides',
            'Weather Information',
            'Currency Converter'
        ],
        'supported_airlines': 20,
        'supported_airports': 100,
        'api_version': '1.0'
    }), 200


@misc_bp.route('/feedback', methods=['POST'])
def submit_app_feedback():
    """Submit app feedback"""
    data = request.get_json()
    
    # In production, save to database
    return jsonify({
        'message': 'Thank you for your feedback!',
        'feedback_id': random.randint(1000, 9999)
    }), 201


@misc_bp.route('/newsletter/subscribe', methods=['POST'])
def subscribe_newsletter():
    """Subscribe to newsletter"""
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    # In production, save to database
    return jsonify({
        'message': 'Successfully subscribed to newsletter',
        'email': email
    }), 200

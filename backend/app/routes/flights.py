"""
Flight Search and Management Routes
"""
from datetime import datetime, timedelta, date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_, and_, func
from app.models.models import db, Flight, Airport, Airline, SearchHistory, User
import json
import math

from app.utils.airports import resolve_airport_code

flights_bp = Blueprint('flights', __name__)


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points using Haversine formula"""
    R = 6371  # Earth's radius in km
    
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

@flights_bp.route('/search', methods=['POST'])
def search_flights():
    """
    Search for flights
    ---
    tags:
      - Flights
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            origin:
              type: string
            destination:
              type: string
            departure_date:
              type: string
            return_date:
              type: string
            passengers:
              type: integer
            travel_class:
              type: string
            budget_max:
              type: number
            preferred_airlines:
              type: array
            max_stops:
              type: integer
            flexible_dates:
              type: boolean
    """
    data = request.get_json()
    
    origin = resolve_airport_code(data.get('origin', ''))
    destination = resolve_airport_code(data.get('destination', ''))
    departure_date_str = data.get('departure_date')
    return_date_str = data.get('return_date')
    passengers = data.get('passengers', 1)
    travel_class = data.get('travel_class', 'economy')
    budget_max = data.get('budget_max')
    preferred_airlines = data.get('preferred_airlines', [])
    max_stops = data.get('max_stops', 2)
    flexible_dates = data.get('flexible_dates', False)
    departure_time_pref = data.get('departure_time_preference')
    
    # Parse dates
    try:
        departure_date = datetime.strptime(departure_date_str, '%Y-%m-%d').date() if departure_date_str else None
        return_date = datetime.strptime(return_date_str, '%Y-%m-%d').date() if return_date_str else None
    except ValueError:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    
    if not origin or not destination or not departure_date:
        return jsonify({'error': 'Origin, destination, and departure date are required'}), 400
    
    # Build query
    query = Flight.query.filter(
        Flight.origin_code == origin,
        Flight.destination_code == destination,
        Flight.status != 'cancelled'
    )
    
    # Date filter
    if flexible_dates:
        # Search ±3 days
        date_range_start = departure_date - timedelta(days=3)
        date_range_end = departure_date + timedelta(days=3)
        query = query.filter(
            func.date(Flight.departure_time) >= date_range_start,
            func.date(Flight.departure_time) <= date_range_end
        )
    else:
        query = query.filter(func.date(Flight.departure_time) == departure_date)
    
    # Stops filter
    if max_stops is not None:
        query = query.filter(Flight.stops <= max_stops)
    
    # Airline preference
    if preferred_airlines:
        query = query.filter(Flight.airline_code.in_([a.upper() for a in preferred_airlines]))
    
    # Execute query
    flights = query.all()
    
    # If no flights on exact date, search ±7 days automatically
    if not flights and not flexible_dates:
        date_range_start = departure_date - timedelta(days=7)
        date_range_end = departure_date + timedelta(days=7)
        flights = Flight.query.filter(
            Flight.origin_code == origin,
            Flight.destination_code == destination,
            Flight.status != 'cancelled',
            func.date(Flight.departure_time) >= date_range_start,
            func.date(Flight.departure_time) <= date_range_end
        )
        if max_stops is not None:
            flights = flights.filter(Flight.stops <= max_stops)
        if preferred_airlines:
            flights = flights.filter(Flight.airline_code.in_([a.upper() for a in preferred_airlines]))
        flights = flights.all()
    
    # Apply filters and calculate prices
    results = []
    for flight in flights:
        price = flight.get_price(travel_class, departure_date)
        
        # Budget filter
        if budget_max and price > budget_max:
            continue
        
        # Departure time preference
        if departure_time_pref:
            hour = flight.departure_time.hour
            if departure_time_pref == 'morning' and not (6 <= hour < 12):
                continue
            elif departure_time_pref == 'afternoon' and not (12 <= hour < 18):
                continue
            elif departure_time_pref == 'evening' and not (hour >= 18 or hour < 6):
                continue
        
        flight_dict = flight.to_dict(travel_class, departure_date)
        flight_dict['score'] = calculate_flight_score(flight, price, travel_class)
        results.append(flight_dict)
    
    # Sort by price by default
    sort_by = data.get('sort_by', 'price')
    reverse = data.get('sort_order', 'asc') == 'desc'
    
    if sort_by == 'price':
        results.sort(key=lambda x: x['price'], reverse=reverse)
    elif sort_by == 'duration':
        results.sort(key=lambda x: x['duration_minutes'], reverse=reverse)
    elif sort_by == 'departure':
        results.sort(key=lambda x: x['departure_time'], reverse=reverse)
    elif sort_by == 'score':
        results.sort(key=lambda x: x['score'], reverse=not reverse)
    
    # Save search history if user is logged in
    try:
        user_id = get_jwt_identity()
        if user_id:
            search = SearchHistory(
                user_id=user_id,
                origin=origin,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                passengers=passengers,
                travel_class=travel_class,
                budget_max=budget_max,
                preferred_airlines=json.dumps(preferred_airlines),
                max_stops=max_stops,
                departure_time_preference=departure_time_pref,
                results_count=len(results)
            )
            db.session.add(search)
            db.session.commit()
    except:
        pass  # User not authenticated
    
    return jsonify({
        'flights': results,
        'total_count': len(results),
        'search_params': {
            'origin': origin,
            'destination': destination,
            'departure_date': departure_date_str,
            'return_date': return_date_str,
            'passengers': passengers,
            'travel_class': travel_class
        }
    }), 200

def calculate_flight_score(flight, price, travel_class):
    """Calculate a score for flight ranking"""
    score = 100
    
    # Price factor (lower is better)
    score -= price / 10
    
    # Duration factor (shorter is better)
    score -= flight.duration_minutes / 30
    
    # Stops factor (fewer is better)
    score -= flight.stops * 10
    
    # Airline rating
    if flight.airline and flight.airline.rating:
        score += flight.airline.rating * 5
    
    # On-time performance
    if flight.airline and flight.airline.on_time_performance:
        score += (flight.airline.on_time_performance - 80) / 2
    
    return max(0, score)

@flights_bp.route('/multi-city', methods=['POST'])
def search_multi_city():
    """Search for multi-city flights"""
    data = request.get_json()
    
    legs = data.get('legs', [])
    if not legs or len(legs) < 2:
        return jsonify({'error': 'At least 2 legs required for multi-city search'}), 400
    
    passengers = data.get('passengers', 1)
    travel_class = data.get('travel_class', 'economy')
    
    all_results = []
    total_price = 0
    
    for i, leg in enumerate(legs):
        origin = leg.get('origin', '').upper()
        destination = leg.get('destination', '').upper()
        departure_date_str = leg.get('departure_date')
        
        try:
            departure_date = datetime.strptime(departure_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': f'Invalid date format for leg {i+1}'}), 400
        
        flights = Flight.query.filter(
            Flight.origin_code == origin,
            Flight.destination_code == destination,
            func.date(Flight.departure_time) == departure_date,
            Flight.status != 'cancelled'
        ).all()
        
        if not flights:
            return jsonify({'error': f'No flights found for leg {i+1} ({origin} → {destination})'}), 404
        
        best_flight = min(flights, key=lambda f: f.get_price(travel_class, departure_date))
        flight_dict = best_flight.to_dict(travel_class, departure_date)
        all_results.append(flight_dict)
        total_price += flight_dict['price']
    
    return jsonify({
        'legs': all_results,
        'total_price': round(total_price, 2),
        'currency': 'USD',
        'passengers': passengers,
        'travel_class': travel_class
    }), 200

@flights_bp.route('/<int:flight_id>', methods=['GET'])
def get_flight(flight_id):
    """Get flight details by ID"""
    flight = Flight.query.get(flight_id)
    
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    travel_class = request.args.get('class', 'economy')
    
    return jsonify({'flight': flight.to_dict(travel_class)}), 200

@flights_bp.route('/status/<flight_number>', methods=['GET'])
def get_flight_status(flight_number):
    """Get real-time flight status"""
    flight = Flight.query.filter(Flight.flight_number == flight_number).first()
    
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    # Simulate real-time status
    import random
    status_options = ['scheduled', 'on-time', 'delayed', 'departed', 'arrived']
    status_weights = [0.1, 0.5, 0.15, 0.15, 0.1]
    
    status = random.choices(status_options, weights=status_weights)[0]
    
    delay_minutes = 0
    if status == 'delayed':
        delay_minutes = random.randint(15, 120)
    
    return jsonify({
        'flight_number': flight.flight_number,
        'airline': flight.airline.name if flight.airline else None,
        'origin': flight.origin.to_dict() if flight.origin else None,
        'destination': flight.destination.to_dict() if flight.destination else None,
        'scheduled_departure': flight.departure_time.isoformat(),
        'scheduled_arrival': flight.arrival_time.isoformat(),
        'status': status,
        'delay_minutes': delay_minutes,
        'gate': f"{random.choice('ABCDE')}{random.randint(1, 30)}",
        'terminal': random.randint(1, 4)
    }), 200

@flights_bp.route('/airports', methods=['GET'])
def get_airports():
    """Get all airports"""
    search = request.args.get('search', '')
    
    query = Airport.query
    
    if search:
        query = query.filter(
            or_(
                Airport.code.ilike(f'%{search}%'),
                Airport.name.ilike(f'%{search}%'),
                Airport.city.ilike(f'%{search}%')
            )
        )
    
    airports = query.limit(50).all()
    
    return jsonify({
        'airports': [a.to_dict() for a in airports]
    }), 200

@flights_bp.route('/airports/<code>', methods=['GET'])
def get_airport(code):
    """Get airport details by code"""
    airport = Airport.query.filter_by(code=code.upper()).first()
    
    if not airport:
        return jsonify({'error': 'Airport not found'}), 404
    
    # Find nearby airports
    nearby = []
    all_airports = Airport.query.filter(Airport.code != code.upper()).all()
    for other in all_airports:
        if airport.latitude and airport.longitude and other.latitude and other.longitude:
            dist = calculate_distance(
                airport.latitude, airport.longitude,
                other.latitude, other.longitude
            )
            if dist < 300:  # Within 300km
                nearby.append({
                    'airport': other.to_dict(),
                    'distance_km': round(dist, 1)
                })
    
    nearby.sort(key=lambda x: x['distance_km'])
    
    return jsonify({
        'airport': airport.to_dict(),
        'nearby_airports': nearby[:5]
    }), 200

@flights_bp.route('/airlines', methods=['GET'])
def get_airlines():
    """Get all airlines"""
    airlines = Airline.query.all()
    
    return jsonify({
        'airlines': [a.to_dict() for a in airlines]
    }), 200

@flights_bp.route('/airlines/<code>', methods=['GET'])
def get_airline(code):
    """Get airline details by code"""
    airline = Airline.query.filter_by(code=code.upper()).first()
    
    if not airline:
        return jsonify({'error': 'Airline not found'}), 404
    
    return jsonify({'airline': airline.to_dict()}), 200

@flights_bp.route('/price-prediction', methods=['POST'])
def predict_price():
    """Predict if prices will rise or fall"""
    data = request.get_json()
    
    origin = data.get('origin', '').upper()
    destination = data.get('destination', '').upper()
    departure_date_str = data.get('departure_date')
    
    try:
        departure_date = datetime.strptime(departure_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format'}), 400
    
    # Get current average price
    flights = Flight.query.filter(
        Flight.origin_code == origin,
        Flight.destination_code == destination,
        func.date(Flight.departure_time) == departure_date
    ).all()
    
    if not flights:
        return jsonify({'error': 'No flights found for this route'}), 404
    
    current_avg_price = sum(f.get_price() for f in flights) / len(flights)
    
    # Simulate price prediction
    import random
    days_until_flight = (departure_date - date.today()).days
    
    # More volatile prediction for flights further out
    if days_until_flight > 30:
        prediction = random.choice(['rise', 'fall', 'stable'])
        confidence = random.uniform(0.5, 0.8)
    elif days_until_flight > 14:
        prediction = 'rise' if random.random() > 0.4 else 'stable'
        confidence = random.uniform(0.6, 0.85)
    else:
        prediction = 'rise' if random.random() > 0.3 else 'stable'
        confidence = random.uniform(0.7, 0.9)
    
    price_change = random.uniform(5, 20) if prediction == 'rise' else random.uniform(-15, -3) if prediction == 'fall' else 0
    
    return jsonify({
        'route': f"{origin} → {destination}",
        'departure_date': departure_date_str,
        'current_average_price': round(current_avg_price, 2),
        'prediction': prediction,
        'confidence': round(confidence, 2),
        'predicted_change_percent': round(price_change, 1),
        'recommendation': 'Book now' if prediction == 'rise' and confidence > 0.7 else 'Consider waiting' if prediction == 'fall' else 'Prices stable',
        'factors': [
            f"{days_until_flight} days until departure",
            f"{len(flights)} flights available on this route",
            "Peak travel season" if departure_date.month in [6, 7, 8, 12] else "Off-peak season"
        ]
    }), 200

@flights_bp.route('/popular-routes', methods=['GET'])
def get_popular_routes():
    """Get popular flight routes"""
    routes = [
        {'origin': 'DEL', 'destination': 'JFK', 'popularity': 95},
        {'origin': 'DEL', 'destination': 'LHR', 'popularity': 92},
        {'origin': 'DEL', 'destination': 'DXB', 'popularity': 90},
        {'origin': 'BOM', 'destination': 'SIN', 'popularity': 88},
        {'origin': 'DEL', 'destination': 'SIN', 'popularity': 85},
        {'origin': 'JFK', 'destination': 'LAX', 'popularity': 82},
        {'origin': 'LHR', 'destination': 'JFK', 'popularity': 80},
        {'origin': 'DXB', 'destination': 'LHR', 'popularity': 78},
        {'origin': 'SIN', 'destination': 'SYD', 'popularity': 75},
        {'origin': 'DEL', 'destination': 'SYD', 'popularity': 72}
    ]
    
    # Enrich with airport info
    for route in routes:
        origin_airport = Airport.query.filter_by(code=route['origin']).first()
        dest_airport = Airport.query.filter_by(code=route['destination']).first()
        if origin_airport:
            route['origin_city'] = origin_airport.city
        if dest_airport:
            route['destination_city'] = dest_airport.city
    
    return jsonify({'routes': routes}), 200

@flights_bp.route('/seat-map/<int:flight_id>', methods=['GET'])
def get_seat_map(flight_id):
    """Get seat map for a flight"""
    flight = Flight.query.get(flight_id)
    
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    # Generate seat map
    travel_class = request.args.get('class', 'economy')
    
    # Seat configuration based on class
    if travel_class == 'first':
        rows = 4
        seats_per_row = 4
        seat_letters = ['A', 'D', 'G', 'K']
    elif travel_class == 'business':
        rows = 10
        seats_per_row = 6
        seat_letters = ['A', 'C', 'D', 'G', 'H', 'K']
    else:  # economy
        rows = 30
        seats_per_row = 9
        seat_letters = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'K']
    
    import random
    
    seat_map = []
    for row in range(1, rows + 1):
        for letter in seat_letters:
            seat_num = f"{row}{letter}"
            
            # Random availability
            is_available = random.random() > 0.3
            
            # Extra legroom seats
            is_extra_legroom = row in [1, 12, 13]
            
            # Window/aisle
            is_window = letter in ['A', 'K']
            is_aisle = letter in ['C', 'D', 'G', 'H']
            
            # Price modifier
            price_modifier = 0
            if is_extra_legroom:
                price_modifier = 50
            elif is_window or is_aisle:
                price_modifier = 25
            
            seat_map.append({
                'seat_number': seat_num,
                'is_available': is_available,
                'is_window': is_window,
                'is_aisle': is_aisle,
                'is_middle': not is_window and not is_aisle,
                'is_extra_legroom': is_extra_legroom,
                'price_modifier': price_modifier
            })
    
    return jsonify({
        'flight_id': flight_id,
        'aircraft_type': flight.aircraft_type or 'Boeing 777-300ER',
        'travel_class': travel_class,
        'seat_map': seat_map
    }), 200

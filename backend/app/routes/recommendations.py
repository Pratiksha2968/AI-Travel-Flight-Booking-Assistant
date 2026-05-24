"""
AI Recommendations Routes
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.models import db, Flight, User, SearchHistory, Booking, UserFeedback, Airline
from sqlalchemy import func
import json
import numpy as np
from collections import defaultdict

recommendations_bp = Blueprint('recommendations', __name__)

class CollaborativeFilter:
    """Collaborative filtering recommendation engine"""
    
    def __init__(self):
        self.user_item_matrix = None
        self.similarity_matrix = None
    
    def build_user_item_matrix(self):
        """Build user-item matrix from booking history"""
        # Get all bookings with flight and user info
        bookings = Booking.query.filter_by(status='confirmed').all()
        
        user_flights = defaultdict(lambda: defaultdict(float))
        
        for booking in bookings:
            user_id = booking.user_id
            flight_id = booking.flight_id
            # Weight by rating if available
            feedback = UserFeedback.query.filter_by(booking_id=booking.id).first()
            weight = feedback.overall_rating if feedback else 3.0
            user_flights[user_id][flight_id] = weight
        
        return user_flights
    
    def calculate_similarity(self, user_id, user_flights):
        """Calculate similarity between users"""
        if user_id not in user_flights:
            return []
        
        user_items = user_flights[user_id]
        similarities = []
        
        for other_user, other_items in user_flights.items():
            if other_user == user_id:
                continue
            
            # Find common items
            common_items = set(user_items.keys()) & set(other_items.keys())
            
            if not common_items:
                continue
            
            # Calculate cosine similarity
            user_vector = [user_items[i] for i in common_items]
            other_vector = [other_items[i] for i in common_items]
            
            dot_product = sum(a * b for a, b in zip(user_vector, other_vector))
            user_norm = sum(a ** 2 for a in user_vector) ** 0.5
            other_norm = sum(b ** 2 for b in other_vector) ** 0.5
            
            if user_norm and other_norm:
                similarity = dot_product / (user_norm * other_norm)
                similarities.append((other_user, similarity))
        
        return sorted(similarities, key=lambda x: x[1], reverse=True)
    
    def recommend_flights(self, user_id, n=10):
        """Recommend flights based on similar users"""
        user_flights = self.build_user_item_matrix()
        similarities = self.calculate_similarity(user_id, user_flights)
        
        if not similarities:
            return []
        
        # Get flights from similar users
        recommended = defaultdict(float)
        user_booked = set(user_flights[user_id].keys()) if user_id in user_flights else set()
        
        for similar_user, similarity in similarities[:5]:  # Top 5 similar users
            for flight_id, rating in user_flights[similar_user].items():
                if flight_id not in user_booked:
                    recommended[flight_id] += similarity * rating
        
        # Sort by recommendation score
        sorted_recommendations = sorted(recommended.items(), key=lambda x: x[1], reverse=True)
        
        return [item[0] for item in sorted_recommendations[:n]]


class ContentBasedFilter:
    """Content-based filtering recommendation engine"""
    
    def extract_flight_features(self, flight):
        """Extract features from a flight"""
        airline = flight.airline
        
        features = {
            'airline_rating': airline.rating if airline else 3.5,
            'on_time_performance': airline.on_time_performance if airline else 80,
            'stops': flight.stops,
            'duration_normalized': flight.duration_minutes / 1000,  # Normalize
            'demand_factor': flight.demand_factor,
            'is_direct': 1 if flight.stops == 0 else 0
        }
        
        return features
    
    def get_user_preferences(self, user_id):
        """Extract user preferences from history"""
        user = User.query.get(user_id)
        
        preferences = {
            'preferred_airline': user.preferred_airline if user else None,
            'preferred_class': user.preferred_class if user else 'economy',
            'preferred_seat': user.preferred_seat if user else 'window'
        }
        
        # Analyze booking history
        bookings = Booking.query.filter_by(user_id=user_id, status='confirmed').all()
        
        if bookings:
            # Most booked airlines
            airline_counts = defaultdict(int)
            for booking in bookings:
                if booking.flight and booking.flight.airline:
                    airline_counts[booking.flight.airline.code] += 1
            
            if airline_counts:
                preferences['frequent_airline'] = max(airline_counts.items(), key=lambda x: x[1])[0]
            
            # Average price preference
            avg_price = sum(b.total_price for b in bookings) / len(bookings)
            preferences['avg_price'] = avg_price
            
            # Preferred departure times
            morning = afternoon = evening = 0
            for booking in bookings:
                if booking.flight:
                    hour = booking.flight.departure_time.hour
                    if 6 <= hour < 12:
                        morning += 1
                    elif 12 <= hour < 18:
                        afternoon += 1
                    else:
                        evening += 1
            
            if morning >= afternoon and morning >= evening:
                preferences['preferred_time'] = 'morning'
            elif afternoon >= evening:
                preferences['preferred_time'] = 'afternoon'
            else:
                preferences['preferred_time'] = 'evening'
        
        return preferences
    
    def calculate_flight_score(self, flight, preferences):
        """Calculate how well a flight matches user preferences"""
        score = 0
        reasons = []
        
        airline = flight.airline
        
        # Airline preference
        if preferences.get('preferred_airline') and airline:
            if airline.code == preferences['preferred_airline']:
                score += 20
                reasons.append(f"Your preferred airline ({airline.name})")
        
        # Frequent airline bonus
        if preferences.get('frequent_airline') and airline:
            if airline.code == preferences['frequent_airline']:
                score += 10
                reasons.append("Airline you frequently fly with")
        
        # Direct flight preference
        if flight.stops == 0:
            score += 15
            reasons.append("Direct flight - no layovers")
        elif flight.stops == 1:
            score += 5
        
        # Time preference
        if preferences.get('preferred_time') and flight.departure_time:
            hour = flight.departure_time.hour
            pref_time = preferences['preferred_time']
            
            if pref_time == 'morning' and 6 <= hour < 12:
                score += 10
                reasons.append("Morning departure as per your preference")
            elif pref_time == 'afternoon' and 12 <= hour < 18:
                score += 10
                reasons.append("Afternoon departure as per your preference")
            elif pref_time == 'evening' and (hour >= 18 or hour < 6):
                score += 10
                reasons.append("Evening departure as per your preference")
        
        # Price consideration
        price = flight.get_price(preferences.get('preferred_class', 'economy'))
        if preferences.get('avg_price'):
            if price < preferences['avg_price'] * 0.8:
                score += 15
                reasons.append(f"Great price at ${price:.2f}")
            elif price < preferences['avg_price']:
                score += 10
                reasons.append(f"Good price at ${price:.2f}")
        
        # Airline quality
        if airline:
            if airline.rating >= 4.0:
                score += 10
                reasons.append(f"Highly rated airline ({airline.rating}/5)")
            if airline.on_time_performance >= 90:
                score += 5
                reasons.append("Excellent on-time performance")
        
        return score, reasons


@recommendations_bp.route('/personalized', methods=['GET'])
@jwt_required()
def get_personalized_recommendations():
    """Get personalized flight recommendations"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Get user preferences
    content_filter = ContentBasedFilter()
    preferences = content_filter.get_user_preferences(user_id)
    
    # Get recent searches to suggest similar routes
    recent_searches = SearchHistory.query.filter_by(user_id=user_id).order_by(
        SearchHistory.searched_at.desc()
    ).limit(5).all()
    
    recommended_flights = []
    
    # Get available flights for routes user has searched
    for search in recent_searches:
        flights = Flight.query.filter(
            Flight.origin_code == search.origin,
            Flight.destination_code == search.destination,
            Flight.departure_time >= datetime.utcnow(),
            Flight.status != 'cancelled'
        ).limit(20).all()
        
        for flight in flights:
            score, reasons = content_filter.calculate_flight_score(flight, preferences)
            
            flight_dict = flight.to_dict(search.travel_class)
            flight_dict['recommendation_score'] = score
            flight_dict['recommendation_reasons'] = reasons
            recommended_flights.append(flight_dict)
    
    # Also get some popular routes
    popular_flights = Flight.query.filter(
        Flight.departure_time >= datetime.utcnow(),
        Flight.status != 'cancelled'
    ).order_by(Flight.demand_factor.desc()).limit(10).all()
    
    for flight in popular_flights:
        score, reasons = content_filter.calculate_flight_score(flight, preferences)
        
        flight_dict = flight.to_dict(preferences.get('preferred_class', 'economy'))
        flight_dict['recommendation_score'] = score + 5  # Boost popular flights
        flight_dict['recommendation_reasons'] = reasons + ["Popular route"]
        recommended_flights.append(flight_dict)
    
    # Sort by score and remove duplicates
    seen_ids = set()
    unique_recommendations = []
    for flight in sorted(recommended_flights, key=lambda x: x['recommendation_score'], reverse=True):
        if flight['id'] not in seen_ids:
            seen_ids.add(flight['id'])
            unique_recommendations.append(flight)
    
    return jsonify({
        'recommendations': unique_recommendations[:15],
        'user_preferences': preferences,
        'total_count': len(unique_recommendations)
    }), 200


@recommendations_bp.route('/similar-flights/<int:flight_id>', methods=['GET'])
def get_similar_flights(flight_id):
    """Get flights similar to a given flight"""
    flight = Flight.query.get(flight_id)
    
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    # Find similar flights on same route
    similar_flights = Flight.query.filter(
        Flight.origin_code == flight.origin_code,
        Flight.destination_code == flight.destination_code,
        Flight.id != flight_id,
        Flight.departure_time >= datetime.utcnow(),
        Flight.status != 'cancelled'
    ).limit(10).all()
    
    results = []
    for similar in similar_flights:
        flight_dict = similar.to_dict()
        
        # Calculate similarity score
        similarity = 100
        
        # Same airline bonus
        if similar.airline_code == flight.airline_code:
            similarity += 20
        
        # Close departure time
        time_diff = abs((similar.departure_time - flight.departure_time).total_seconds() / 3600)
        if time_diff < 2:
            similarity += 15
        elif time_diff < 6:
            similarity += 10
        
        # Similar duration
        duration_diff = abs(similar.duration_minutes - flight.duration_minutes)
        if duration_diff < 30:
            similarity += 10
        
        # Same stops
        if similar.stops == flight.stops:
            similarity += 15
        
        flight_dict['similarity_score'] = similarity
        results.append(flight_dict)
    
    results.sort(key=lambda x: x['similarity_score'], reverse=True)
    
    return jsonify({
        'reference_flight': flight.to_dict(),
        'similar_flights': results
    }), 200


@recommendations_bp.route('/trending', methods=['GET'])
def get_trending_flights():
    """Get trending/popular flights"""
    # Get most searched routes
    trending_routes = db.session.query(
        SearchHistory.origin,
        SearchHistory.destination,
        func.count(SearchHistory.id).label('search_count')
    ).filter(
        SearchHistory.searched_at >= datetime.utcnow() - timedelta(days=7)
    ).group_by(
        SearchHistory.origin,
        SearchHistory.destination
    ).order_by(
        func.count(SearchHistory.id).desc()
    ).limit(10).all()
    
    trending_flights = []
    for origin, destination, count in trending_routes:
        # Get top flight for this route
        flight = Flight.query.filter(
            Flight.origin_code == origin,
            Flight.destination_code == destination,
            Flight.departure_time >= datetime.utcnow(),
            Flight.status != 'cancelled'
        ).order_by(Flight.demand_factor.desc()).first()
        
        if flight:
            flight_dict = flight.to_dict()
            flight_dict['trending_score'] = count
            trending_flights.append(flight_dict)
    
    return jsonify({
        'trending_flights': trending_flights
    }), 200


@recommendations_bp.route('/deals', methods=['GET'])
def get_deals():
    """Get best deals and offers"""
    from datetime import date
    
    # Get flights with good prices (low demand factor)
    deals = Flight.query.filter(
        Flight.departure_time >= datetime.utcnow(),
        Flight.departure_time <= datetime.utcnow() + timedelta(days=90),
        Flight.status != 'cancelled',
        Flight.demand_factor < 1.0
    ).order_by(Flight.demand_factor).limit(20).all()
    
    # Fallback: show upcoming flights if no low-demand deals
    if not deals:
        deals = Flight.query.filter(
            Flight.departure_time >= datetime.utcnow(),
            Flight.status != 'cancelled'
        ).order_by(Flight.demand_factor).limit(20).all()
    
    results = []
    for flight in deals:
        flight_dict = flight.to_dict()
        
        # Calculate discount
        original_price = flight_dict['price'] / flight.demand_factor
        discount_percent = (1 - flight.demand_factor) * 100
        
        flight_dict['original_price'] = round(original_price, 2)
        flight_dict['discount_percent'] = round(discount_percent, 1)
        flight_dict['deal_reason'] = "Limited time offer" if discount_percent > 15 else "Great price"
        
        results.append(flight_dict)
    
    return jsonify({
        'deals': results,
        'message': f"Found {len(results)} deals for you"
    }), 200


@recommendations_bp.route('/smart-suggest', methods=['POST'])
@jwt_required()
def smart_suggest():
    """Smart suggestion based on user input and context"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    data = request.get_json()
    
    origin = data.get('origin')
    destination = data.get('destination')
    budget = data.get('budget')
    dates = data.get('dates', [])
    
    suggestions = []
    
    # Content-based filtering
    content_filter = ContentBasedFilter()
    preferences = content_filter.get_user_preferences(user_id) if user else {}
    
    # Build query
    query = Flight.query.filter(
        Flight.departure_time >= datetime.utcnow(),
        Flight.status != 'cancelled'
    )
    
    if origin:
        query = query.filter(Flight.origin_code == origin.upper())
    if destination:
        query = query.filter(Flight.destination_code == destination.upper())
    
    flights = query.limit(50).all()
    
    for flight in flights:
        score, reasons = content_filter.calculate_flight_score(flight, preferences)
        
        # Budget check
        price = flight.get_price(preferences.get('preferred_class', 'economy'))
        if budget and price > budget:
            continue
        
        flight_dict = flight.to_dict(preferences.get('preferred_class', 'economy'))
        flight_dict['suggestion_score'] = score
        flight_dict['suggestion_reasons'] = reasons
        suggestions.append(flight_dict)
    
    # Sort by score
    suggestions.sort(key=lambda x: x['suggestion_score'], reverse=True)
    
    return jsonify({
        'suggestions': suggestions[:10],
        'total_count': len(suggestions)
    }), 200


@recommendations_bp.route('/explain/<int:flight_id>', methods=['GET'])
@jwt_required()
def explain_recommendation(flight_id):
    """Explain why a flight is recommended"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    flight = Flight.query.get(flight_id)
    
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    content_filter = ContentBasedFilter()
    preferences = content_filter.get_user_preferences(user_id) if user else {}
    
    score, reasons = content_filter.calculate_flight_score(flight, preferences)
    
    # Additional explanations
    explanations = {
        'overall_score': score,
        'reasons': reasons,
        'factors': []
    }
    
    # Price factor
    price = flight.get_price(preferences.get('preferred_class', 'economy'))
    explanations['factors'].append({
        'name': 'Price',
        'value': f"${price:.2f}",
        'impact': 'positive' if price < 500 else 'neutral',
        'description': f"{'Competitive' if price < 500 else 'Standard'} pricing for this route"
    })
    
    # Duration factor
    explanations['factors'].append({
        'name': 'Duration',
        'value': f"{flight.duration_minutes // 60}h {flight.duration_minutes % 60}m",
        'impact': 'positive' if flight.duration_minutes < 600 else 'neutral',
        'description': f"{'Short' if flight.duration_minutes < 600 else 'Average'} flight duration"
    })
    
    # Stops factor
    explanations['factors'].append({
        'name': 'Stops',
        'value': 'Direct' if flight.stops == 0 else f"{flight.stops} stop(s)",
        'impact': 'positive' if flight.stops == 0 else 'neutral',
        'description': 'No layovers' if flight.stops == 0 else f"Layover of {flight.stops} stop(s)"
    })
    
    # Airline factor
    if flight.airline:
        explanations['factors'].append({
            'name': 'Airline Quality',
            'value': f"{flight.airline.rating}/5",
            'impact': 'positive' if flight.airline.rating >= 4.0 else 'neutral',
            'description': f"{flight.airline.name} has a {flight.airline.rating}/5 rating"
        })
    
    return jsonify({
        'flight': flight.to_dict(),
        'explanation': explanations
    }), 200

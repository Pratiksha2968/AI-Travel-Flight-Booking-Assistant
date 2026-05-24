"""
Hotel Search Routes
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from app.models.models import db, Hotel
import json

hotels_bp = Blueprint('hotels', __name__)

@hotels_bp.route('/search', methods=['POST'])
def search_hotels():
    """Search for hotels"""
    data = request.get_json()
    
    city = data.get('city', '')
    country = data.get('country', '')
    check_in = data.get('check_in_date')
    check_out = data.get('check_out_date')
    guests = data.get('guests', 2)
    rooms = data.get('rooms', 1)
    min_price = data.get('min_price')
    max_price = data.get('max_price')
    star_rating = data.get('star_rating')
    
    # Build query
    query = Hotel.query
    
    if city:
        query = query.filter(Hotel.city.ilike(f'%{city}%'))
    if country:
        query = query.filter(Hotel.country.ilike(f'%{country}%'))
    if min_price:
        query = query.filter(Hotel.price_per_night >= min_price)
    if max_price:
        query = query.filter(Hotel.price_per_night <= max_price)
    if star_rating:
        query = query.filter(Hotel.star_rating >= star_rating)
    
    hotels = query.all()
    
    results = []
    for hotel in hotels:
        hotel_dict = hotel.to_dict()
        
        # Calculate total price
        if check_in and check_out:
            try:
                check_in_date = datetime.strptime(check_in, '%Y-%m-%d')
                check_out_date = datetime.strptime(check_out, '%Y-%m-%d')
                nights = (check_out_date - check_in_date).days
                hotel_dict['total_price'] = round(hotel.price_per_night * nights * rooms, 2)
                hotel_dict['nights'] = nights
            except:
                pass
        
        results.append(hotel_dict)
    
    # Sort by rating
    results.sort(key=lambda x: x['rating'], reverse=True)
    
    return jsonify({
        'hotels': results,
        'total_count': len(results),
        'search_params': {
            'city': city,
            'check_in': check_in,
            'check_out': check_out,
            'guests': guests,
            'rooms': rooms
        }
    }), 200

@hotels_bp.route('/<int:hotel_id>', methods=['GET'])
def get_hotel(hotel_id):
    """Get hotel details"""
    hotel = Hotel.query.get(hotel_id)
    
    if not hotel:
        return jsonify({'error': 'Hotel not found'}), 404
    
    return jsonify({'hotel': hotel.to_dict()}), 200

@hotels_bp.route('/popular', methods=['GET'])
def get_popular_hotels():
    """Get popular hotels"""
    hotels = Hotel.query.order_by(Hotel.rating.desc()).limit(10).all()
    
    return jsonify({
        'hotels': [h.to_dict() for h in hotels]
    }), 200

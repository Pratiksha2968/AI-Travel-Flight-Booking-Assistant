"""
Car Rental Routes
"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models.models import db, CarRental

cars_bp = Blueprint('cars', __name__)

@cars_bp.route('/search', methods=['POST'])
def search_cars():
    """Search for car rentals"""
    data = request.get_json()
    
    pickup_city = data.get('pickup_city', '')
    pickup_date = data.get('pickup_date')
    dropoff_date = data.get('dropoff_date')
    car_type = data.get('car_type')  # compact, sedan, suv, luxury
    
    # Build query
    query = CarRental.query.filter_by(is_available=True)
    
    if pickup_city:
        query = query.filter(CarRental.pickup_city.ilike(f'%{pickup_city}%'))
    if car_type:
        query = query.filter_by(car_type=car_type)
    
    cars = query.all()
    
    results = []
    for car in cars:
        car_dict = car.to_dict()
        
        # Calculate total price
        if pickup_date and dropoff_date:
            try:
                pickup = datetime.strptime(pickup_date, '%Y-%m-%d')
                dropoff = datetime.strptime(dropoff_date, '%Y-%m-%d')
                days = (dropoff - pickup).days
                car_dict['total_price'] = round(car.price_per_day * days, 2)
                car_dict['rental_days'] = days
            except:
                pass
        
        results.append(car_dict)
    
    return jsonify({
        'cars': results,
        'total_count': len(results)
    }), 200

@cars_bp.route('/<int:car_id>', methods=['GET'])
def get_car(car_id):
    """Get car rental details"""
    car = CarRental.query.get(car_id)
    
    if not car:
        return jsonify({'error': 'Car not found'}), 404
    
    return jsonify({'car': car.to_dict()}), 200

@cars_bp.route('/popular', methods=['GET'])
def get_popular_cars():
    """Get popular car rentals"""
    cars = CarRental.query.filter_by(is_available=True).order_by(CarRental.price_per_day).limit(10).all()
    
    return jsonify({
        'cars': [c.to_dict() for c in cars]
    }), 200

@cars_bp.route('/types', methods=['GET'])
def get_car_types():
    """Get available car types"""
    types = [
        {'id': 'compact', 'name': 'Compact', 'description': 'Fuel-efficient and easy to park'},
        {'id': 'sedan', 'name': 'Sedan', 'description': 'Comfortable for city and highway driving'},
        {'id': 'suv', 'name': 'SUV', 'description': 'Spacious and great for families'},
        {'id': 'luxury', 'name': 'Luxury', 'description': 'Premium comfort and features'}
    ]
    
    return jsonify({'types': types}), 200

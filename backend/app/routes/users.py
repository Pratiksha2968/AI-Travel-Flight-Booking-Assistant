"""
User Management Routes
"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.models import db, User, SearchHistory, PriceAlert, UserFeedback
from app.utils.jwt_helpers import get_current_user, parse_user_id

users_bp = Blueprint('users', __name__)

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    return jsonify({'user': user.to_dict()}), 200

@users_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    data = request.get_json()
    
    updatable_fields = [
        'first_name', 'last_name', 'phone', 'avatar_url',
        'preferred_airline', 'preferred_class', 'preferred_seat',
        'meal_preference', 'home_airport', 'currency', 'language', 'dark_mode'
    ]
    
    for field in updatable_fields:
        if field in data:
            setattr(user, field, data[field])
    
    db.session.commit()
    
    return jsonify({
        'message': 'Profile updated successfully',
        'user': user.to_dict()
    }), 200

@users_bp.route('/preferences', methods=['GET'])
@jwt_required()
def get_preferences():
    """Get user travel preferences"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    return jsonify({
        'preferences': {
            'preferred_airline': user.preferred_airline,
            'preferred_class': user.preferred_class,
            'preferred_seat': user.preferred_seat,
            'meal_preference': user.meal_preference,
            'home_airport': user.home_airport,
            'currency': user.currency,
            'language': user.language
        }
    }), 200

@users_bp.route('/preferences', methods=['PUT'])
@jwt_required()
def update_preferences():
    """Update user travel preferences"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    data = request.get_json()
    
    preference_fields = [
        'preferred_airline', 'preferred_class', 'preferred_seat',
        'meal_preference', 'home_airport', 'currency', 'language'
    ]
    
    for field in preference_fields:
        if field in data:
            setattr(user, field, data[field])
    
    db.session.commit()
    
    return jsonify({
        'message': 'Preferences updated successfully',
        'preferences': {
            'preferred_airline': user.preferred_airline,
            'preferred_class': user.preferred_class,
            'preferred_seat': user.preferred_seat,
            'meal_preference': user.meal_preference,
            'home_airport': user.home_airport,
            'currency': user.currency,
            'language': user.language
        }
    }), 200

@users_bp.route('/search-history', methods=['GET'])
@jwt_required()
def get_search_history():
    """Get user search history"""
    user_id = parse_user_id(get_jwt_identity())
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    searches = SearchHistory.query.filter_by(user_id=user_id).order_by(
        SearchHistory.searched_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'searches': [s.to_dict() for s in searches.items],
        'total': searches.total,
        'pages': searches.pages,
        'current_page': page
    }), 200

@users_bp.route('/search-history/<int:search_id>', methods=['DELETE'])
@jwt_required()
def delete_search_history(search_id):
    """Delete a search history entry"""
    user_id = parse_user_id(get_jwt_identity())
    
    search = SearchHistory.query.filter_by(id=search_id, user_id=user_id).first()
    
    if not search:
        return jsonify({'error': 'Search entry not found'}), 404
    
    db.session.delete(search)
    db.session.commit()
    
    return jsonify({'message': 'Search history deleted'}), 200

@users_bp.route('/search-history', methods=['DELETE'])
@jwt_required()
def clear_search_history():
    """Clear all search history"""
    user_id = parse_user_id(get_jwt_identity())
    
    SearchHistory.query.filter_by(user_id=user_id).delete()
    db.session.commit()
    
    return jsonify({'message': 'Search history cleared'}), 200

@users_bp.route('/price-alerts', methods=['GET'])
@jwt_required()
def get_price_alerts():
    """Get user price alerts"""
    user_id = parse_user_id(get_jwt_identity())
    
    alerts = PriceAlert.query.filter_by(user_id=user_id).order_by(
        PriceAlert.created_at.desc()
    ).all()
    
    return jsonify({
        'alerts': [a.to_dict() for a in alerts]
    }), 200

@users_bp.route('/price-alerts', methods=['POST'])
@jwt_required()
def create_price_alert():
    """Create a price alert"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    data = request.get_json()
    
    alert = PriceAlert(
        user_id=user_id,
        origin=data.get('origin', '').upper(),
        destination=data.get('destination', '').upper(),
        target_price=data.get('target_price'),
        travel_class=data.get('travel_class', 'economy'),
        departure_date_from=data.get('departure_date_from'),
        departure_date_to=data.get('departure_date_to')
    )
    
    db.session.add(alert)
    db.session.commit()
    
    return jsonify({
        'message': 'Price alert created successfully',
        'alert': alert.to_dict()
    }), 201

@users_bp.route('/price-alerts/<int:alert_id>', methods=['PUT'])
@jwt_required()
def update_price_alert(alert_id):
    """Update a price alert"""
    user_id = parse_user_id(get_jwt_identity())
    
    alert = PriceAlert.query.filter_by(id=alert_id, user_id=user_id).first()
    
    if not alert:
        return jsonify({'error': 'Price alert not found'}), 404
    
    data = request.get_json()
    
    if 'target_price' in data:
        alert.target_price = data['target_price']
    if 'is_active' in data:
        alert.is_active = data['is_active']
    
    db.session.commit()
    
    return jsonify({
        'message': 'Price alert updated',
        'alert': alert.to_dict()
    }), 200

@users_bp.route('/price-alerts/<int:alert_id>', methods=['DELETE'])
@jwt_required()
def delete_price_alert(alert_id):
    """Delete a price alert"""
    user_id = parse_user_id(get_jwt_identity())
    
    alert = PriceAlert.query.filter_by(id=alert_id, user_id=user_id).first()
    
    if not alert:
        return jsonify({'error': 'Price alert not found'}), 404
    
    db.session.delete(alert)
    db.session.commit()
    
    return jsonify({'message': 'Price alert deleted'}), 200

@users_bp.route('/loyalty', methods=['GET'])
@jwt_required()
def get_loyalty_info():
    """Get user loyalty points and tier info"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    # Calculate tier progress
    tier_thresholds = {
        'bronze': 0,
        'silver': 2000,
        'gold': 5000,
        'platinum': 10000
    }
    
    current_tier = user.membership_tier
    current_points = user.loyalty_points
    
    next_tier = None
    points_to_next = 0
    progress = 100
    
    tiers = ['bronze', 'silver', 'gold', 'platinum']
    current_index = tiers.index(current_tier)
    
    if current_index < len(tiers) - 1:
        next_tier = tiers[current_index + 1]
        next_threshold = tier_thresholds[next_tier]
        current_threshold = tier_thresholds[current_tier]
        points_to_next = next_threshold - current_points
        progress = ((current_points - current_threshold) / (next_threshold - current_threshold)) * 100
    
    # Calculate benefits
    benefits = {
        'bronze': {
            'points_multiplier': 1.0,
            'priority_boarding': False,
            'lounge_access': False,
            'free_seat_selection': False
        },
        'silver': {
            'points_multiplier': 1.25,
            'priority_boarding': True,
            'lounge_access': False,
            'free_seat_selection': False
        },
        'gold': {
            'points_multiplier': 1.5,
            'priority_boarding': True,
            'lounge_access': True,
            'free_seat_selection': True
        },
        'platinum': {
            'points_multiplier': 2.0,
            'priority_boarding': True,
            'lounge_access': True,
            'free_seat_selection': True
        }
    }
    
    return jsonify({
        'points': current_points,
        'tier': current_tier,
        'next_tier': next_tier,
        'points_to_next_tier': max(0, points_to_next),
        'progress_to_next_tier': min(100, max(0, progress)),
        'benefits': benefits.get(current_tier, benefits['bronze']),
        'history': {
            'total_earned': current_points,
            'total_used': 0
        }
    }), 200

@users_bp.route('/feedback', methods=['POST'])
@jwt_required()
def submit_feedback():
    """Submit booking feedback"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    data = request.get_json()
    
    feedback = UserFeedback(
        user_id=user_id,
        flight_id=data.get('flight_id'),
        booking_id=data.get('booking_id'),
        overall_rating=data.get('overall_rating'),
        price_rating=data.get('price_rating'),
        service_rating=data.get('service_rating'),
        comfort_rating=data.get('comfort_rating'),
        comment=data.get('comment'),
        would_recommend=data.get('would_recommend')
    )
    
    db.session.add(feedback)
    db.session.commit()
    
    user.loyalty_points += 50
    db.session.commit()
    
    return jsonify({
        'message': 'Feedback submitted successfully. You earned 50 bonus points!',
        'feedback_id': feedback.id
    }), 201

@users_bp.route('/saved-travelers', methods=['GET'])
@jwt_required()
def get_saved_travelers():
    """Get saved traveler details"""
    user_id = parse_user_id(get_jwt_identity())
    
    # In production, this would come from a separate table
    return jsonify({
        'travelers': []
    }), 200

@users_bp.route('/saved-travelers', methods=['POST'])
@jwt_required()
def save_traveler():
    """Save traveler details for future bookings"""
    user_id = parse_user_id(get_jwt_identity())
    
    data = request.get_json()
    
    # In production, save to a separate table
    return jsonify({
        'message': 'Traveler details saved successfully'
    }), 201

@users_bp.route('/settings', methods=['GET'])
@jwt_required()
def get_settings():
    """Get user settings"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    return jsonify({
        'settings': {
            'currency': user.currency,
            'language': user.language,
            'dark_mode': user.dark_mode,
            'notifications': {
                'email': True,
                'push': True,
                'price_alerts': True,
                'booking_updates': True
            }
        }
    }), 200

@users_bp.route('/settings', methods=['PUT'])
@jwt_required()
def update_settings():
    """Update user settings"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    data = request.get_json()
    
    if 'currency' in data:
        user.currency = data['currency']
    if 'language' in data:
        user.language = data['language']
    if 'dark_mode' in data:
        user.dark_mode = data['dark_mode']
    
    db.session.commit()
    
    return jsonify({
        'message': 'Settings updated successfully',
        'settings': {
            'currency': user.currency,
            'language': user.language,
            'dark_mode': user.dark_mode
        }
    }), 200

@users_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_dashboard():
    """Get user dashboard data"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    user_id = user.id
    
    from app.models.models import Booking
    from sqlalchemy import func
    
    # Get recent bookings
    recent_bookings = Booking.query.filter_by(user_id=user_id).order_by(
        Booking.booking_date.desc()
    ).limit(5).all()
    
    # Get active alerts
    active_alerts = PriceAlert.query.filter_by(user_id=user_id, is_active=True).count()
    
    # Get search stats
    recent_searches = SearchHistory.query.filter_by(user_id=user_id).order_by(
        SearchHistory.searched_at.desc()
    ).limit(5).all()
    
    # Get most searched destinations
    top_destinations = db.session.query(
        SearchHistory.destination,
        func.count(SearchHistory.id).label('count')
    ).filter_by(user_id=user_id).group_by(SearchHistory.destination).order_by(
        func.count(SearchHistory.id).desc()
    ).limit(5).all()
    
    return jsonify({
        'user': user.to_dict(),
        'loyalty': {
            'points': user.loyalty_points,
            'tier': user.membership_tier
        },
        'recent_bookings': [b.to_dict() for b in recent_bookings],
        'active_alerts': active_alerts,
        'recent_searches': [s.to_dict() for s in recent_searches],
        'top_destinations': [
            {'code': d[0], 'count': d[1]} for d in top_destinations
        ]
    }), 200

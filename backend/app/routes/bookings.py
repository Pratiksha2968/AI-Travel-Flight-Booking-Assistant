"""
Booking Management Routes
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.models import db, Booking, Flight, User
from app.utils.jwt_helpers import get_current_user, parse_user_id
import json
import random
import string

bookings_bp = Blueprint('bookings', __name__)

def generate_booking_reference():
    """Generate a unique booking reference"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def generate_e_ticket():
    """Generate e-ticket number"""
    prefix = ''.join(random.choices(string.digits, k=3))
    suffix = ''.join(random.choices(string.digits, k=10))
    return f"{prefix}-{suffix}"

def calculate_loyalty_points(price):
    """Calculate loyalty points earned"""
    return int(price * 2)  # 2 points per dollar

@bookings_bp.route('/create', methods=['POST'])
@jwt_required()
def create_booking():
    """
    Create a new booking
    ---
    tags:
      - Bookings
    security:
      - JWT: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            flight_id:
              type: integer
            return_flight_id:
              type: integer
            trip_type:
              type: string
            travel_class:
              type: string
            passengers:
              type: array
            seat_selections:
              type: object
            meal_preferences:
              type: object
            special_requests:
              type: string
            travel_insurance:
              type: boolean
            payment_method:
              type: string
            points_used:
              type: integer
    """
    user = get_current_user()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    user_id = user.id
    data = request.get_json()
    
    # Required fields
    flight_id = data.get('flight_id')
    passengers = data.get('passengers', [])
    travel_class = data.get('travel_class', 'economy')
    trip_type = data.get('trip_type', 'one-way')
    payment_method = data.get('payment_method')
    
    if not flight_id:
        return jsonify({'error': 'Flight ID is required'}), 400
    
    if not passengers:
        return jsonify({'error': 'At least one passenger is required'}), 400
    
    # Get flight
    flight = Flight.query.get(flight_id)
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404
    
    # Get return flight if round-trip
    return_flight = None
    if trip_type == 'round-trip' and data.get('return_flight_id'):
        return_flight = Flight.query.get(data['return_flight_id'])
    
    # Calculate total price
    outbound_price = flight.get_price(travel_class)
    total_price = outbound_price * len(passengers)
    
    if return_flight:
        return_price = return_flight.get_price(travel_class)
        total_price += return_price * len(passengers)
    
    # Add-ons
    seat_selections = data.get('seat_selections', {})
    seat_charges = sum(seat.get('price_modifier', 0) for seat in seat_selections.values())
    total_price += seat_charges
    
    # Travel insurance
    travel_insurance = data.get('travel_insurance', False)
    if travel_insurance:
        total_price += len(passengers) * 25  # $25 per passenger
    
    # Loyalty points
    points_used = data.get('points_used', 0)
    if points_used > user.loyalty_points:
        return jsonify({'error': 'Insufficient loyalty points'}), 400
    
    points_discount = min(points_used, total_price)
    total_price -= points_discount
    
    # Create booking
    booking = Booking(
        booking_reference=generate_booking_reference(),
        user_id=user_id,
        flight_id=flight_id,
        return_flight_id=data.get('return_flight_id'),
        trip_type=trip_type,
        travel_class=travel_class,
        passengers=json.dumps(passengers),
        seat_selections=json.dumps(seat_selections),
        meal_preferences=json.dumps(data.get('meal_preferences', {})),
        special_requests=data.get('special_requests'),
        travel_insurance=travel_insurance,
        total_price=round(total_price, 2),
        payment_status='paid' if payment_method else 'pending',
        payment_method=payment_method,
        points_used=points_used,
        points_earned=calculate_loyalty_points(total_price)
    )
    
    db.session.add(booking)
    
    # Update user loyalty points
    user.loyalty_points -= points_used
    user.loyalty_points += booking.points_earned
    
    # Update membership tier
    if user.loyalty_points >= 10000:
        user.membership_tier = 'platinum'
    elif user.loyalty_points >= 5000:
        user.membership_tier = 'gold'
    elif user.loyalty_points >= 2000:
        user.membership_tier = 'silver'
    else:
        user.membership_tier = 'bronze'
    
    db.session.commit()
    
    return jsonify({
        'message': 'Booking created successfully',
        'booking': booking.to_dict(),
        'e_ticket': generate_e_ticket()
    }), 201


@bookings_bp.route('/guest-create', methods=['POST'])
def guest_create_booking():
    """Create booking as demo user without login (for quick testing)."""
    demo_user = User.query.filter_by(email='demo@example.com').first()
    if not demo_user:
        return jsonify({'error': 'Demo account not available'}), 503

    data = request.get_json() or {}
    flight_id = data.get('flight_id')
    passengers = data.get('passengers', [])
    travel_class = data.get('travel_class', 'economy')
    payment_method = data.get('payment_method', 'card')

    if not flight_id:
        return jsonify({'error': 'Flight ID is required'}), 400
    if not passengers:
        return jsonify({'error': 'At least one passenger is required'}), 400

    flight = Flight.query.get(flight_id)
    if not flight:
        return jsonify({'error': 'Flight not found'}), 404

    total_price = flight.get_price(travel_class) * len(passengers)
    if data.get('travel_insurance'):
        total_price += len(passengers) * 25

    booking = Booking(
        booking_reference=generate_booking_reference(),
        user_id=demo_user.id,
        flight_id=flight_id,
        trip_type=data.get('trip_type', 'one-way'),
        travel_class=travel_class,
        passengers=json.dumps(passengers),
        seat_selections=json.dumps(data.get('seat_selections', {})),
        meal_preferences=json.dumps(data.get('meal_preferences', {})),
        special_requests=data.get('special_requests'),
        travel_insurance=data.get('travel_insurance', False),
        total_price=round(total_price, 2),
        payment_status='paid',
        payment_method=payment_method,
        points_used=0,
        points_earned=calculate_loyalty_points(total_price)
    )
    db.session.add(booking)
    demo_user.loyalty_points += booking.points_earned
    db.session.commit()

    return jsonify({
        'message': 'Booking created successfully',
        'booking': booking.to_dict(),
        'e_ticket': generate_e_ticket()
    }), 201


@bookings_bp.route('', methods=['GET'])
@jwt_required()
def get_bookings():
    """Get all bookings for current user"""
    user_id = parse_user_id(get_jwt_identity())
    
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    query = Booking.query.filter_by(user_id=user_id)
    
    if status:
        query = query.filter_by(status=status)
    
    bookings = query.order_by(Booking.booking_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'bookings': [b.to_dict() for b in bookings.items],
        'total': bookings.total,
        'pages': bookings.pages,
        'current_page': page
    }), 200

@bookings_bp.route('/<booking_reference>', methods=['GET'])
@jwt_required()
def get_booking(booking_reference):
    """Get booking by reference"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    return jsonify({'booking': booking.to_dict()}), 200

@bookings_bp.route('/<booking_reference>', methods=['PUT'])
@jwt_required()
def update_booking(booking_reference):
    """Update booking details"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    if booking.status == 'cancelled':
        return jsonify({'error': 'Cannot modify cancelled booking'}), 400
    
    data = request.get_json()
    
    # Update allowed fields
    if 'meal_preferences' in data:
        booking.meal_preferences = json.dumps(data['meal_preferences'])
    if 'special_requests' in data:
        booking.special_requests = data['special_requests']
    if 'seat_selections' in data:
        booking.seat_selections = json.dumps(data['seat_selections'])
    
    db.session.commit()
    
    return jsonify({
        'message': 'Booking updated successfully',
        'booking': booking.to_dict()
    }), 200

@bookings_bp.route('/<booking_reference>/cancel', methods=['POST'])
@jwt_required()
def cancel_booking(booking_reference):
    """Cancel a booking"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    if booking.status == 'cancelled':
        return jsonify({'error': 'Booking already cancelled'}), 400
    
    # Check cancellation policy
    flight_departure = booking.flight.departure_time
    hours_until_departure = (flight_departure - datetime.utcnow()).total_seconds() / 3600
    
    if hours_until_departure < 24:
        return jsonify({'error': 'Cannot cancel within 24 hours of departure'}), 400
    
    # Calculate refund
    refund_amount = booking.total_price
    if hours_until_departure < 72:
        refund_amount *= 0.75  # 25% cancellation fee
    elif hours_until_departure < 168:  # 7 days
        refund_amount *= 0.9  # 10% cancellation fee
    
    # Process cancellation
    booking.status = 'cancelled'
    booking.cancellation_reason = request.get_json().get('reason', 'User requested')
    booking.payment_status = 'refunded'
    
    # Refund loyalty points
    user = User.query.get(user_id)
    user.loyalty_points -= booking.points_earned
    user.loyalty_points += booking.points_used
    
    db.session.commit()
    
    return jsonify({
        'message': 'Booking cancelled successfully',
        'refund_amount': round(refund_amount, 2),
        'refund_status': 'processing'
    }), 200

@bookings_bp.route('/<booking_reference>/reschedule', methods=['POST'])
@jwt_required()
def reschedule_booking(booking_reference):
    """Reschedule a booking"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    if booking.status == 'cancelled':
        return jsonify({'error': 'Cannot reschedule cancelled booking'}), 400
    
    data = request.get_json()
    new_flight_id = data.get('new_flight_id')
    
    if not new_flight_id:
        return jsonify({'error': 'New flight ID is required'}), 400
    
    new_flight = Flight.query.get(new_flight_id)
    if not new_flight:
        return jsonify({'error': 'New flight not found'}), 404
    
    # Calculate fare difference
    old_price = booking.flight.get_price(booking.travel_class)
    new_price = new_flight.get_price(booking.travel_class)
    fare_difference = (new_price - old_price) * len(json.loads(booking.passengers))
    
    # Reschedule fee
    reschedule_fee = 50 if fare_difference > 0 else 0
    
    total_charge = fare_difference + reschedule_fee
    
    # Update booking
    old_flight_id = booking.flight_id
    booking.flight_id = new_flight_id
    booking.total_price += total_charge
    
    db.session.commit()
    
    return jsonify({
        'message': 'Booking rescheduled successfully',
        'booking': booking.to_dict(),
        'old_flight_id': old_flight_id,
        'new_flight_id': new_flight_id,
        'fare_difference': round(fare_difference, 2),
        'reschedule_fee': reschedule_fee,
        'total_charge': round(total_charge, 2)
    }), 200

@bookings_bp.route('/<booking_reference>/ticket', methods=['GET'])
@jwt_required()
def get_ticket(booking_reference):
    """Get e-ticket for booking"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    # Generate ticket data
    ticket = {
        'e_ticket_number': generate_e_ticket(),
        'booking_reference': booking.booking_reference,
        'passengers': json.loads(booking.passengers),
        'flight': booking.flight.to_dict(booking.travel_class),
        'return_flight': booking.return_flight.to_dict(booking.travel_class) if booking.return_flight else None,
        'travel_class': booking.travel_class,
        'seat_selections': json.loads(booking.seat_selections) if booking.seat_selections else {},
        'meal_preferences': json.loads(booking.meal_preferences) if booking.meal_preferences else {},
        'special_requests': booking.special_requests,
        'travel_insurance': booking.travel_insurance,
        'total_price': booking.total_price,
        'booking_date': booking.booking_date.isoformat(),
        'status': booking.status
    }
    
    return jsonify({'ticket': ticket}), 200

@bookings_bp.route('/<booking_reference>/pdf', methods=['GET'])
@jwt_required()
def generate_pdf_itinerary(booking_reference):
    """Generate PDF itinerary"""
    user_id = parse_user_id(get_jwt_identity())
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    # In production, generate actual PDF
    # For demo, return ticket data
    return jsonify({
        'message': 'PDF generation would happen here',
        'download_url': f'/api/bookings/{booking_reference}/download-pdf',
        'booking': booking.to_dict()
    }), 200

@bookings_bp.route('/check-in', methods=['POST'])
@jwt_required()
def web_check_in():
    """Web check-in for flight"""
    user_id = parse_user_id(get_jwt_identity())
    
    data = request.get_json()
    booking_reference = data.get('booking_reference')
    passengers = data.get('passengers', [])
    
    booking = Booking.query.filter_by(
        booking_reference=booking_reference.upper(),
        user_id=user_id
    ).first()
    
    if not booking:
        return jsonify({'error': 'Booking not found'}), 404
    
    # Check if within check-in window (24-2 hours before departure)
    flight_departure = booking.flight.departure_time
    hours_until_departure = (flight_departure - datetime.utcnow()).total_seconds() / 3600
    
    if hours_until_departure > 24:
        return jsonify({'error': 'Check-in opens 24 hours before departure'}), 400
    
    if hours_until_departure < 2:
        return jsonify({'error': 'Check-in closed 2 hours before departure'}), 400
    
    # Generate boarding pass
    boarding_passes = []
    for i, passenger in enumerate(json.loads(booking.passengers)):
        boarding_passes.append({
            'passenger_name': f"{passenger.get('first_name', '')} {passenger.get('last_name', '')}",
            'seat': list(json.loads(booking.seat_selections or '{}').values())[i] if booking.seat_selections else f"{random.randint(1, 30)}{random.choice('ABCDEF')}",
            'boarding_group': random.choice(['A', 'B', 'C', 'D']),
            'gate': f"{random.choice('ABCDE')}{random.randint(1, 30)}",
            'terminal': random.randint(1, 4),
            'boarding_time': (flight_departure - timedelta(minutes=30)).strftime('%H:%M'),
            'barcode': f"BP{booking.booking_reference}{i+1}"
        })
    
    return jsonify({
        'message': 'Check-in successful',
        'boarding_passes': boarding_passes
    }), 200

@bookings_bp.route('/passenger-details', methods=['POST'])
@jwt_required()
def save_passenger_details():
    """Save passenger details for future bookings"""
    user_id = parse_user_id(get_jwt_identity())
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    # In production, store these in a separate passenger_details table
    return jsonify({
        'message': 'Passenger details saved successfully'
    }), 200

@bookings_bp.route('/history', methods=['GET'])
@jwt_required()
def get_booking_history():
    """Get booking history with statistics"""
    user_id = parse_user_id(get_jwt_identity())
    
    bookings = Booking.query.filter_by(user_id=user_id).all()
    
    # Calculate statistics
    total_bookings = len(bookings)
    completed_trips = len([b for b in bookings if b.status == 'completed'])
    cancelled_trips = len([b for b in bookings if b.status == 'cancelled'])
    total_spent = sum(b.total_price for b in bookings if b.payment_status == 'paid')
    
    # Most visited destinations
    destinations = {}
    for booking in bookings:
        dest = booking.flight.destination_code
        destinations[dest] = destinations.get(dest, 0) + 1
    
    top_destinations = sorted(destinations.items(), key=lambda x: x[1], reverse=True)[:5]
    
    return jsonify({
        'statistics': {
            'total_bookings': total_bookings,
            'completed_trips': completed_trips,
            'cancelled_trips': cancelled_trips,
            'total_spent': round(total_spent, 2),
            'loyalty_points_earned': sum(b.points_earned for b in bookings)
        },
        'top_destinations': top_destinations,
        'recent_bookings': [b.to_dict() for b in bookings[:5]]
    }), 200

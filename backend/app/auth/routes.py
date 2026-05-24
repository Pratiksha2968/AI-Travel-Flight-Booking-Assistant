"""
Authentication Routes
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, 
    create_refresh_token, 
    jwt_required, 
    get_jwt_identity
)
from app.models.models import db, User
from app.utils.jwt_helpers import user_identity, parse_user_id
import re
import random
import string

auth_bp = Blueprint('auth', __name__)

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def generate_reset_token():
    """Generate password reset token"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=32))

@auth_bp.route('/signup', methods=['POST'])
def signup():
    """
    User Registration
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            email:
              type: string
            password:
              type: string
            first_name:
              type: string
            last_name:
              type: string
            phone:
              type: string
    responses:
      201:
        description: User created successfully
      400:
        description: Invalid input
      409:
        description: Email already exists
    """
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400
    
    email = data['email'].lower().strip()
    password = data['password']
    first_name = data['first_name'].strip()
    last_name = data['last_name'].strip()
    phone = data.get('phone', '').strip()
    
    # Validate email
    if not validate_email(email):
        return jsonify({'error': 'Invalid email format'}), 400
    
    # Validate password strength
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    
    # Check if user exists
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409
    
    # Create user
    user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        phone=phone
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    # Generate tokens
    access_token = create_access_token(identity=user_identity(user))
    refresh_token = create_refresh_token(identity=user_identity(user))
    
    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict(),
        'access_token': access_token,
        'refresh_token': refresh_token
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    User Login
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            email:
              type: string
            password:
              type: string
    responses:
      200:
        description: Login successful
      401:
        description: Invalid credentials
    """
    data = request.get_json()
    
    email = data.get('email', '').lower().strip()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400
    
    user = User.query.filter_by(email=email).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account is deactivated'}), 403
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Generate tokens
    access_token = create_access_token(identity=user_identity(user))
    refresh_token = create_refresh_token(identity=user_identity(user))
    
    return jsonify({
        'message': 'Login successful',
        'user': user.to_dict(),
        'access_token': access_token,
        'refresh_token': refresh_token
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    user_id = parse_user_id(get_jwt_identity())
    user = User.query.get(user_id)
    
    if not user or not user.is_active:
        return jsonify({'error': 'User not found or inactive'}), 401
    
    access_token = create_access_token(identity=user_identity(user))
    
    return jsonify({
        'access_token': access_token
    }), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user profile"""
    user = User.query.get(parse_user_id(get_jwt_identity()))
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({'user': user.to_dict()}), 200

@auth_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    user = User.query.get(parse_user_id(get_jwt_identity()))
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    # Update allowed fields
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

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    if not current_password or not new_password:
        return jsonify({'error': 'Current and new password are required'}), 400
    
    if not user.check_password(current_password):
        return jsonify({'error': 'Current password is incorrect'}), 401
    
    if len(new_password) < 8:
        return jsonify({'error': 'New password must be at least 8 characters'}), 400
    
    user.set_password(new_password)
    db.session.commit()
    
    return jsonify({'message': 'Password changed successfully'}), 200

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Request password reset"""
    data = request.get_json()
    email = data.get('email', '').lower().strip()
    
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    user = User.query.filter_by(email=email).first()
    
    # Always return success to prevent email enumeration
    if user:
        # In production, send email with reset link
        reset_token = generate_reset_token()
        # Store token in cache/database with expiry
        # For demo, we just return success
    
    return jsonify({
        'message': 'If the email exists, a password reset link has been sent'
    }), 200

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Reset password with token"""
    data = request.get_json()
    
    token = data.get('token')
    new_password = data.get('new_password')
    
    if not token or not new_password:
        return jsonify({'error': 'Token and new password are required'}), 400
    
    if len(new_password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    
    # In production, verify token from cache/database
    # For demo, we accept any token
    
    return jsonify({'message': 'Password reset successful'}), 200

@auth_bp.route('/social/google', methods=['POST'])
def google_login():
    """Google OAuth login (stub implementation)"""
    data = request.get_json()
    google_token = data.get('token')
    
    if not google_token:
        return jsonify({'error': 'Google token is required'}), 400
    
    # In production, verify Google token
    # For demo, we create a mock user
    
    email = f"google_user_{random.randint(1000, 9999)}@gmail.com"
    
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(
            email=email,
            first_name="Google",
            last_name="User",
            google_id=f"google_{random.randint(10000, 99999)}"
        )
        user.set_password(''.join(random.choices(string.ascii_letters + string.digits, k=16)))
        db.session.add(user)
        db.session.commit()
    
    access_token = create_access_token(identity=user_identity(user))
    refresh_token = create_refresh_token(identity=user_identity(user))
    
    return jsonify({
        'message': 'Google login successful',
        'user': user.to_dict(),
        'access_token': access_token,
        'refresh_token': refresh_token
    }), 200

@auth_bp.route('/social/apple', methods=['POST'])
def apple_login():
    """Apple OAuth login (stub implementation)"""
    data = request.get_json()
    apple_token = data.get('token')
    
    if not apple_token:
        return jsonify({'error': 'Apple token is required'}), 400
    
    # In production, verify Apple token
    # For demo, we create a mock user
    
    email = f"apple_user_{random.randint(1000, 9999)}@icloud.com"
    
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(
            email=email,
            first_name="Apple",
            last_name="User",
            apple_id=f"apple_{random.randint(10000, 99999)}"
        )
        user.set_password(''.join(random.choices(string.ascii_letters + string.digits, k=16)))
        db.session.add(user)
        db.session.commit()
    
    access_token = create_access_token(identity=user_identity(user))
    refresh_token = create_refresh_token(identity=user_identity(user))
    
    return jsonify({
        'message': 'Apple login successful',
        'user': user.to_dict(),
        'access_token': access_token,
        'refresh_token': refresh_token
    }), 200

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (client should discard tokens)"""
    return jsonify({'message': 'Logged out successfully'}), 200

@auth_bp.route('/delete-account', methods=['DELETE'])
@jwt_required()
def delete_account():
    """Delete user account"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Soft delete
    user.is_active = False
    user.email = f"deleted_{user.id}_{user.email}"
    db.session.commit()
    
    return jsonify({'message': 'Account deleted successfully'}), 200

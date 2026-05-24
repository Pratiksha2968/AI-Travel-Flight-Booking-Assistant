"""
AI Travel Flight Booking Assistant - Flask Application Factory
"""
import os
import logging
from datetime import datetime
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flasgger import Swagger

# Initialize extensions
db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()
swagger = Swagger()

def create_app(config_name='default'):
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-2024')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-2024')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///travel_booking.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 86400))
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 2592000))
    
    # Swagger configuration
    app.config['SWAGGER'] = {
        'title': 'AI Travel Booking API',
        'uiversion': 3,
        'openapi': '3.0.0',
        'description': 'AI-powered flight booking assistant with ML recommendations',
        'version': '1.0.0'
    }
    
    # Initialize extensions with app
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    swagger.init_app(app)
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Register blueprints
    from app.auth.routes import auth_bp
    from app.routes.flights import flights_bp
    from app.routes.bookings import bookings_bp
    from app.routes.chatbot import chatbot_bp
    from app.routes.users import users_bp
    from app.routes.recommendations import recommendations_bp
    from app.routes.hotels import hotels_bp
    from app.routes.cars import cars_bp
    from app.routes.misc import misc_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(flights_bp, url_prefix='/api/flights')
    app.register_blueprint(bookings_bp, url_prefix='/api/bookings')
    app.register_blueprint(chatbot_bp, url_prefix='/api/chatbot')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(recommendations_bp, url_prefix='/api/recommendations')
    app.register_blueprint(hotels_bp, url_prefix='/api/hotels')
    app.register_blueprint(cars_bp, url_prefix='/api/cars')
    app.register_blueprint(misc_bp, url_prefix='/api/misc')
    
    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request', 'message': str(error)}), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Unauthorized', 'message': 'Authentication required'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Forbidden', 'message': 'Access denied'}), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found', 'message': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error', 'message': 'An unexpected error occurred'}), 500
    
    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0.0'
        })
    
    # Serve frontend (avoids file:// CORS issues)
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend'))
    
    @app.route('/')
    def serve_index():
        return send_from_directory(frontend_dir, 'index.html')
    
    @app.route('/css/<path:filename>')
    def serve_css(filename):
        response = send_from_directory(os.path.join(frontend_dir, 'css'), filename)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return response
    
    @app.route('/js/<path:filename>')
    def serve_js(filename):
        response = send_from_directory(os.path.join(frontend_dir, 'js'), filename)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return response
    
    # Create database tables
    with app.app_context():
        db.create_all()
        # Initialize sample data
        from app.utils.seed_data import initialize_data
        initialize_data()
    
    return app

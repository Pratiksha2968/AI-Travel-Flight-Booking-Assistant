#!/usr/bin/env python3
"""
AI Travel Flight Booking Assistant - Main Entry Point
Run this file to start the Flask application
"""
import os
from app import create_app

# Create application instance
app = create_app()

if __name__ == '__main__':
    # Get configuration from environment
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5001))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    print(f"""
    ╔════════════════════════════════════════════════════════════╗
    ║        AI Travel Flight Booking Assistant v1.0.0           ║
    ╠════════════════════════════════════════════════════════════╣
    ║  Server running at: http://{host}:{port}
    ║  API Documentation: http://{host}:{port}/apidocs
    ║  Health Check: http://{host}:{port}/api/health
    ╚════════════════════════════════════════════════════════════╝
    """)
    
    app.run(host=host, port=port, debug=debug)

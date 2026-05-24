"""
Database Seed Data - Initialize sample data
"""
from datetime import datetime, timedelta
import random
import json
from flask import current_app


def initialize_data():
    """Initialize database with sample data"""
    from app.models.models import (
        db, User, Airport, Airline, Flight, Hotel, CarRental, 
        TravelAdvisory, Booking, SearchHistory
    )
    
    # Check if data already exists
    if Airport.query.first() is not None:
        from app.models.models import CarRental, Flight, Airline, Airport
        ensure_extra_cars(db, CarRental)
        ensure_flight_routes(db, Flight, Airline, Airport)
        return
    
    print("Initializing sample data...")
    
    # Create sample users
    create_users(db, User)
    
    # Create airports
    create_airports(db, Airport)
    
    # Create airlines
    create_airlines(db, Airline)
    
    # Create flights
    create_flights(db, Flight, Airline, Airport)
    
    # Create hotels
    create_hotels(db, Hotel)
    
    # Create car rentals
    create_cars(db, CarRental)
    
    # Create travel advisories
    create_advisories(db, TravelAdvisory)
    
    print("Sample data initialization complete!")


def create_users(db, UserModel):
    """Create sample users"""
    users = [
        {
            'email': 'demo@example.com',
            'password': 'demo123',
            'first_name': 'Demo',
            'last_name': 'User',
            'phone': '+1-555-0100',
            'preferred_airline': 'AI',
            'preferred_class': 'economy',
            'home_airport': 'DEL',
            'loyalty_points': 2500
        },
        {
            'email': 'john@example.com',
            'password': 'john123',
            'first_name': 'John',
            'last_name': 'Smith',
            'phone': '+1-555-0101',
            'preferred_airline': 'BA',
            'preferred_class': 'business',
            'home_airport': 'JFK',
            'loyalty_points': 5500
        },
        {
            'email': 'jane@example.com',
            'password': 'jane123',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'phone': '+1-555-0102',
            'preferred_airline': 'SQ',
            'preferred_class': 'economy',
            'home_airport': 'SIN',
            'loyalty_points': 1200
        }
    ]
    
    for user_data in users:
        user = UserModel(
            email=user_data['email'],
            first_name=user_data['first_name'],
            last_name=user_data['last_name'],
            phone=user_data['phone'],
            preferred_airline=user_data.get('preferred_airline'),
            preferred_class=user_data.get('preferred_class', 'economy'),
            home_airport=user_data.get('home_airport'),
            loyalty_points=user_data.get('loyalty_points', 0),
            is_verified=True
        )
        user.set_password(user_data['password'])
        db.session.add(user)
    
    db.session.commit()


def create_airports(db, AirportModel):
    """Create sample airports"""
    airports = [
        {'code': 'DEL', 'name': 'Indira Gandhi International Airport', 'city': 'Delhi', 'country': 'India', 'lat': 28.5562, 'lng': 77.1000, 'timezone': 'Asia/Kolkata', 'terminals': 3},
        {'code': 'BOM', 'name': 'Chhatrapati Shivaji Maharaj International Airport', 'city': 'Mumbai', 'country': 'India', 'lat': 19.0896, 'lng': 72.8656, 'timezone': 'Asia/Kolkata', 'terminals': 2},
        {'code': 'BLR', 'name': 'Kempegowda International Airport', 'city': 'Bangalore', 'country': 'India', 'lat': 13.1986, 'lng': 77.7066, 'timezone': 'Asia/Kolkata', 'terminals': 2},
        {'code': 'MAA', 'name': 'Chennai International Airport', 'city': 'Chennai', 'country': 'India', 'lat': 12.9941, 'lng': 80.1709, 'timezone': 'Asia/Kolkata', 'terminals': 2},
        {'code': 'CCU', 'name': 'Netaji Subhas Chandra Bose International Airport', 'city': 'Kolkata', 'country': 'India', 'lat': 22.6547, 'lng': 88.4467, 'timezone': 'Asia/Kolkata', 'terminals': 2},
        {'code': 'JFK', 'name': 'John F. Kennedy International Airport', 'city': 'New York', 'country': 'United States', 'lat': 40.6413, 'lng': -73.7781, 'timezone': 'America/New_York', 'terminals': 6},
        {'code': 'LAX', 'name': 'Los Angeles International Airport', 'city': 'Los Angeles', 'country': 'United States', 'lat': 33.9425, 'lng': -118.4081, 'timezone': 'America/Los_Angeles', 'terminals': 9},
        {'code': 'SFO', 'name': 'San Francisco International Airport', 'city': 'San Francisco', 'country': 'United States', 'lat': 37.6213, 'lng': -122.3790, 'timezone': 'America/Los_Angeles', 'terminals': 4},
        {'code': 'ORD', 'name': "O'Hare International Airport", 'city': 'Chicago', 'country': 'United States', 'lat': 41.9742, 'lng': -87.9073, 'timezone': 'America/Chicago', 'terminals': 4},
        {'code': 'SEA', 'name': 'Seattle-Tacoma International Airport', 'city': 'Seattle', 'country': 'United States', 'lat': 47.4502, 'lng': -122.3088, 'timezone': 'America/Los_Angeles', 'terminals': 1},
        {'code': 'BOS', 'name': 'Logan International Airport', 'city': 'Boston', 'country': 'United States', 'lat': 42.3656, 'lng': -71.0096, 'timezone': 'America/New_York', 'terminals': 4},
        {'code': 'MIA', 'name': 'Miami International Airport', 'city': 'Miami', 'country': 'United States', 'lat': 25.7959, 'lng': -80.2870, 'timezone': 'America/New_York', 'terminals': 3},
        {'code': 'LHR', 'name': 'London Heathrow Airport', 'city': 'London', 'country': 'United Kingdom', 'lat': 51.4700, 'lng': -0.4543, 'timezone': 'Europe/London', 'terminals': 4},
        {'code': 'CDG', 'name': 'Charles de Gaulle Airport', 'city': 'Paris', 'country': 'France', 'lat': 49.0097, 'lng': 2.5479, 'timezone': 'Europe/Paris', 'terminals': 3},
        {'code': 'FRA', 'name': 'Frankfurt Airport', 'city': 'Frankfurt', 'country': 'Germany', 'lat': 50.0379, 'lng': 8.5622, 'timezone': 'Europe/Berlin', 'terminals': 2},
        {'code': 'AMS', 'name': 'Amsterdam Airport Schiphol', 'city': 'Amsterdam', 'country': 'Netherlands', 'lat': 52.3105, 'lng': 4.7683, 'timezone': 'Europe/Amsterdam', 'terminals': 1},
        {'code': 'DXB', 'name': 'Dubai International Airport', 'city': 'Dubai', 'country': 'United Arab Emirates', 'lat': 25.2532, 'lng': 55.3657, 'timezone': 'Asia/Dubai', 'terminals': 3},
        {'code': 'AUH', 'name': 'Abu Dhabi International Airport', 'city': 'Abu Dhabi', 'country': 'United Arab Emirates', 'lat': 24.4330, 'lng': 54.6511, 'timezone': 'Asia/Dubai', 'terminals': 3},
        {'code': 'SIN', 'name': 'Singapore Changi Airport', 'city': 'Singapore', 'country': 'Singapore', 'lat': 1.3644, 'lng': 103.9915, 'timezone': 'Asia/Singapore', 'terminals': 4},
        {'code': 'HKG', 'name': 'Hong Kong International Airport', 'city': 'Hong Kong', 'country': 'Hong Kong', 'lat': 22.3080, 'lng': 113.9185, 'timezone': 'Asia/Hong_Kong', 'terminals': 2},
        {'code': 'NRT', 'name': 'Narita International Airport', 'city': 'Tokyo', 'country': 'Japan', 'lat': 35.7720, 'lng': 140.3929, 'timezone': 'Asia/Tokyo', 'terminals': 3},
        {'code': 'BKK', 'name': 'Suvarnabhumi Airport', 'city': 'Bangkok', 'country': 'Thailand', 'lat': 13.6900, 'lng': 100.7501, 'timezone': 'Asia/Bangkok', 'terminals': 1},
        {'code': 'KUL', 'name': 'Kuala Lumpur International Airport', 'city': 'Kuala Lumpur', 'country': 'Malaysia', 'lat': 2.7456, 'lng': 101.7072, 'timezone': 'Asia/Kuala_Lumpur', 'terminals': 2},
        {'code': 'SYD', 'name': 'Sydney Kingsford Smith Airport', 'city': 'Sydney', 'country': 'Australia', 'lat': -33.9399, 'lng': 151.1753, 'timezone': 'Australia/Sydney', 'terminals': 3},
        {'code': 'ICN', 'name': 'Incheon International Airport', 'city': 'Seoul', 'country': 'South Korea', 'lat': 37.4602, 'lng': 126.4407, 'timezone': 'Asia/Seoul', 'terminals': 2},
    ]
    
    for ap in airports:
        airport = AirportModel(
            code=ap['code'],
            name=ap['name'],
            city=ap['city'],
            country=ap['country'],
            latitude=ap['lat'],
            longitude=ap['lng'],
            timezone=ap['timezone'],
            terminals=ap['terminals'],
            is_international=True
        )
        db.session.add(airport)
    
    db.session.commit()


def create_airlines(db, AirlineModel):
    """Create sample airlines"""
    airlines = [
        {'code': 'AI', 'name': 'Air India', 'country': 'India', 'rating': 3.5, 'on_time': 78, 'baggage': 82, 'alliance': 'Star Alliance'},
        {'code': '6E', 'name': 'IndiGo', 'country': 'India', 'rating': 3.8, 'on_time': 85, 'baggage': 88, 'alliance': None},
        {'code': 'UK', 'name': 'Vistara', 'country': 'India', 'rating': 4.0, 'on_time': 88, 'baggage': 90, 'alliance': None},
        {'code': 'AA', 'name': 'American Airlines', 'country': 'United States', 'rating': 3.6, 'on_time': 80, 'baggage': 84, 'alliance': 'Oneworld'},
        {'code': 'UA', 'name': 'United Airlines', 'country': 'United States', 'rating': 3.5, 'on_time': 78, 'baggage': 82, 'alliance': 'Star Alliance'},
        {'code': 'DL', 'name': 'Delta Air Lines', 'country': 'United States', 'rating': 3.8, 'on_time': 82, 'baggage': 86, 'alliance': 'SkyTeam'},
        {'code': 'BA', 'name': 'British Airways', 'country': 'United Kingdom', 'rating': 3.7, 'on_time': 79, 'baggage': 85, 'alliance': 'Oneworld'},
        {'code': 'LH', 'name': 'Lufthansa', 'country': 'Germany', 'rating': 3.8, 'on_time': 83, 'baggage': 88, 'alliance': 'Star Alliance'},
        {'code': 'AF', 'name': 'Air France', 'country': 'France', 'rating': 3.6, 'on_time': 80, 'baggage': 85, 'alliance': 'SkyTeam'},
        {'code': 'EK', 'name': 'Emirates', 'country': 'United Arab Emirates', 'rating': 4.2, 'on_time': 88, 'baggage': 92, 'alliance': None},
        {'code': 'QR', 'name': 'Qatar Airways', 'country': 'Qatar', 'rating': 4.3, 'on_time': 89, 'baggage': 93, 'alliance': 'Oneworld'},
        {'code': 'SQ', 'name': 'Singapore Airlines', 'country': 'Singapore', 'rating': 4.5, 'on_time': 92, 'baggage': 95, 'alliance': 'Star Alliance'},
        {'code': 'CX', 'name': 'Cathay Pacific', 'country': 'Hong Kong', 'rating': 4.1, 'on_time': 86, 'baggage': 90, 'alliance': 'Oneworld'},
        {'code': 'JL', 'name': 'Japan Airlines', 'country': 'Japan', 'rating': 4.2, 'on_time': 90, 'baggage': 94, 'alliance': 'Oneworld'},
        {'code': 'QF', 'name': 'Qantas', 'country': 'Australia', 'rating': 4.0, 'on_time': 87, 'baggage': 91, 'alliance': 'Oneworld'},
        {'code': 'TG', 'name': 'Thai Airways', 'country': 'Thailand', 'rating': 3.7, 'on_time': 80, 'baggage': 85, 'alliance': 'Star Alliance'},
        {'code': 'MH', 'name': 'Malaysia Airlines', 'country': 'Malaysia', 'rating': 3.6, 'on_time': 78, 'baggage': 84, 'alliance': 'Oneworld'},
        {'code': 'KE', 'name': 'Korean Air', 'country': 'South Korea', 'rating': 3.9, 'on_time': 85, 'baggage': 89, 'alliance': 'SkyTeam'},
    ]
    
    for al in airlines:
        airline = AirlineModel(
            code=al['code'],
            name=al['name'],
            country=al['country'],
            rating=al['rating'],
            on_time_performance=al['on_time'],
            baggage_handling=al['baggage'],
            service_quality=al['rating'],
            alliance=al['alliance'],
            wifi_available=al['rating'] >= 4.0,
            meals_included=True,
            entertainment=True,
            logo_url=f"/images/airlines/{al['code']}.png"
        )
        db.session.add(airline)
    
    db.session.commit()


def _build_route_list(airport_codes):
    """Build routes between all major hubs (bidirectional)."""
    hubs = [c for c in airport_codes if c in {
        'DEL', 'BOM', 'BLR', 'MAA', 'CCU', 'JFK', 'LAX', 'SFO', 'ORD', 'SEA', 'BOS', 'MIA',
        'LHR', 'CDG', 'FRA', 'AMS', 'DXB', 'SIN', 'SYD', 'HKG', 'BKK', 'NRT', 'YYZ', 'YVR'
    }]
    if len(hubs) < 2:
        hubs = airport_codes[:20]
    
    routes = []
    base_routes = [
        ('DEL', 'JFK', 930, 850, 2500, 5000), ('DEL', 'LHR', 570, 600, 1800, 3600),
        ('DEL', 'DXB', 210, 250, 750, 1500), ('DEL', 'SIN', 330, 350, 1050, 2100),
        ('BOM', 'JFK', 960, 820, 2460, 4920), ('BOM', 'LHR', 540, 580, 1740, 3480),
        ('JFK', 'LHR', 420, 450, 1350, 2700), ('JFK', 'LAX', 360, 320, 960, 1920),
        ('LAX', 'SYD', 900, 750, 2250, 4500), ('LHR', 'DXB', 420, 400, 1200, 2400),
        ('SIN', 'SYD', 480, 450, 1350, 2700), ('DXB', 'SYD', 840, 650, 1950, 3900),
    ]
    routes.extend(base_routes)
    
    for i, origin in enumerate(hubs):
        for dest in hubs[i + 1:]:
            if origin == dest:
                continue
            duration = random.randint(90, 900)
            econ = random.randint(150, 1200)
            routes.append((origin, dest, duration, econ, int(econ * 2.5), int(econ * 5)))
            routes.append((dest, origin, duration, econ, int(econ * 2.5), int(econ * 5)))
    return routes


def ensure_flight_routes(db, FlightModel, AirlineModel, AirportModel):
    """Add flights for hub pairs that have no upcoming flights."""
    airlines = AirlineModel.query.all()
    if not airlines:
        return
    airport_codes = [a.code for a in AirportModel.query.all()]
    routes = _build_route_list(airport_codes)
    added = 0
    for origin, dest, duration, econ, bus, first in routes:
        if origin not in airport_codes or dest not in airport_codes:
            continue
        existing = FlightModel.query.filter(
            FlightModel.origin_code == origin,
            FlightModel.destination_code == dest,
            FlightModel.departure_time >= datetime.utcnow(),
            FlightModel.status != 'cancelled'
        ).first()
        if existing:
            continue
        _add_flight(db, FlightModel, random.choice(airlines), origin, dest, duration, econ, bus, first)
        added += 1
        if added >= 200:
            break
    if added:
        db.session.commit()
        print(f"Added {added} flights for new routes")


def _add_flight(db, FlightModel, airline, origin, dest, duration, econ, bus, first):
    base_date = datetime.utcnow() + timedelta(days=random.randint(1, 60))
    dep_hour = random.randint(6, 22)
    departure = base_date.replace(hour=dep_hour, minute=random.choice([0, 30]), second=0, microsecond=0)
    arrival = departure + timedelta(minutes=duration)
    price_factor = random.uniform(0.85, 1.25)
    flight = FlightModel(
        flight_number=f"{airline.code}{random.randint(100, 9999)}",
        airline_code=airline.code,
        origin_code=origin,
        destination_code=dest,
        departure_time=departure,
        arrival_time=arrival,
        duration_minutes=duration,
        stops=random.choices([0, 1], weights=[70, 30])[0],
        base_price_economy=round(econ * price_factor, 2),
        base_price_business=round(bus * price_factor, 2),
        base_price_first=round(first * price_factor, 2),
        total_seats_economy=200,
        available_seats_economy=random.randint(40, 180),
        total_seats_business=30,
        available_seats_business=random.randint(5, 25),
        total_seats_first=12,
        available_seats_first=random.randint(2, 10),
        aircraft_type='Airbus A320neo',
        status='scheduled',
        demand_factor=random.uniform(0.8, 1.2)
    )
    db.session.add(flight)


def create_flights(db, FlightModel, AirlineModel, AirportModel):
    """Create sample flights"""
    airlines = AirlineModel.query.all()
    airports = AirportModel.query.all()
    airport_codes = [a.code for a in airports]
    
    routes = _build_route_list(airport_codes)
    
    aircraft_types = ['Boeing 777-300ER', 'Boeing 787-9 Dreamliner', 'Airbus A350-900', 'Airbus A380-800', 'Airbus A320neo']
    
    flights_created = 0
    for _ in range(3):
        for route in routes:
            origin, dest, duration, econ, bus, first = route
            if origin not in airport_codes or dest not in airport_codes:
                continue
            airline = random.choice(airlines)
            for _ in range(2):
                base_date = datetime.utcnow() + timedelta(days=random.randint(1, 90))
                dep_hour = random.randint(0, 23)
                dep_minute = random.choice([0, 15, 30, 45])
                departure = base_date.replace(hour=dep_hour, minute=dep_minute, second=0, microsecond=0)
                arrival = departure + timedelta(minutes=duration)
                stops = random.choices([0, 1, 2], weights=[60, 30, 10])[0]
                price_factor = random.uniform(0.85, 1.25)
                flight = FlightModel(
                    flight_number=f"{airline.code}{random.randint(100, 9999)}",
                    airline_code=airline.code,
                    origin_code=origin,
                    destination_code=dest,
                    departure_time=departure,
                    arrival_time=arrival,
                    duration_minutes=duration,
                    stops=stops,
                    base_price_economy=round(econ * price_factor, 2),
                    base_price_business=round(bus * price_factor, 2),
                    base_price_first=round(first * price_factor, 2),
                    total_seats_economy=random.randint(150, 250),
                    available_seats_economy=random.randint(50, 200),
                    total_seats_business=30,
                    available_seats_business=random.randint(10, 25),
                    total_seats_first=12,
                    available_seats_first=random.randint(3, 10),
                    aircraft_type=random.choice(aircraft_types),
                    status='scheduled',
                    demand_factor=random.uniform(0.8, 1.3)
                )
                db.session.add(flight)
                flights_created += 1
            if flights_created >= 8000:
                break
        if flights_created >= 8000:
            break
    
    db.session.commit()
    print(f"Created {flights_created} flights")


def create_hotels(db, HotelModel):
    """Create sample hotels"""
    hotels_data = [
        {'name': 'Grand Hyatt', 'city': 'New York', 'country': 'United States', 'stars': 5, 'rating': 4.5, 'price': 350},
        {'name': 'The Plaza', 'city': 'New York', 'country': 'United States', 'stars': 5, 'rating': 4.7, 'price': 550},
        {'name': 'Marriott Marquis', 'city': 'New York', 'country': 'United States', 'stars': 4, 'rating': 4.2, 'price': 280},
        {'name': 'The Savoy', 'city': 'London', 'country': 'United Kingdom', 'stars': 5, 'rating': 4.8, 'price': 480},
        {'name': 'Hilton London', 'city': 'London', 'country': 'United Kingdom', 'stars': 4, 'rating': 4.0, 'price': 220},
        {'name': 'Ritz Paris', 'city': 'Paris', 'country': 'France', 'stars': 5, 'rating': 4.9, 'price': 650},
        {'name': 'Burj Al Arab', 'city': 'Dubai', 'country': 'United Arab Emirates', 'stars': 5, 'rating': 4.9, 'price': 850},
        {'name': 'Atlantis The Palm', 'city': 'Dubai', 'country': 'United Arab Emirates', 'stars': 5, 'rating': 4.5, 'price': 420},
        {'name': 'Marina Bay Sands', 'city': 'Singapore', 'country': 'Singapore', 'stars': 5, 'rating': 4.6, 'price': 380},
        {'name': 'Raffles Singapore', 'city': 'Singapore', 'country': 'Singapore', 'stars': 5, 'rating': 4.8, 'price': 550},
        {'name': 'Park Hyatt Sydney', 'city': 'Sydney', 'country': 'Australia', 'stars': 5, 'rating': 4.6, 'price': 420},
        {'name': 'The Taj Mahal Palace', 'city': 'Delhi', 'country': 'India', 'stars': 5, 'rating': 4.7, 'price': 280},
        {'name': 'The Imperial', 'city': 'Delhi', 'country': 'India', 'stars': 5, 'rating': 4.5, 'price': 220},
        {'name': 'Taj Lands End', 'city': 'Mumbai', 'country': 'India', 'stars': 5, 'rating': 4.5, 'price': 240},
        {'name': 'Aman Tokyo', 'city': 'Tokyo', 'country': 'Japan', 'stars': 5, 'rating': 4.8, 'price': 580},
    ]
    
    for hd in hotels_data:
        hotel = HotelModel(
            name=hd['name'],
            city=hd['city'],
            country=hd['country'],
            star_rating=hd['stars'],
            rating=hd['rating'],
            price_per_night=hd['price'],
            amenities=json.dumps(['WiFi', 'Pool', 'Spa', 'Gym', 'Restaurant']),
            available_rooms=random.randint(5, 20),
            description=f"Experience luxury at {hd['name']} in the heart of {hd['city']}"
        )
        db.session.add(hotel)
    
    db.session.commit()


def ensure_extra_cars(db, CarRentalModel):
    """Add more car rentals if the database was seeded before expansion."""
    extra_cars = [
        {'name': 'Hyundai Creta', 'type': 'suv', 'make': 'Hyundai', 'model': 'Creta', 'year': 2024, 'seats': 5, 'price': 55, 'city': 'Delhi'},
        {'name': 'Maruti Swift', 'type': 'compact', 'make': 'Maruti', 'model': 'Swift', 'year': 2024, 'seats': 5, 'price': 35, 'city': 'Delhi'},
        {'name': 'Honda City', 'type': 'sedan', 'make': 'Honda', 'model': 'City', 'year': 2024, 'seats': 5, 'price': 42, 'city': 'Mumbai'},
        {'name': 'Toyota Innova', 'type': 'suv', 'make': 'Toyota', 'model': 'Innova', 'year': 2024, 'seats': 7, 'price': 70, 'city': 'Mumbai'},
        {'name': 'Peugeot 308', 'type': 'compact', 'make': 'Peugeot', 'model': '308', 'year': 2024, 'seats': 5, 'price': 58, 'city': 'Paris'},
        {'name': 'Range Rover', 'type': 'luxury', 'make': 'Land Rover', 'model': 'Evoque', 'year': 2024, 'seats': 5, 'price': 165, 'city': 'Dubai'},
        {'name': 'Toyota Fortuner', 'type': 'suv', 'make': 'Toyota', 'model': 'Fortuner', 'year': 2024, 'seats': 7, 'price': 80, 'city': 'Singapore'},
        {'name': 'Mazda 3', 'type': 'sedan', 'make': 'Mazda', 'model': '3', 'year': 2024, 'seats': 5, 'price': 52, 'city': 'Sydney'},
    ]
    added = 0
    for cd in extra_cars:
        exists = CarRentalModel.query.filter_by(name=cd['name'], pickup_city=cd['city']).first()
        if exists:
            continue
        car = CarRentalModel(
            name=cd['name'],
            car_type=cd['type'],
            make=cd['make'],
            model=cd['model'],
            year=cd['year'],
            seats=cd['seats'],
            transmission='automatic',
            price_per_day=cd['price'],
            pickup_city=cd['city'],
            features=json.dumps(['Air Conditioning', 'Bluetooth', 'GPS', 'Backup Camera']),
            is_available=True
        )
        db.session.add(car)
        added += 1
    if added:
        db.session.commit()
        print(f"Added {added} extra car rentals")


def create_cars(db, CarRentalModel):
    """Create sample car rentals"""
    cars_data = [
        {'name': 'Toyota Corolla', 'type': 'compact', 'make': 'Toyota', 'model': 'Corolla', 'year': 2024, 'seats': 5, 'price': 45, 'city': 'New York'},
        {'name': 'Honda Civic', 'type': 'compact', 'make': 'Honda', 'model': 'Civic', 'year': 2024, 'seats': 5, 'price': 48, 'city': 'New York'},
        {'name': 'Toyota Camry', 'type': 'sedan', 'make': 'Toyota', 'model': 'Camry', 'year': 2024, 'seats': 5, 'price': 65, 'city': 'New York'},
        {'name': 'BMW 5 Series', 'type': 'luxury', 'make': 'BMW', 'model': '540i', 'year': 2024, 'seats': 5, 'price': 150, 'city': 'Los Angeles'},
        {'name': 'Toyota RAV4', 'type': 'suv', 'make': 'Toyota', 'model': 'RAV4', 'year': 2024, 'seats': 5, 'price': 75, 'city': 'Los Angeles'},
        {'name': 'Ford Explorer', 'type': 'suv', 'make': 'Ford', 'model': 'Explorer', 'year': 2024, 'seats': 7, 'price': 85, 'city': 'Chicago'},
        {'name': 'Mercedes E-Class', 'type': 'luxury', 'make': 'Mercedes', 'model': 'E350', 'year': 2024, 'seats': 5, 'price': 140, 'city': 'London'},
        {'name': 'Audi A6', 'type': 'luxury', 'make': 'Audi', 'model': 'A6', 'year': 2024, 'seats': 5, 'price': 135, 'city': 'London'},
        {'name': 'Hyundai Creta', 'type': 'suv', 'make': 'Hyundai', 'model': 'Creta', 'year': 2024, 'seats': 5, 'price': 55, 'city': 'Delhi'},
        {'name': 'Maruti Swift', 'type': 'compact', 'make': 'Maruti', 'model': 'Swift', 'year': 2024, 'seats': 5, 'price': 35, 'city': 'Delhi'},
        {'name': 'Honda City', 'type': 'sedan', 'make': 'Honda', 'model': 'City', 'year': 2024, 'seats': 5, 'price': 42, 'city': 'Mumbai'},
        {'name': 'Toyota Innova', 'type': 'suv', 'make': 'Toyota', 'model': 'Innova', 'year': 2024, 'seats': 7, 'price': 70, 'city': 'Mumbai'},
        {'name': 'Peugeot 308', 'type': 'compact', 'make': 'Peugeot', 'model': '308', 'year': 2024, 'seats': 5, 'price': 58, 'city': 'Paris'},
        {'name': 'Range Rover', 'type': 'luxury', 'make': 'Land Rover', 'model': 'Evoque', 'year': 2024, 'seats': 5, 'price': 165, 'city': 'Dubai'},
        {'name': 'Toyota Fortuner', 'type': 'suv', 'make': 'Toyota', 'model': 'Fortuner', 'year': 2024, 'seats': 7, 'price': 80, 'city': 'Singapore'},
        {'name': 'Mazda 3', 'type': 'sedan', 'make': 'Mazda', 'model': '3', 'year': 2024, 'seats': 5, 'price': 52, 'city': 'Sydney'},
    ]
    
    for cd in cars_data:
        car = CarRentalModel(
            name=cd['name'],
            car_type=cd['type'],
            make=cd['make'],
            model=cd['model'],
            year=cd['year'],
            seats=cd['seats'],
            transmission='automatic',
            price_per_day=cd['price'],
            pickup_city=cd['city'],
            features=json.dumps(['Air Conditioning', 'Bluetooth', 'GPS', 'Backup Camera']),
            is_available=True
        )
        db.session.add(car)
    
    db.session.commit()


def create_advisories(db, TravelAdvisoryModel):
    """Create travel advisories"""
    advisories = [
        {'country': 'United States', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'United Kingdom', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'France', 'level': 2, 'text': 'Exercise increased caution'},
        {'country': 'Germany', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'United Arab Emirates', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'Singapore', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'Japan', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'Australia', 'level': 1, 'text': 'Exercise normal precautions'},
        {'country': 'India', 'level': 2, 'text': 'Exercise increased caution'},
        {'country': 'Thailand', 'level': 2, 'text': 'Exercise increased caution'},
    ]
    
    for adv in advisories:
        advisory = TravelAdvisoryModel(
            country=adv['country'],
            advisory_level=adv['level'],
            advisory_text=adv['text'],
            covid_status='Open for travel',
            vaccination_required=False,
            test_required=False,
            quarantine_required=False,
            visa_required=adv['country'] not in ['United Kingdom', 'France', 'Germany', 'Singapore']
        )
        db.session.add(advisory)
    
    db.session.commit()

"""
Machine Learning Recommendation Engine
"""
import numpy as np
from datetime import datetime
from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import joblib
import os


class FlightRecommendationEngine:
    """Advanced ML-based flight recommendation engine"""
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.user_profiles = {}
        self.flight_features = {}
        self.similarity_cache = {}
    
    def build_user_profile(self, user_id, search_history, bookings, feedback):
        """Build comprehensive user profile for recommendations"""
        profile = {
            'preferred_airlines': defaultdict(int),
            'preferred_routes': defaultdict(int),
            'preferred_times': defaultdict(int),
            'price_sensitivity': [],
            'duration_preference': [],
            'stops_preference': [],
            'class_preference': defaultdict(int),
            'destination_interests': defaultdict(int)
        }
        
        # Analyze search history
        for search in search_history:
            profile['preferred_routes'][(search.origin, search.destination)] += 1
            profile['class_preference'][search.travel_class] += 1
            
            if search.departure_time_preference:
                profile['preferred_times'][search.departure_time_preference] += 1
            
            if search.budget_max:
                profile['price_sensitivity'].append(search.budget_max)
        
        # Analyze bookings
        for booking in bookings:
            if booking.flight:
                profile['preferred_airlines'][booking.flight.airline_code] += 1
                profile['duration_preference'].append(booking.flight.duration_minutes)
                profile['stops_preference'].append(booking.flight.stops)
                
                hour = booking.flight.departure_time.hour
                if 6 <= hour < 12:
                    profile['preferred_times']['morning'] += 1
                elif 12 <= hour < 18:
                    profile['preferred_times']['afternoon'] += 1
                else:
                    profile['preferred_times']['evening'] += 1
        
        # Analyze feedback
        for fb in feedback:
            if fb.overall_rating and fb.overall_rating >= 4:
                if fb.flight:
                    profile['preferred_airlines'][fb.flight.airline_code] += 2
        
        self.user_profiles[user_id] = profile
        return profile
    
    def extract_flight_features(self, flight):
        """Extract ML features from a flight"""
        features = {
            'airline_encoded': self._encode_airline(flight.airline_code),
            'origin_encoded': self._encode_airport(flight.origin_code),
            'destination_encoded': self._encode_airport(flight.destination_code),
            'departure_hour': flight.departure_time.hour if flight.departure_time else 12,
            'duration_normalized': flight.duration_minutes / 1440,  # Normalize to max 24 hours
            'stops_normalized': flight.stops / 3,
            'price_normalized': self._normalize_price(flight.base_price_economy),
            'is_direct': 1 if flight.stops == 0 else 0,
            'is_overnight': 1 if flight.departure_time and (flight.departure_time.hour >= 22 or flight.departure_time.hour <= 5) else 0
        }
        
        # Add airline quality features
        if flight.airline:
            features.update({
                'airline_rating': flight.airline.rating / 5,
                'on_time_performance': flight.airline.on_time_performance / 100,
                'baggage_handling': flight.airline.baggage_handling / 100
            })
        else:
            features.update({
                'airline_rating': 0.7,
                'on_time_performance': 0.8,
                'baggage_handling': 0.85
            })
        
        return features
    
    def _encode_airline(self, airline_code):
        """Simple airline encoding"""
        if not airline_code:
            return 0
        return hash(airline_code) % 100
    
    def _encode_airport(self, airport_code):
        """Simple airport encoding"""
        if not airport_code:
            return 0
        return hash(airport_code) % 500
    
    def _normalize_price(self, price):
        """Normalize price to 0-1 range"""
        if not price:
            return 0.5
        return min(1.0, max(0.0, price / 2000))
    
    def calculate_similarity_score(self, flight, user_profile):
        """Calculate how well a flight matches user preferences"""
        score = 50  # Base score
        reasons = []
        
        # Airline preference
        if flight.airline_code in user_profile['preferred_airlines']:
            pref_count = user_profile['preferred_airlines'][flight.airline_code]
            score += min(20, pref_count * 5)
            reasons.append(f"Your preferred airline")
        
        # Route preference
        route_key = (flight.origin_code, flight.destination_code)
        if route_key in user_profile['preferred_routes']:
            score += 10
            reasons.append("Route you've searched before")
        
        # Time preference
        if flight.departure_time:
            hour = flight.departure_time.hour
            if 6 <= hour < 12 and 'morning' in user_profile['preferred_times']:
                score += 10
                reasons.append("Morning departure as you prefer")
            elif 12 <= hour < 18 and 'afternoon' in user_profile['preferred_times']:
                score += 10
                reasons.append("Afternoon departure as you prefer")
            elif (hour >= 18 or hour < 6) and 'evening' in user_profile['preferred_times']:
                score += 10
                reasons.append("Evening departure as you prefer")
        
        # Price sensitivity
        if user_profile['price_sensitivity']:
            avg_budget = np.mean(user_profile['price_sensitivity'])
            if flight.base_price_economy <= avg_budget:
                score += 15
                reasons.append(f"Within your typical budget")
        
        # Duration preference
        if user_profile['duration_preference']:
            avg_duration = np.mean(user_profile['duration_preference'])
            if abs(flight.duration_minutes - avg_duration) < 60:
                score += 5
                reasons.append("Similar to your preferred flight duration")
        
        # Stops preference
        if user_profile['stops_preference']:
            if flight.stops == 0 and np.mean(user_profile['stops_preference']) < 1:
                score += 10
                reasons.append("Direct flight as you prefer")
        
        # Airline quality bonus
        if flight.airline and flight.airline.rating >= 4.0:
            score += 10
            reasons.append(f"Highly rated airline ({flight.airline.rating}/5)")
        
        # On-time performance bonus
        if flight.airline and flight.airline.on_time_performance >= 90:
            score += 5
            reasons.append("Excellent on-time performance")
        
        return min(100, score), reasons
    
    def predict_price_trend(self, flight, historical_data=None):
        """Predict if flight price will rise or fall"""
        # Simple prediction based on demand and time to departure
        if not flight.departure_time:
            return 'stable', 0.5
        
        days_until_departure = (flight.departure_time - datetime.utcnow()).days
        
        # Price tends to rise closer to departure
        if days_until_departure < 7:
            return 'rise', 0.85
        elif days_until_departure < 14:
            return 'rise', 0.7
        elif days_until_departure < 30:
            if flight.demand_factor > 1.1:
                return 'rise', 0.65
            elif flight.demand_factor < 0.9:
                return 'fall', 0.6
            return 'stable', 0.5
        else:
            # Far out, prices might be lower
            if flight.demand_factor < 0.95:
                return 'fall', 0.55
            return 'stable', 0.5
    
    def get_personalized_recommendations(self, user_id, available_flights, limit=10):
        """Get personalized flight recommendations for a user"""
        profile = self.user_profiles.get(user_id)
        
        if not profile:
            # Return popular flights if no profile
            return sorted(available_flights, key=lambda f: f.demand_factor, reverse=True)[:limit]
        
        scored_flights = []
        for flight in available_flights:
            score, reasons = self.calculate_similarity_score(flight, profile)
            scored_flights.append((flight, score, reasons))
        
        # Sort by score
        scored_flights.sort(key=lambda x: x[1], reverse=True)
        
        return [(f, s, r) for f, s, r in scored_flights[:limit]]
    
    def train(self, bookings_data):
        """Train the recommendation model"""
        # In production, this would train a proper ML model
        # For now, we just build user profiles
        for booking in bookings_data:
            user_id = booking.get('user_id')
            if user_id:
                self.build_user_profile(
                    user_id,
                    booking.get('search_history', []),
                    booking.get('bookings', []),
                    booking.get('feedback', [])
                )
    
    def save_model(self, path):
        """Save model to disk"""
        model_data = {
            'user_profiles': dict(self.user_profiles),
            'flight_features': self.flight_features
        }
        joblib.dump(model_data, path)
    
    def load_model(self, path):
        """Load model from disk"""
        if os.path.exists(path):
            model_data = joblib.load(path)
            self.user_profiles = model_data.get('user_profiles', {})
            self.flight_features = model_data.get('flight_features', {})


class PricePredictor:
    """ML-based price prediction"""
    
    def __init__(self):
        self.historical_prices = {}
        self.seasonal_factors = {
            1: 0.9,   # January - post holiday
            2: 0.85,  # February - low season
            3: 0.9,   # March
            4: 0.95,  # April
            5: 1.0,   # May
            6: 1.15,  # June - summer
            7: 1.2,   # July - peak summer
            8: 1.15,  # August - summer
            9: 0.95,  # September
            10: 1.0,  # October
            11: 1.1,  # November
            12: 1.25  # December - holiday
        }
    
    def predict(self, flight, booking_date=None):
        """Predict flight price for a given date"""
        if not flight:
            return None
        
        base_price = flight.base_price_economy
        
        # Apply seasonal factor
        if booking_date:
            month = booking_date.month
            seasonal_factor = self.seasonal_factors.get(month, 1.0)
            base_price *= seasonal_factor
        
        # Apply demand factor
        base_price *= flight.demand_factor
        
        # Apply advance booking factor
        if flight.departure_time:
            days_until = (flight.departure_time - datetime.utcnow()).days
            if days_until < 7:
                base_price *= 1.3  # Last minute premium
            elif days_until < 14:
                base_price *= 1.15
            elif days_until < 30:
                base_price *= 1.05
            elif days_until > 60:
                base_price *= 0.95  # Early bird discount
        
        return round(base_price, 2)
    
    def predict_trend(self, flight, days_ahead=7):
        """Predict price trend over next N days"""
        current_price = self.predict(flight)
        
        # Simulate price changes
        import random
        trend = 'stable'
        confidence = 0.5
        
        if flight.demand_factor > 1.1:
            trend = 'rise'
            confidence = 0.7
        elif flight.demand_factor < 0.9:
            trend = 'fall'
            confidence = 0.6
        
        # Add some randomness
        change_percent = random.uniform(-10, 15) if trend == 'stable' else \
                        random.uniform(5, 25) if trend == 'rise' else \
                        random.uniform(-20, -3)
        
        predicted_price = current_price * (1 + change_percent / 100)
        
        return {
            'current_price': current_price,
            'predicted_price': round(predicted_price, 2),
            'change_percent': round(change_percent, 1),
            'trend': trend,
            'confidence': confidence,
            'recommendation': 'Book now' if trend == 'rise' and confidence > 0.65 else 'Consider waiting' if trend == 'fall' else 'Monitor prices'
        }


# Singleton instances
recommendation_engine = FlightRecommendationEngine()
price_predictor = PricePredictor()

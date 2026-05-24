"""
Enhanced AI Chatbot Engine — natural language travel assistant.
"""
from datetime import datetime, timedelta
import json
import re
import random

from sqlalchemy import func

from app.models.models import Flight, Airport, Hotel, CarRental, Booking
from app.utils.airports import resolve_airport_code, AIRPORT_ALIASES
from app.utils.jwt_helpers import get_current_user, parse_user_id

# Weather snippets (aligned with misc routes)
WEATHER_BY_CITY = {
    'new york': {'temp': 22, 'condition': 'Partly cloudy', 'humidity': 65},
    'london': {'temp': 16, 'condition': 'Light rain', 'humidity': 78},
    'paris': {'temp': 18, 'condition': 'Sunny', 'humidity': 55},
    'dubai': {'temp': 35, 'condition': 'Clear and hot', 'humidity': 40},
    'singapore': {'temp': 30, 'condition': 'Humid, afternoon showers', 'humidity': 85},
    'sydney': {'temp': 24, 'condition': 'Sunny', 'humidity': 60},
    'tokyo': {'temp': 20, 'condition': 'Mild, cloudy', 'humidity': 70},
    'delhi': {'temp': 32, 'condition': 'Hazy sunshine', 'humidity': 45},
    'mumbai': {'temp': 31, 'condition': 'Humid', 'humidity': 80},
    'los angeles': {'temp': 26, 'condition': 'Sunny', 'humidity': 50},
    'chicago': {'temp': 19, 'condition': 'Windy', 'humidity': 58},
}

POPULAR_ROUTES = [
    ('DEL', 'JFK', 'Delhi', 'New York'),
    ('DEL', 'LHR', 'Delhi', 'London'),
    ('BOM', 'DXB', 'Mumbai', 'Dubai'),
    ('JFK', 'LAX', 'New York', 'Los Angeles'),
    ('LHR', 'CDG', 'London', 'Paris'),
    ('SIN', 'SYD', 'Singapore', 'Sydney'),
]


class ChatbotEngine:
    """Process user messages and produce structured responses."""

    INTENTS = {
        'search_flight': [
            r'\b(flight|flights|fly|flying|ticket|tickets|airfare|plane)\b',
            r'\b(from|to)\b.*\b(to|from)\b',
            r'\b(cheap|cheapest|lowest|best)\b.*\b(price|fare|flight)',
            r'\bi need to (go|travel|fly)\b',
            r'\bbook a flight\b',
        ],
        'search_hotel': [
            r'\b(hotel|hotels|stay|accommodation|room)\b',
            r'\bwhere (to|can i) stay\b',
        ],
        'search_car': [
            r'\b(car rental|rent a car|car hire|hire a car)\b',
            r'\b(rental car|pickup car)\b',
        ],
        'check_status': [
            r'\b(flight )?status\b',
            r'\b(delayed|on time|cancelled|canceled)\b',
            r'\bcheck\b.*\b(flight|status)\b',
        ],
        'booking_info': [
            r'\bmy bookings?\b',
            r'\b(reservation|reservations)\b',
            r'\bbooking reference\b',
            r'\b(show|view|list)\b.*\bbookings?\b',
        ],
        'price_alert': [
            r'\bprice alert\b',
            r'\bnotify\b.*\bprice\b',
            r'\balert\b.*\b(drop|fall|cheaper)\b',
        ],
        'deals': [
            r'\b(deals?|offers?|discounts?)\b',
            r'\btoday\'?s best\b',
            r'\bbest deals\b',
            r'\bcheapest deals\b',
        ],
        'weather': [
            r'\bweather\b',
            r'\b(temperature|forecast|rain|sunny|climate)\b.*\b(in|at|for)\b',
        ],
        'travel_guide': [
            r'\b(guide|things to do|attractions|visit)\b',
            r'\btell me about\b.*\b(city|place)\b',
            r'\bwhat to (see|do) in\b',
        ],
        'greeting': [
            r'^(hi|hello|hey|hiya|howdy|good (morning|afternoon|evening|night))\b',
            r'^what\'?s up\b',
        ],
        'thanks': [
            r'\b(thanks|thank you|thx|appreciate)\b',
        ],
        'goodbye': [
            r'\b(bye|goodbye|see you|later)\b',
        ],
        'help': [
            r'^help\b',
            r'\b(help me|assist me|support)\b',
            r'\bwhat can you (do|help)\b',
        ],
        'recommendation': [
            r'\brecommend\b',
            r'\bsuggest\b.*\b(flight|route|trip)\b',
            r'\bwhere should i (go|travel)\b',
        ],
    }

    ROUTE_PATTERNS = [
        r'(?:from)\s+([a-zA-Z][a-zA-Z\s\-]{0,35}?)\s+(?:to|→|->)\s+([a-zA-Z][a-zA-Z\s\-]{0,35}?)(?=\s+on|\s+next|\s+for|\s+in|\s+this|,|\.|$|\d)',
        r'(?:flights?|fly|travel|going)\s+(?:from\s+)?([a-zA-Z][a-zA-Z\s\-]{0,35}?)\s+(?:to|→|->)\s+([a-zA-Z][a-zA-Z\s\-]{0,35}?)(?=\s|$|,|\.)',
        r'([a-zA-Z][a-zA-Z\s\-]{0,35}?)\s+(?:to|→|->)\s+([a-zA-Z][a-zA-Z\s\-]{0,35}?)(?=\s+on|\s+next|,|\.|$|\d)',
        r'(?:to|→|->)\s+([a-zA-Z][a-zA-Z\s\-]{1,35})',
    ]

    NON_FLIGHT_MARKERS = re.compile(
        r'\b(hotel|hotels|stay|accommodation|room|weather|forecast|temperature|'
        r'car rental|rent a car|rental car|hire a car|my bookings?|reservation|'
        r'deals?|offers?|discounts?|price alert|help|what can you|guide|things to do|'
        r'attractions|thanks|thank you|bye|goodbye)\b',
        re.I,
    )

    def process(self, message, session):
        """Main entry: returns dict with response, suggestions, flights, actions, intent, entities."""
        text = (message or '').strip()
        context = json.loads(session.search_context or '{}')
        entities = self.extract_entities(text)
        intent = self.detect_intent(text, entities)

        # Only reuse saved route when the user is continuing a flight conversation
        if intent in ('search_flight', 'unknown', 'recommendation', 'price_alert', 'check_status'):
            entities = self._merge_context(entities, context, text)
            if intent == 'unknown' and entities.get('origin') and entities.get('destination'):
                if not self.NON_FLIGHT_MARKERS.search(text):
                    intent = 'search_flight'
        elif intent in ('search_hotel', 'search_car', 'weather', 'travel_guide', 'deals',
                        'booking_info', 'help', 'greeting', 'thanks', 'goodbye', 'price_alert'):
            entities.pop('origin', None)
            entities.pop('destination', None)

        result = self.generate(intent, entities, context, text)
        result['intent'] = intent
        result['entities'] = entities

        # Persist context — flight fields only for flight-related turns
        if intent == 'search_flight':
            for key in ('origin', 'destination', 'travel_class', 'passengers', 'budget', 'departure_date'):
                if entities.get(key):
                    context[key] = entities[key]
        elif intent in ('search_hotel', 'search_car', 'weather', 'travel_guide'):
            context.pop('origin', None)
            context.pop('destination', None)
            if entities.get('city'):
                context['city'] = entities['city']
        elif intent in ('greeting', 'goodbye', 'thanks', 'help', 'deals', 'booking_info'):
            pass

        session.search_context = json.dumps(context)
        return result

    def detect_intent(self, text, entities):
        t = text.lower().strip()

        if re.search(r'^(yes|yeah|yep|sure|ok|okay|please|show me|go ahead)\b', t):
            if entities.get('origin') and entities.get('destination'):
                return 'search_flight'

        # Explicit non-flight intents first (avoid stale route context)
        priority = (
            'greeting', 'goodbye', 'thanks', 'help', 'booking_info', 'deals',
            'weather', 'travel_guide', 'price_alert', 'check_status',
            'search_hotel', 'search_car', 'search_flight', 'recommendation',
        )
        for intent in priority:
            for pattern in self.INTENTS.get(intent, []):
                if re.search(pattern, t):
                    return intent

        if entities.get('city') and re.search(r'\b(hotel|stay|room|accommodation)\b', t):
            return 'search_hotel'
        if entities.get('city') and re.search(r'\b(car|rental|hire)\b', t):
            return 'search_car'

        # Route in this message → flight
        if entities.get('origin') and entities.get('destination'):
            if not self.NON_FLIGHT_MARKERS.search(t):
                return 'search_flight'

        if re.search(r'\b(go|travel|trip|visit|fly)\b', t) and entities.get('destination'):
            return 'search_flight'

        return 'unknown'

    def extract_entities(self, text):
        entities = {}
        t = re.sub(r'\s+', ' ', text.lower().strip())

        # Route patterns
        for i, pattern in enumerate(self.ROUTE_PATTERNS):
            match = re.search(pattern, t, re.IGNORECASE)
            if not match:
                continue
            groups = match.groups()
            if len(groups) == 2:
                o = resolve_airport_code(groups[0].strip())
                d = resolve_airport_code(groups[1].strip())
                if o and len(o) == 3:
                    entities['origin'] = o
                if d and len(d) == 3:
                    entities['destination'] = d
            elif len(groups) == 1 and 'to ' in pattern:
                d = resolve_airport_code(groups[0].strip())
                if d and len(d) == 3:
                    entities['destination'] = d
            if entities.get('origin') and entities.get('destination'):
                break

        # IATA codes
        if not entities.get('origin') or not entities.get('destination'):
            codes = re.findall(r'\b([A-Za-z]{3})\b', text.upper())
            skip = {'THE', 'AND', 'FOR', 'TO', 'FROM', 'VIA', 'ANY', 'ALL', 'CAN', 'MAY'}
            codes = [c for c in codes if c not in skip]
            if len(codes) >= 2:
                entities.setdefault('origin', resolve_airport_code(codes[0]) or codes[0])
                entities.setdefault('destination', resolve_airport_code(codes[1]) or codes[1])
            elif len(codes) == 1:
                code = resolve_airport_code(codes[0]) or codes[0]
                if ' to ' in t and not entities.get('destination'):
                    entities['destination'] = code
                elif ' from ' in t and not entities.get('origin'):
                    entities['origin'] = code
                elif not entities.get('destination'):
                    entities['destination'] = code

        is_non_flight_city = bool(re.search(
            r'\b(hotel|hotels|stay|weather|forecast|car rental|rent a car|rental|hire|guide|things to do)\b', t
        ))

        # Cities mentioned in text
        for city, code in sorted(AIRPORT_ALIASES.items(), key=lambda x: -len(x[0])):
            if city not in t:
                continue
            if re.search(rf'\bfrom\s+{re.escape(city)}\b', t) or re.search(rf'^{re.escape(city)}\s+to\b', t):
                entities.setdefault('origin', code)
            if re.search(rf'\bto\s+{re.escape(city)}\b', t):
                entities.setdefault('destination', code)
            elif re.search(rf'\b(in|at|near)\s+{re.escape(city)}\b', t):
                entities.setdefault('city', city.title())
                if not is_non_flight_city:
                    entities.setdefault('destination', code)
            elif not is_non_flight_city and re.search(rf'\b{re.escape(city)}\b', t):
                if ' to ' in t:
                    entities.setdefault('destination', code)

        # Hotel/car city
        city_match = re.search(r'(?:in|at|near|to)\s+([a-zA-Z][a-zA-Z\s]{1,25}?)(?:\s+for|\s+on|,|\.|$)', t)
        if city_match:
            entities['city'] = city_match.group(1).strip().title()

        # Dates
        entities['departure_date'] = self._parse_date(t)

        budget_match = re.search(r'(?:under|below|less than|budget|max|up to)\s*\$?\s*(\d+)', t)
        if budget_match:
            entities['budget'] = int(budget_match.group(1))

        pass_match = re.search(r'(\d+)\s*(?:passengers?|people|travelers?|adults?|pax)\b', t)
        if pass_match:
            entities['passengers'] = min(int(pass_match.group(1)), 9)

        if re.search(r'\b(business|premium)\s+class\b', t):
            entities['travel_class'] = 'business'
        elif re.search(r'\bfirst\s+class\b', t):
            entities['travel_class'] = 'first'
        else:
            entities.setdefault('travel_class', 'economy')

        if re.search(r'\b(non[- ]?stop|direct|nonstop)\b', t):
            entities['max_stops'] = 0

        fn_match = re.search(r'\b([A-Z]{2})\s*(\d{2,4})\b', text.upper())
        if fn_match:
            entities['flight_number'] = fn_match.group(1) + fn_match.group(2)

        ref_match = re.search(r'\b([A-Z0-9]{6})\b', text.upper())
        if ref_match and intent_maybe_booking(t):
            entities['booking_reference'] = ref_match.group(1)

        return entities

    def _merge_context(self, entities, context, text):
        t = text.lower()
        if not entities.get('origin') and context.get('origin'):
            if not re.search(r'^\s*(no|change|different)\b', t):
                entities['origin'] = context['origin']
        if not entities.get('destination') and context.get('destination'):
            entities['destination'] = context['destination']
        if not entities.get('travel_class') and context.get('travel_class'):
            entities['travel_class'] = context['travel_class']
        if not entities.get('departure_date') and context.get('departure_date'):
            entities['departure_date'] = context['departure_date']
        # "business class" / "tomorrow" only updates
        if re.search(r'\bbusiness\b', t):
            entities['travel_class'] = 'business'
        if re.search(r'\bfirst class\b', t):
            entities['travel_class'] = 'first'
        if re.search(r'\beconomy\b', t):
            entities['travel_class'] = 'economy'
        new_date = self._parse_date(t)
        if new_date:
            entities['departure_date'] = new_date
        return entities

    def _parse_date(self, text):
        t = text.lower()
        today = datetime.utcnow().date()
        if 'today' in t:
            return today.isoformat()
        if 'tomorrow' in t:
            return (today + timedelta(days=1)).isoformat()
        if 'next week' in t:
            return (today + timedelta(days=7)).isoformat()
        if 'next month' in t:
            return (today + timedelta(days=30)).isoformat()
        m = re.search(r'(\d{4})-(\d{1,2})-(\d{1,2})', t)
        if m:
            return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        m = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', t)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
            if len(y) == 2:
                y = '20' + y
            return f"{y}-{mo:02d}-{d:02d}"
        return None

    def generate(self, intent, entities, context, raw_text):
        suggestions = []
        flights = []
        actions = []

        if intent == 'greeting':
            response = random.choice([
                "Hello! I'm TravelAI, your flight booking assistant. Ask me anything — routes, prices, hotels, cars, weather, or your bookings.",
                "Hi! I can search flights worldwide, find deals, check weather, and help with bookings. Where would you like to go?",
            ])
            suggestions = [
                "Flights from Delhi to New York",
                "Show me today's deals",
                "Hotels in Dubai",
                "What's the weather in London?",
            ]

        elif intent == 'search_flight':
            response, suggestions, flights, actions = self._handle_flight_search(entities, context)

        elif intent == 'search_hotel':
            response, suggestions, actions = self._handle_hotel_search(entities)

        elif intent == 'search_car':
            response, suggestions, actions = self._handle_car_search(entities)

        elif intent == 'deals':
            response, suggestions, flights, actions = self._handle_deals()

        elif intent == 'check_status':
            response, suggestions = self._handle_flight_status(entities)

        elif intent == 'booking_info':
            response, suggestions, actions = self._handle_bookings()

        elif intent == 'price_alert':
            response, suggestions = self._handle_price_alert(entities)

        elif intent == 'weather':
            response, suggestions = self._handle_weather(entities, raw_text)

        elif intent == 'travel_guide':
            response, suggestions = self._handle_travel_guide(entities, raw_text)

        elif intent == 'recommendation':
            response, suggestions, flights, actions = self._handle_recommendations(entities, context)

        elif intent == 'thanks':
            response = random.choice([
                "You're welcome! Safe travels. Let me know if you need anything else.",
                "Happy to help! Have a great trip.",
            ])
            suggestions = ["Find another flight", "Show deals", "My bookings"]

        elif intent == 'goodbye':
            response = "Goodbye! Have a wonderful trip. Come back anytime you need travel help."
            suggestions = []

        elif intent == 'help':
            response = (
                "I can help you with:\n\n"
                "✈️ **Flights** — \"Flights from Mumbai to London next week\"\n"
                "🏨 **Hotels** — \"Hotels in Paris\"\n"
                "🚗 **Cars** — \"Rent a car in New York\"\n"
                "🌤️ **Weather** — \"Weather in Singapore\"\n"
                "🎫 **Bookings** — \"Show my bookings\" (sign in first)\n"
                "💰 **Deals** — \"What are today's best deals?\"\n"
                "🔔 **Price alerts** — \"Alert me when DEL to JFK is under $700\"\n\n"
                "Tip: use city names or airport codes (DEL, JFK, LHR)."
            )
            suggestions = [
                "Delhi to New York",
                "Today's deals",
                "Hotels in Dubai",
                "My bookings",
            ]

        else:
            response, suggestions = self._handle_unknown(entities, context, raw_text)

        return {
            'response': response,
            'suggestions': suggestions,
            'flights': flights,
            'actions': actions,
        }

    def _handle_flight_search(self, entities, context):
        origin = resolve_airport_code(entities.get('origin', '')) or entities.get('origin', '')
        destination = resolve_airport_code(entities.get('destination', '')) or entities.get('destination', '')
        travel_class = entities.get('travel_class', 'economy')
        budget = entities.get('budget')
        suggestions = []
        flights = []
        actions = []

        if not origin or len(origin) != 3:
            return (
                "Where would you like to fly **from**? You can say a city or airport code (e.g. Delhi or DEL).",
                ["From Delhi", "From Mumbai", "From New York"],
                [],
                [],
            )
        if not destination or len(destination) != 3:
            return (
                f"Got it — departing from **{origin}**. Where would you like to go?",
                [f"{origin} to New York", f"{origin} to London", f"{origin} to Dubai"],
                [],
                [{'type': 'search_route', 'origin': origin, 'destination': 'JFK'}],
            )

        if origin == destination:
            return (
                "Origin and destination can't be the same. Please pick two different cities.",
                [f"{origin} to JFK", f"{origin} to LHR"],
                [],
                [],
            )

        flight_list = search_flights_for_route(origin, destination, travel_class, limit=8)
        if budget:
            flight_list = [f for f in flight_list if f.get_price(travel_class) <= budget]

        o_city = Airport.query.filter_by(code=origin).first()
        d_city = Airport.query.filter_by(code=destination).first()
        o_name = o_city.city if o_city else origin
        d_name = d_city.city if d_city else destination

        if flight_list:
            flights = [flight_to_dict(f, travel_class) for f in flight_list]
            cheapest = min(flight_list, key=lambda f: f.get_price(travel_class))
            pr = cheapest.get_price(travel_class)
            dep = cheapest.departure_time.strftime('%a %b %d, %H:%M') if cheapest.departure_time else 'soon'
            airline = cheapest.airline.name if cheapest.airline else 'Airline'

            response = (
                f"Found **{len(flight_list)} flights** from **{o_name} ({origin})** to **{d_name} ({destination})** "
                f"in {travel_class} class.\n\n"
                f"**Best price:** ${pr:.2f} — {airline} {cheapest.flight_number}, departs {dep}.\n\n"
                f"See the options below or open the full search."
            )
            actions = [{'type': 'search_route', 'origin': origin, 'destination': destination}]
            suggestions = [
                f"Search {origin} → {destination}",
                "Show cheaper options",
                "Business class instead",
            ]
        else:
            response = (
                f"No flights in our database for **{o_name} ({origin}) → {d_name} ({destination})** right now. "
                f"I'll still run a search on the main form — new routes are added regularly.\n\n"
                f"Try: DEL→JFK, BOM→DXB, JFK→LAX, or LHR→CDG."
            )
            actions = [{'type': 'search_route', 'origin': origin, 'destination': destination}]
            suggestions = ["Search on website", "Show popular routes", "Today's deals"]

        return response, suggestions, flights, actions

    def _handle_hotel_search(self, entities):
        city = entities.get('city') or entities.get('destination')
        if not city:
            city_match = entities.get('destination')
            if city_match and len(str(city_match)) != 3:
                city = city_match
        if not city:
            return (
                "Which **city** are you looking for hotels in? e.g. \"Hotels in Dubai\" or \"Stay in Paris\".",
                ["Hotels in New York", "Hotels in London", "Hotels in Singapore"],
                [{'type': 'search_hotels', 'city': 'New York'}],
            )

        city_str = city if isinstance(city, str) and len(city) > 3 else (
            Airport.query.filter_by(code=city).first().city if Airport.query.filter_by(code=city).first() else city
        )
        hotels = Hotel.query.filter(Hotel.city.ilike(f'%{city_str}%')).order_by(Hotel.rating.desc()).limit(5).all()
        if hotels:
            lines = [f"**Top hotels in {city_str}:**\n"]
            for h in hotels:
                lines.append(f"• **{h.name}** — ${h.price_per_night}/night, {h.star_rating}★, rating {h.rating}/5")
            response = '\n'.join(lines)
            suggestions = [f"More hotels in {city_str}", "Search flights to " + city_str]
            actions = [{'type': 'search_hotels', 'city': city_str}]
        else:
            response = f"No hotels listed for **{city_str}** yet. Try New York, London, Dubai, Delhi, or Singapore."
            suggestions = ["Hotels in Dubai", "Hotels in Paris"]
            actions = [{'type': 'search_hotels', 'city': city_str}]
        return response, suggestions, actions

    def _handle_car_search(self, entities):
        city = entities.get('city')
        if not city:
            ap = entities.get('destination')
            if ap and len(str(ap)) == 3:
                a = Airport.query.filter_by(code=ap).first()
                city = a.city if a else None
        if not city:
            return (
                "Where do you need a **rental car**? e.g. \"Car rental in Los Angeles\".",
                ["Cars in New York", "Cars in London", "Cars in Delhi"],
                [],
            )

        cars = CarRental.query.filter(
            CarRental.pickup_city.ilike(f'%{city}%'),
            CarRental.is_available == True
        ).limit(5).all()
        if cars:
            lines = [f"**Cars available in {city}:**\n"]
            for c in cars:
                lines.append(f"• **{c.name}** ({c.car_type}) — ${c.price_per_day}/day")
            response = '\n'.join(lines)
            actions = [{'type': 'search_cars', 'city': city}]
            suggestions = [f"Search cars in {city}", "SUV in " + city]
        else:
            response = f"No cars listed for **{city}**. Try New York, Los Angeles, London, or Delhi."
            suggestions = ["Cars in New York", "Cars in London"]
            actions = [{'type': 'search_cars', 'city': city}]
        return response, suggestions, actions

    def _handle_deals(self):
        from datetime import datetime as dt
        deals_q = Flight.query.filter(
            Flight.departure_time >= dt.utcnow(),
            Flight.status != 'cancelled',
        ).order_by(Flight.demand_factor).limit(8).all()
        if not deals_q:
            return "No deals available right now. Check back soon!", ["Search flights", "Popular routes"], [], []
        flights = [flight_to_dict(f, 'economy') for f in deals_q]
        lines = ["**Today's best flight deals:**\n"]
        for f in deals_q[:5]:
            o = f.origin.city if f.origin else f.origin_code
            d = f.destination.city if f.destination else f.destination_code
            lines.append(f"• {o} → {d}: **${f.get_price('economy'):.0f}** ({f.flight_number})")
        response = '\n'.join(lines)
        return response, ["Search DEL to JFK", "More deals"], flights, [{'type': 'show_deals'}]

    def _handle_flight_status(self, entities):
        fn = entities.get('flight_number')
        if fn:
            flight = Flight.query.filter(Flight.flight_number.ilike(f'%{fn}%')).first()
            if flight:
                status = flight.status or 'scheduled'
                dep = flight.departure_time.strftime('%Y-%m-%d %H:%M') if flight.departure_time else 'TBA'
                response = (
                    f"**{flight.flight_number}** ({flight.origin_code} → {flight.destination_code})\n"
                    f"Status: **{status.title()}**\n"
                    f"Scheduled departure: {dep}"
                )
            else:
                response = f"I couldn't find flight **{fn}**. Check the flight number or search by route."
        else:
            response = "Please give me a **flight number** (e.g. AI101 or BA117) or your **booking reference**."
        return response, ["Check AI101", "My bookings", "Flight from DEL to JFK"]

    def _handle_bookings(self):
        user = get_current_user()
        if not user:
            return (
                "Please **sign in** to view your bookings. Use Demo Login: demo@example.com / demo123",
                ["Sign in to book", "Search flights"],
                [{'type': 'open_login'}],
            )
        bookings = Booking.query.filter_by(user_id=user.id).order_by(Booking.booking_date.desc()).limit(5).all()
        if not bookings:
            return (
                "You don't have any bookings yet. Search for a flight and click **Book Now**!",
                ["Find flights DEL to JFK", "Today's deals"],
                [{'type': 'open_bookings'}],
            )
        lines = [f"**Your recent bookings ({len(bookings)} shown):**\n"]
        for b in bookings:
            f = b.flight
            route = f"{f.origin_code}→{f.destination_code}" if f else "—"
            lines.append(f"• **{b.booking_reference}** — {route}, ${b.total_price:.2f} ({b.status})")
        response = '\n'.join(lines)
        return response, ["Book another flight", "Search flights"], [{'type': 'open_bookings'}]

    def _handle_price_alert(self, entities):
        o = entities.get('origin')
        d = entities.get('destination')
        budget = entities.get('budget')
        if o and d and budget:
            return (
                f"I've noted a price alert for **{o} → {d}** under **${budget}**. "
                f"(Full alert setup requires sign-in on the website.)",
                ["Search this route", "Show current prices"],
                [],
            )
        return (
            "To set a price alert, tell me: **route** and **max price**.\n"
            "Example: \"Alert me when Delhi to New York is under $700\"",
            ["Alert DEL to JFK under $700", "Alert BOM to LHR under $600"],
            [],
        )

    def _handle_weather(self, entities, raw_text):
        city = entities.get('city') or entities.get('destination')
        if not city:
            for c in WEATHER_BY_CITY:
                if c in raw_text.lower():
                    city = c.title()
                    break
        if not city:
            return (
                "Which city's weather would you like? e.g. \"Weather in Tokyo\".",
                ["Weather in London", "Weather in Dubai", "Weather in New York"],
            )
        key = city.lower() if isinstance(city, str) else ''
        w = WEATHER_BY_CITY.get(key)
        if not w:
            ap = resolve_airport_code(city)
            a = Airport.query.filter_by(code=ap).first() if ap else None
            if a:
                key = a.city.lower()
                w = WEATHER_BY_CITY.get(key)
                city = a.city
        if w:
            response = (
                f"**Weather in {city.title()}:**\n"
                f"• Condition: {w['condition']}\n"
                f"• Temperature: ~{w['temp']}°C\n"
                f"• Humidity: {w['humidity']}%"
            )
        else:
            response = f"Weather data for **{city}** isn't in my quick list. Try major cities: London, Dubai, New York, Singapore."
        return response, [f"Flights to {city}", f"Hotels in {city}"]

    def _handle_travel_guide(self, entities, raw_text):
        city = entities.get('city') or entities.get('destination')
        if not city:
            for c in ['new york', 'london', 'paris', 'dubai', 'singapore', 'tokyo', 'delhi', 'sydney']:
                if c in raw_text.lower():
                    city = c.title()
                    break
        guides = {
            'New York': 'Iconic skyline, Broadway, Central Park, museums. Best: Apr–Jun & Sep–Nov.',
            'London': 'History, museums, West End shows. Best: May–September.',
            'Paris': 'Art, cuisine, Eiffel Tower, Louvre. Best: Apr–Jun, Sep–Oct.',
            'Dubai': 'Luxury shopping, desert safari, Burj Khalifa. Best: Nov–Mar.',
            'Singapore': 'Gardens by the Bay, hawker food, clean & safe. Best: year-round.',
            'Tokyo': 'Temples, tech, food culture. Best: Mar–May, Oct–Nov.',
            'Delhi': 'Historic monuments, food, gateway to India. Best: Oct–Mar.',
        }
        if city and city in guides:
            response = f"**{city} travel guide:**\n{guides[city]}"
            return response, [f"Flights to {city}", f"Hotels in {city}"]
        return (
            "Ask about a city: \"Guide for Paris\" or \"Things to do in Tokyo\".",
            ["Guide for London", "Guide for Dubai"],
        )

    def _handle_recommendations(self, entities, context):
        o = entities.get('origin') or context.get('origin') or 'DEL'
        suggestions_list = []
        flights = []
        lines = ["**Popular routes you might like:**\n"]
        for o_code, d_code, o_n, d_n in POPULAR_ROUTES[:4]:
            lines.append(f"• {o_n} ({o_code}) → {d_n} ({d_code})")
            fl = search_flights_for_route(o_code, d_code, limit=1)
            if fl:
                flights.append(flight_to_dict(fl[0], 'economy'))
        response = '\n'.join(lines)
        actions = [{'type': 'search_route', 'origin': o, 'destination': 'JFK'}]
        return response, ["DEL to New York", "Show all deals", "Hotels in Dubai"], flights, actions

    def _handle_unknown(self, entities, context, raw_text):
        if entities.get('origin') and entities.get('destination'):
            return self._handle_flight_search(entities, context)[:4]
        if entities.get('origin'):
            o = entities['origin']
            return (
                f"Departing from **{o}** — where would you like to go?",
                [f"{o} to JFK", f"{o} to LHR", f"{o} to DXB"],
                [],
                [],
            )
        if entities.get('destination'):
            d = entities['destination']
            return (
                f"Heading to **{d}** — where are you flying from?",
                [f"DEL to {d}", f"BOM to {d}", f"JFK to {d}"],
                [],
                [],
            )
        return (
            "I'm not sure I understood. I can help with:\n"
            "• **Flights** (e.g. \"Mumbai to London next week\")\n"
            "• **Hotels** / **Cars** / **Weather** / **Deals**\n"
            "• **My bookings** (after sign-in)\n\n"
            "Try asking in your own words!",
            ["Flights from Delhi to New York", "Today's deals", "Help"],
            [],
            [],
        )


def intent_maybe_booking(text):
    return bool(re.search(r'\b(booking|reservation|reference)\b', text.lower()))


def search_flights_for_route(origin, destination, travel_class='economy', limit=10):
    if not origin or not destination or len(origin) != 3 or len(destination) != 3:
        return []
    today = datetime.utcnow().date()
    end = today + timedelta(days=90)
    flights = Flight.query.filter(
        Flight.origin_code == origin.upper(),
        Flight.destination_code == destination.upper(),
        Flight.status != 'cancelled',
        func.date(Flight.departure_time) >= today,
        func.date(Flight.departure_time) <= end,
    ).order_by(Flight.departure_time).limit(limit * 3).all()
    if not flights:
        flights = Flight.query.filter(
            Flight.origin_code == origin.upper(),
            Flight.destination_code == destination.upper(),
            Flight.status != 'cancelled',
        ).order_by(Flight.departure_time.desc()).limit(limit).all()
    priced = sorted(flights, key=lambda f: f.get_price(travel_class))
    return priced[:limit]


def flight_to_dict(flight, travel_class='economy'):
    return {
        'id': flight.id,
        'flight_number': flight.flight_number,
        'airline': flight.airline.name if flight.airline else 'Airline',
        'airline_code': flight.airline_code,
        'origin_code': flight.origin_code,
        'destination_code': flight.destination_code,
        'origin_city': flight.origin.city if flight.origin else flight.origin_code,
        'destination_city': flight.destination.city if flight.destination else flight.destination_code,
        'departure_time': flight.departure_time.isoformat() if flight.departure_time else None,
        'arrival_time': flight.arrival_time.isoformat() if flight.arrival_time else None,
        'duration_minutes': flight.duration_minutes,
        'price': round(flight.get_price(travel_class), 2),
        'travel_class': travel_class,
        'stops': flight.stops,
    }


# Singleton
engine = ChatbotEngine()

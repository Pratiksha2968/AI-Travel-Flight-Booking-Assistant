// Configuration file for AI Travel Booking App

const CONFIG = {
    // API Base URL
    API_BASE_URL: (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5001') + '/api',
    
    // API Endpoints
    ENDPOINTS: {
        // Authentication
        LOGIN: '/auth/login',
        SIGNUP: '/auth/signup',
        LOGOUT: '/auth/logout',
        REFRESH: '/auth/refresh',
        ME: '/auth/me',
        FORGOT_PASSWORD: '/auth/forgot-password',
        GOOGLE_LOGIN: '/auth/social/google',
        APPLE_LOGIN: '/auth/social/apple',
        
        // Flights
        FLIGHT_SEARCH: '/flights/search',
        FLIGHT_MULTI_CITY: '/flights/multi-city',
        FLIGHT_DETAIL: '/flights',
        FLIGHT_STATUS: '/flights/status',
        AIRPORTS: '/flights/airports',
        AIRLINES: '/flights/airlines',
        PRICE_PREDICTION: '/flights/price-prediction',
        POPULAR_ROUTES: '/flights/popular-routes',
        SEAT_MAP: '/flights/seat-map',
        
        // Bookings
        BOOKING_CREATE: '/bookings/create',
        BOOKING_GUEST_CREATE: '/bookings/guest-create',
        BOOKINGS: '/bookings',
        BOOKING_DETAIL: '/bookings',
        BOOKING_CANCEL: '/bookings/cancel',
        BOOKING_RESCHEDULE: '/bookings/reschedule',
        BOOKING_TICKET: '/bookings/ticket',
        CHECK_IN: '/bookings/check-in',
        BOOKING_HISTORY: '/bookings/history',
        
        // Chatbot
        CHATBOT_SESSION: '/chatbot/session',
        CHATBOT_MESSAGE: '/chatbot/message',
        CHATBOT_HISTORY: '/chatbot/history',
        QUICK_ACTIONS: '/chatbot/quick-actions',
        
        // Users
        USER_PROFILE: '/users/profile',
        USER_PREFERENCES: '/users/preferences',
        SEARCH_HISTORY: '/users/search-history',
        PRICE_ALERTS: '/users/price-alerts',
        LOYALTY: '/users/loyalty',
        FEEDBACK: '/users/feedback',
        SETTINGS: '/users/settings',
        DASHBOARD: '/users/dashboard',
        
        // Recommendations
        RECOMMENDATIONS: '/recommendations/personalized',
        SIMILAR_FLIGHTS: '/recommendations/similar-flights',
        TRENDING: '/recommendations/trending',
        DEALS: '/recommendations/deals',
        SMART_SUGGEST: '/recommendations/smart-suggest',
        EXPLAIN: '/recommendations/explain',
        
        // Hotels
        HOTEL_SEARCH: '/hotels/search',
        HOTEL_DETAIL: '/hotels',
        POPULAR_HOTELS: '/hotels/popular',
        POPULAR_CARS: '/cars/popular',
        
        // Cars
        CAR_SEARCH: '/cars/search',
        CAR_DETAIL: '/cars',
        CAR_TYPES: '/cars/types',
        
        // Misc
        WEATHER: '/misc/weather',
        CURRENCY_CONVERT: '/misc/currency/convert',
        CURRENCY_RATES: '/misc/currency/rates',
        DESTINATION_GUIDE: '/misc/guide',
        TRAVEL_ADVISORY: '/misc/advisory',
        TRIP_COST: '/misc/calculate-trip-cost',
        APP_INFO: '/misc/app-info'
    },
    
    // Default values
    DEFAULTS: {
        CURRENCY: 'USD',
        LANGUAGE: 'en',
        TRAVEL_CLASS: 'economy',
        PASSENGERS: 1,
        MAX_STOPS: 2
    },
    
    // Currency symbols
    CURRENCY_SYMBOLS: {
        USD: '$',
        EUR: '€',
        GBP: '£',
        INR: '₹',
        JPY: '¥',
        AUD: 'A$',
        CAD: 'C$'
    },
    
    // Storage keys
    STORAGE_KEYS: {
        AUTH_TOKEN: 'travelai_auth_token',
        REFRESH_TOKEN: 'travelai_refresh_token',
        USER_DATA: 'travelai_user_data',
        DARK_MODE: 'travelai_dark_mode',
        RECENT_SEARCHES: 'travelai_recent_searches',
        CHAT_HISTORY: 'travelai_chat_history'
    },
    
    // Timeouts (in milliseconds)
    TIMEOUTS: {
        API_REQUEST: 30000,
        AUTOCOMPLETE_DELAY: 300,
        TOAST_DURATION: 5000
    },
    
    // Animation durations (in milliseconds)
    ANIMATIONS: {
        MODAL_OPEN: 300,
        TOAST_SLIDE: 300,
        FADE_IN: 200
    }
};

// Freeze config to prevent modifications
Object.freeze(CONFIG);
Object.freeze(CONFIG.ENDPOINTS);
Object.freeze(CONFIG.DEFAULTS);
Object.freeze(CONFIG.CURRENCY_SYMBOLS);
Object.freeze(CONFIG.STORAGE_KEYS);
Object.freeze(CONFIG.TIMEOUTS);
Object.freeze(CONFIG.ANIMATIONS);

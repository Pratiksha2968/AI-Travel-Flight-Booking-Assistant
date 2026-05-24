// API Service - Handles all API calls

// Endpoints that work without authentication (skip Bearer header to avoid stale-token errors)
const PUBLIC_ENDPOINT_PREFIXES = [
    '/auth/login',
    '/auth/signup',
    '/auth/refresh',
    '/auth/me',
    '/flights/',
    '/hotels/',
    '/cars/',
    '/chatbot/',
    '/recommendations/',
    '/misc/',
    '/bookings/guest-create'
];

class APIService {
    constructor() {
        this.baseURL = CONFIG.API_BASE_URL;
        this.token = localStorage.getItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN);
        this.clearInvalidStoredAuth();
    }
    
    clearInvalidStoredAuth() {
        const token = localStorage.getItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN);
        if (token && !token.includes('.')) {
            this.clearToken();
        }
    }
    
    isPublicEndpoint(endpoint) {
        const path = endpoint.split('?')[0];
        return PUBLIC_ENDPOINT_PREFIXES.some(prefix => path.startsWith(prefix));
    }
    
    setToken(token) {
        this.token = token;
        localStorage.setItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN, token);
    }
    
    getToken() {
        return this.token || localStorage.getItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN);
    }
    
    clearToken() {
        this.token = null;
        localStorage.removeItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN);
        localStorage.removeItem(CONFIG.STORAGE_KEYS.REFRESH_TOKEN);
        localStorage.removeItem(CONFIG.STORAGE_KEYS.USER_DATA);
    }
    
    async request(endpoint, options = {}, retryWithoutAuth = false) {
        const url = this.baseURL + endpoint;
        
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };
        
        const token = this.getToken();
        const useAuth = token && !retryWithoutAuth && !this.isPublicEndpoint(endpoint);
        if (useAuth) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        
        try {
            const response = await fetch(url, {
                ...options,
                headers
            });
            
            let data = {};
            const contentType = response.headers.get('content-type') || '';
            if (contentType.includes('application/json')) {
                data = await response.json();
            }
            
            if (!response.ok) {
                if ((response.status === 401 || response.status === 422) && useAuth) {
                    this.clearToken();
                    return this.request(endpoint, options, true);
                }
                
                if (response.status === 401 && endpoint !== CONFIG.ENDPOINTS.REFRESH) {
                    const refreshed = await this.refreshToken();
                    if (refreshed) {
                        return this.request(endpoint, options);
                    }
                    this.clearToken();
                    window.dispatchEvent(new CustomEvent('authExpired'));
                }
                
                throw new APIError(data.error || data.message || 'Request failed', response.status, data);
            }
            
            return data;
        } catch (error) {
            if (error instanceof APIError) {
                throw error;
            }
            throw new APIError(error.message || 'Network error', 0, {});
        }
    }
    
    async refreshToken() {
        const refreshToken = localStorage.getItem(CONFIG.STORAGE_KEYS.REFRESH_TOKEN);
        if (!refreshToken) return false;
        
        try {
            const response = await fetch(this.baseURL + CONFIG.ENDPOINTS.REFRESH, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ refresh_token: refreshToken })
            });
            
            if (response.ok) {
                const data = await response.json();
                this.setToken(data.access_token);
                return true;
            }
        } catch (error) {
            console.error('Token refresh failed:', error);
        }
        
        return false;
    }
    
    async get(endpoint, params = {}) {
        const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
        const query = new URLSearchParams();
        Object.entries(params).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== '') {
                query.append(key, value);
            }
        });
        const queryString = query.toString();
        return this.request(queryString ? `${path}?${queryString}` : path, { method: 'GET' });
    }
    
    async post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    async put(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
    
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }
    
    async login(email, password) {
        const data = await this.post(CONFIG.ENDPOINTS.LOGIN, { email, password });
        if (data.access_token) {
            this.setToken(data.access_token);
            localStorage.setItem(CONFIG.STORAGE_KEYS.REFRESH_TOKEN, data.refresh_token);
            localStorage.setItem(CONFIG.STORAGE_KEYS.USER_DATA, JSON.stringify(data.user));
        }
        return data;
    }
    
    async signup(userData) {
        const data = await this.post(CONFIG.ENDPOINTS.SIGNUP, userData);
        if (data.access_token) {
            this.setToken(data.access_token);
            localStorage.setItem(CONFIG.STORAGE_KEYS.REFRESH_TOKEN, data.refresh_token);
            localStorage.setItem(CONFIG.STORAGE_KEYS.USER_DATA, JSON.stringify(data.user));
        }
        return data;
    }
    
    async logout() {
        try {
            await this.post(CONFIG.ENDPOINTS.LOGOUT);
        } catch (error) {
            // Ignore logout errors
        }
        this.clearToken();
    }
    
    async getCurrentUser() {
        return this.get(CONFIG.ENDPOINTS.ME);
    }
    
    async searchFlights(params) {
        return this.post(CONFIG.ENDPOINTS.FLIGHT_SEARCH, params);
    }
    
    async getFlight(flightId, travelClass = 'economy') {
        return this.get(`${CONFIG.ENDPOINTS.FLIGHT_DETAIL}/${flightId}`, { class: travelClass });
    }
    
    async getFlightStatus(flightNumber) {
        return this.get(`${CONFIG.ENDPOINTS.FLIGHT_STATUS}/${flightNumber}`);
    }
    
    async getAirports(search = '') {
        return this.get(CONFIG.ENDPOINTS.AIRPORTS, { search });
    }
    
    async getAirlines() {
        return this.get(CONFIG.ENDPOINTS.AIRLINES);
    }
    
    async getPricePrediction(params) {
        return this.post(CONFIG.ENDPOINTS.PRICE_PREDICTION, params);
    }
    
    async getSeatMap(flightId, travelClass = 'economy') {
        return this.get(`${CONFIG.ENDPOINTS.SEAT_MAP}/${flightId}`, { class: travelClass });
    }
    
    async createBooking(bookingData) {
        return this.post(CONFIG.ENDPOINTS.BOOKING_CREATE, bookingData);
    }
    
    async createGuestBooking(bookingData) {
        return this.post(CONFIG.ENDPOINTS.BOOKING_GUEST_CREATE, bookingData);
    }
    
    async getBookings(params = {}) {
        return this.get(CONFIG.ENDPOINTS.BOOKINGS, params);
    }
    
    async getBooking(bookingReference) {
        return this.get(`${CONFIG.ENDPOINTS.BOOKING_DETAIL}/${bookingReference}`);
    }
    
    async cancelBooking(bookingReference, reason = '') {
        return this.post(`${CONFIG.ENDPOINTS.BOOKING_CANCEL}/${bookingReference}`, { reason });
    }
    
    async rescheduleBooking(bookingReference, newFlightId) {
        return this.post(`${CONFIG.ENDPOINTS.BOOKING_RESCHEDULE}/${bookingReference}`, { new_flight_id: newFlightId });
    }
    
    async createChatSession() {
        return this.post(CONFIG.ENDPOINTS.CHATBOT_SESSION, {});
    }
    
    async sendMessage(sessionId, message) {
        return this.post(CONFIG.ENDPOINTS.CHATBOT_MESSAGE, { session_id: sessionId, message });
    }
    
    async getChatHistory(sessionId) {
        return this.get(`${CONFIG.ENDPOINTS.CHATBOT_HISTORY}/${sessionId}`);
    }
    
    async getQuickActions() {
        return this.get(CONFIG.ENDPOINTS.QUICK_ACTIONS);
    }
    
    async getUserProfile() {
        return this.get(CONFIG.ENDPOINTS.USER_PROFILE);
    }
    
    async updateUserProfile(profileData) {
        return this.put(CONFIG.ENDPOINTS.USER_PROFILE, profileData);
    }
    
    async getUserPreferences() {
        return this.get(CONFIG.ENDPOINTS.USER_PREFERENCES);
    }
    
    async updateUserPreferences(preferences) {
        return this.put(CONFIG.ENDPOINTS.USER_PREFERENCES, preferences);
    }
    
    async getSearchHistory(page = 1, perPage = 20) {
        return this.get(CONFIG.ENDPOINTS.SEARCH_HISTORY, { page, per_page: perPage });
    }
    
    async createPriceAlert(alertData) {
        return this.post(CONFIG.ENDPOINTS.PRICE_ALERTS, alertData);
    }
    
    async getPriceAlerts() {
        return this.get(CONFIG.ENDPOINTS.PRICE_ALERTS);
    }
    
    async deletePriceAlert(alertId) {
        return this.delete(`${CONFIG.ENDPOINTS.PRICE_ALERTS}/${alertId}`);
    }
    
    async getLoyaltyInfo() {
        return this.get(CONFIG.ENDPOINTS.LOYALTY);
    }
    
    async getUserDashboard() {
        return this.get(CONFIG.ENDPOINTS.DASHBOARD);
    }
    
    async getPersonalizedRecommendations() {
        return this.get(CONFIG.ENDPOINTS.RECOMMENDATIONS);
    }
    
    async getTrendingFlights() {
        return this.get(CONFIG.ENDPOINTS.TRENDING);
    }
    
    async getDeals() {
        return this.get(CONFIG.ENDPOINTS.DEALS);
    }
    
    async explainRecommendation(flightId) {
        return this.get(`${CONFIG.ENDPOINTS.EXPLAIN}/${flightId}`);
    }
    
    async searchHotels(params) {
        return this.post(CONFIG.ENDPOINTS.HOTEL_SEARCH, params);
    }
    
    async getHotel(hotelId) {
        return this.get(`${CONFIG.ENDPOINTS.HOTEL_DETAIL}/${hotelId}`);
    }
    
    async searchCars(params) {
        return this.post(CONFIG.ENDPOINTS.CAR_SEARCH, params);
    }
    
    async getCar(carId) {
        return this.get(`${CONFIG.ENDPOINTS.CAR_DETAIL}/${carId}`);
    }
    
    async getWeather(city) {
        return this.get(`${CONFIG.ENDPOINTS.WEATHER}/${city}`);
    }
    
    async convertCurrency(amount, from, to) {
        return this.post(CONFIG.ENDPOINTS.CURRENCY_CONVERT, { amount, from, to });
    }
    
    async getDestinationGuide(city) {
        return this.get(`${CONFIG.ENDPOINTS.DESTINATION_GUIDE}/${city}`);
    }
    
    async getTravelAdvisory(country) {
        return this.get(`${CONFIG.ENDPOINTS.TRAVEL_ADVISORY}/${country}`);
    }
    
    async calculateTripCost(params) {
        return this.post(CONFIG.ENDPOINTS.TRIP_COST, params);
    }
}

class APIError extends Error {
    constructor(message, status, data) {
        super(message);
        this.name = 'APIError';
        this.status = status;
        this.data = data;
    }
}

const api = new APIService();

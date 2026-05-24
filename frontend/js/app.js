// Main Application JavaScript

// App State
const state = {
    user: null,
    isAuthenticated: false,
    searchResults: [],
    currentSearch: {},
    darkMode: false,
    chatSession: null,
    pendingFlightId: null
};

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

function initApp() {
    // Check for stored user data
    checkAuth();
    
    // Initialize dark mode
    initDarkMode();
    
    // Initialize event listeners
    initEventListeners();
    
    // Load initial data
    loadInitialData();
    
    // Set default dates and sample route
    setDefaultDates();
    setDefaultRoute();
}

// Check authentication status
function checkAuth() {
    const token = localStorage.getItem(CONFIG.STORAGE_KEYS.AUTH_TOKEN);
    const userData = localStorage.getItem(CONFIG.STORAGE_KEYS.USER_DATA);
    
    if (token && userData) {
        try {
            state.user = JSON.parse(userData);
            state.isAuthenticated = true;
            updateUserUI();
        } catch (error) {
            api.clearToken();
        }
    }
}

// Initialize dark mode
function initDarkMode() {
    const darkMode = localStorage.getItem(CONFIG.STORAGE_KEYS.DARK_MODE) === 'true';
    state.darkMode = darkMode;
    
    if (darkMode) {
        document.body.setAttribute('data-theme', 'dark');
        updateThemeIcon(true);
    }
}

// Toggle dark mode
function toggleDarkMode() {
    state.darkMode = !state.darkMode;
    document.body.setAttribute('data-theme', state.darkMode ? 'dark' : 'light');
    localStorage.setItem(CONFIG.STORAGE_KEYS.DARK_MODE, state.darkMode);
    updateThemeIcon(state.darkMode);
}

function updateThemeIcon(isDark) {
    const themeToggle = document.getElementById('theme-toggle');
    themeToggle.innerHTML = isDark ? '<i class="fas fa-sun"></i>' : '<i class="fas fa-moon"></i>';
}

// Initialize event listeners
function initEventListeners() {
    // Theme toggle
    document.getElementById('theme-toggle').addEventListener('click', toggleDarkMode);
    
    // User menu
    document.getElementById('user-btn').addEventListener('click', toggleUserMenu);
    
    // Close dropdowns on outside click
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.user-menu')) {
            document.getElementById('user-dropdown').classList.remove('show');
        }
    });
    
    // Search tabs
    document.querySelectorAll('.search-tab').forEach(tab => {
        tab.addEventListener('click', () => switchSearchTab(tab.dataset.tab));
    });
    
    // Trip type selector
    document.querySelectorAll('input[name="trip-type"]').forEach(radio => {
        radio.addEventListener('change', handleTripTypeChange);
    });
    
    // Advanced toggle
    document.getElementById('advanced-toggle').addEventListener('click', toggleAdvancedOptions);
    
    // Swap button
    document.getElementById('swap-btn').addEventListener('click', swapLocations);
    
    // Search button
    document.getElementById('search-btn').addEventListener('click', handleFlightSearch);
    document.getElementById('hotel-search-btn').addEventListener('click', handleHotelSearch);
    document.getElementById('car-search-btn').addEventListener('click', handleCarSearch);
    
    // Autocomplete
    initAutocomplete();
    
    // Sort control
    document.getElementById('sort-by').addEventListener('change', handleSort);
    
    // View toggle
    document.querySelectorAll('.view-btn').forEach(btn => {
        btn.addEventListener('click', () => switchView(btn.dataset.view));
    });
    
    // Scroll behavior
    window.addEventListener('scroll', handleScroll);
    
    // Close modals with Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeAllModals();
        }
    });
    
    // Auth expired event
    window.addEventListener('authExpired', () => {
        state.user = null;
        state.isAuthenticated = false;
        updateUserUI();
        showToast('Session expired. Please login again.', 'warning');
    });
}

// Set default dates
function setDefaultDates() {
    const today = new Date();
    const departure = new Date(today);
    departure.setDate(departure.getDate() + 7);
    
    const returnDate = new Date(departure);
    returnDate.setDate(returnDate.getDate() + 7);
    
    document.getElementById('departure-date').value = formatDateForInput(departure);
    document.getElementById('return-date').value = formatDateForInput(returnDate);
    document.getElementById('check-in-date').value = formatDateForInput(departure);
    document.getElementById('check-out-date').value = formatDateForInput(returnDate);
    document.getElementById('pickup-date').value = formatDateForInput(departure);
    document.getElementById('dropoff-date').value = formatDateForInput(returnDate);
}

function formatDateForInput(date) {
    return date.toISOString().split('T')[0];
}

function setDefaultRoute() {
    const origin = document.getElementById('origin');
    const destination = document.getElementById('destination');
    const carCity = document.getElementById('car-pickup-city');
    if (origin && !origin.value) origin.value = 'DEL';
    if (destination && !destination.value) destination.value = 'JFK';
    if (carCity && !carCity.value) carCity.value = 'New York';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text == null ? '' : String(text);
    return div.innerHTML;
}

// Map city names to IATA airport codes
const CITY_TO_AIRPORT = {
    'delhi': 'DEL', 'new delhi': 'DEL',
    'mumbai': 'BOM', 'bombay': 'BOM',
    'bangalore': 'BLR', 'bengaluru': 'BLR',
    'chennai': 'MAA', 'kolkata': 'CCU',
    'new york': 'JFK', 'nyc': 'JFK', 'newyork': 'JFK',
    'los angeles': 'LAX', 'la': 'LAX', 'losangeles': 'LAX',
    'london': 'LHR', 'lon': 'LHR',
    'paris': 'CDG', 'dubai': 'DXB', 'singapore': 'SIN',
    'sydney': 'SYD', 'tokyo': 'NRT',
    'san francisco': 'SFO', 'sf': 'SFO', 'sanfrancisco': 'SFO',
    'chicago': 'ORD', 'chi': 'ORD',
    'boston': 'BOS', 'seattle': 'SEA', 'miami': 'MIA',
    'frankfurt': 'FRA', 'amsterdam': 'AMS',
    'hong kong': 'HKG', 'bangkok': 'BKK',
    'toronto': 'YYZ', 'vancouver': 'YVR', 'madrid': 'MAD', 'rome': 'FCO'
};

function normalizeAirportCode(input) {
    const trimmed = (input || '').trim();
    if (!trimmed) return '';
    if (/^[A-Za-z]{3}$/.test(trimmed)) {
        return trimmed.toUpperCase();
    }
    return CITY_TO_AIRPORT[trimmed.toLowerCase()] || trimmed.toUpperCase();
}

// Load initial data
async function loadInitialData() {
    try {
        await verifyApiConnection();
        await loadDestinations();
        await loadDeals();
        await loadPopularHotels();
        await loadPopularCars();
        await loadPopularRoutes();
    } catch (error) {
        console.error('Failed to load initial data:', error);
    }
}

async function verifyApiConnection() {
    if (window.location.protocol === 'file:') {
        showToast('Open http://localhost:5001/ in your browser (not the HTML file)', 'warning');
        return;
    }
    try {
        const res = await fetch(`${CONFIG.API_BASE_URL}/health`);
        if (!res.ok) throw new Error('API offline');
    } catch (e) {
        showToast('Backend not running. Start: cd backend && python3 run.py', 'error');
    }
}

// Toggle user menu
function toggleUserMenu(e) {
    e.stopPropagation();
    document.getElementById('user-dropdown').classList.toggle('show');
}

// Update user UI
function updateUserUI() {
    const userName = document.getElementById('user-name');
    const loggedOutMenu = document.getElementById('logged-out-menu');
    const loggedInMenu = document.getElementById('logged-in-menu');
    
    if (state.isAuthenticated && state.user) {
        userName.textContent = state.user.first_name || 'User';
        loggedOutMenu.style.display = 'none';
        loggedInMenu.style.display = 'block';
    } else {
        userName.textContent = 'Sign In';
        loggedOutMenu.style.display = 'block';
        loggedInMenu.style.display = 'none';
    }
}

// Switch search tab
function switchSearchTab(tab) {
    // Update active tab
    document.querySelectorAll('.search-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
    
    // Show corresponding form
    document.getElementById('flight-search-form').style.display = tab === 'flights' ? 'block' : 'none';
    document.getElementById('hotel-search-form').style.display = tab === 'hotels' ? 'block' : 'none';
    document.getElementById('car-search-form').style.display = tab === 'cars' ? 'block' : 'none';
}

// Handle trip type change
function handleTripTypeChange(e) {
    const returnDateGroup = document.querySelector('.return-date-group');
    
    if (e.target.value === 'one-way') {
        returnDateGroup.style.display = 'none';
    } else {
        returnDateGroup.style.display = 'block';
    }
}

// Toggle advanced options
function toggleAdvancedOptions() {
    const filters = document.getElementById('advanced-filters');
    filters.style.display = filters.style.display === 'none' ? 'block' : 'none';
}

// Swap locations
function swapLocations() {
    const origin = document.getElementById('origin');
    const destination = document.getElementById('destination');
    
    const temp = origin.value;
    origin.value = destination.value;
    destination.value = temp;
}

// Initialize autocomplete
function initAutocomplete() {
    const originInput = document.getElementById('origin');
    const destinationInput = document.getElementById('destination');
    
    let debounceTimer;
    
    [originInput, destinationInput].forEach((input, index) => {
        const dropdownId = index === 0 ? 'origin-dropdown' : 'destination-dropdown';
        const dropdown = document.getElementById(dropdownId);
        
        input.addEventListener('input', (e) => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => {
                searchAirports(e.target.value, dropdown);
            }, CONFIG.TIMEOUTS.AUTOCOMPLETE_DELAY);
        });
        
        input.addEventListener('focus', () => {
            if (input.value.length >= 2) {
                dropdown.classList.add('show');
            }
        });
        
        document.addEventListener('click', (e) => {
            if (!e.target.closest(`#${input.id}`) && !e.target.closest(`#${dropdownId}`)) {
                dropdown.classList.remove('show');
            }
        });
    });
}

// Search airports
async function searchAirports(query, dropdown) {
    if (query.length < 2) {
        dropdown.classList.remove('show');
        return;
    }
    
    try {
        const data = await api.getAirports(query);
        
        if (data.airports && data.airports.length > 0) {
            dropdown.innerHTML = data.airports.map(airport => `
                <div class="autocomplete-item" onclick="selectAirport('${airport.code}', '${airport.city} - ${airport.name}', '${dropdown.id}')">
                    <strong>${airport.code}</strong> - ${airport.city}, ${airport.country}
                    <br><small>${airport.name}</small>
                </div>
            `).join('');
            dropdown.classList.add('show');
        } else {
            dropdown.innerHTML = '<div class="autocomplete-item">No airports found</div>';
            dropdown.classList.add('show');
        }
    } catch (error) {
        console.error('Airport search failed:', error);
    }
}

// Select airport from autocomplete
function selectAirport(code, name, dropdownId) {
    const inputId = dropdownId === 'origin-dropdown' ? 'origin' : 'destination';
    document.getElementById(inputId).value = code;
    document.getElementById(dropdownId).classList.remove('show');
}

// Handle flight search
async function handleFlightSearch() {
    const origin = document.getElementById('origin').value;
    const destination = document.getElementById('destination').value;
    const departureDate = document.getElementById('departure-date').value;
    const returnDate = document.getElementById('return-date').value;
    const passengers = document.getElementById('passengers').value;
    const travelClass = document.getElementById('travel-class').value;
    const tripType = document.querySelector('input[name="trip-type"]:checked').value;
    
    // Validate
    if (!origin || !destination || !departureDate) {
        showToast('Please fill in all required fields', 'error');
        return;
    }
    
    // Show loading
    showLoading();
    
    const originCode = normalizeAirportCode(origin);
    const destinationCode = normalizeAirportCode(destination);
    
    if (!/^[A-Z]{3}$/.test(originCode) || !/^[A-Z]{3}$/.test(destinationCode)) {
        showToast('Please enter a valid 3-letter airport code or city name', 'error');
        hideLoading();
        return;
    }
    
    // Search params
    const searchParams = {
        origin: originCode,
        destination: destinationCode,
        departure_date: departureDate,
        passengers: parseInt(passengers),
        travel_class: travelClass,
        flexible_dates: true
    };
    
    if (tripType === 'round-trip' && returnDate) {
        searchParams.return_date = returnDate;
    }
    
    // Advanced options
    const maxStops = document.getElementById('max-stops').value;
    const budgetMax = document.getElementById('budget-max').value;
    const preferredAirline = document.getElementById('preferred-airline').value;
    const flexibleDates = document.getElementById('flexible-dates').checked;
    
    if (maxStops !== 'any') searchParams.max_stops = parseInt(maxStops);
    if (budgetMax) searchParams.budget_max = parseFloat(budgetMax);
    if (preferredAirline) searchParams.preferred_airlines = [preferredAirline];
    if (flexibleDates) {
        searchParams.flexible_dates = true;
    }
    
    try {
        const data = await api.searchFlights(searchParams);
        
        state.searchResults = data.flights;
        state.currentSearch = searchParams;
        
        displayResults(data.flights || [], 'flights');
        showResultsSection();
        
        if (!data.flights?.length) {
            showToast(`No flights found for ${originCode} → ${destinationCode}. Try flexible dates or different cities.`, 'warning');
        }
        
    } catch (error) {
        showToast(error.message || 'Search failed. Please try again.', 'error');
        console.error('Search error:', error);
    } finally {
        hideLoading();
    }
}

// Display search results
function displayResults(results, type) {
    const resultsList = document.getElementById('results-list');
    const resultsTitle = document.getElementById('results-title');
    
    const titles = {
        flights: 'Flight Results',
        hotels: 'Hotel Results',
        cars: 'Car Rental Results'
    };
    resultsTitle.textContent = titles[type] || 'Search Results';
    
    if (!results || results.length === 0) {
        resultsList.innerHTML = `
            <div class="no-results">
                <i class="fas fa-search"></i>
                <h3>No results found</h3>
                <p>Try adjusting your search criteria or enable flexible dates</p>
            </div>
        `;
        return;
    }
    
    if (type === 'flights') {
        resultsList.innerHTML = results.map(flight => createFlightCard(flight)).join('');
    } else if (type === 'hotels') {
        resultsList.innerHTML = results.map(hotel => createHotelCard(hotel)).join('');
    } else if (type === 'cars') {
        resultsList.innerHTML = results.map(car => createCarCard(car)).join('');
    }
}

// Create flight card HTML
function createFlightCard(flight) {
    const departureTime = new Date(flight.departure_time).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    const arrivalTime = new Date(flight.arrival_time).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    const duration = formatDuration(flight.duration_minutes);
    
    return `
        <div class="flight-card" data-flight-id="${flight.id}">
            <div class="flight-card-header">
                <div class="airline-info">
                    <div class="airline-logo">${flight.airline?.code || 'XX'}</div>
                    <div>
                        <div class="airline-name">${flight.airline?.name || 'Airline'}</div>
                        <div class="flight-number">${flight.flight_number}</div>
                    </div>
                </div>
                <div class="price-info">
                    <div class="price">${CONFIG.CURRENCY_SYMBOLS.USD}${flight.price}</div>
                    <div class="price-note">per person</div>
                </div>
            </div>
            
            <div class="flight-route">
                <div class="departure">
                    <div class="time">${departureTime}</div>
                    <div class="airport">${flight.origin?.code || flight.origin_code}</div>
                </div>
                
                <div class="route-line">
                    <div class="duration">${duration}</div>
                    <div class="route-visual">
                        <div class="route-dot"></div>
                        <div class="route-line-bar"></div>
                        <div class="route-dot"></div>
                    </div>
                    <div class="stops-info">${flight.stops === 0 ? 'Non-stop' : `${flight.stops} stop${flight.stops > 1 ? 's' : ''}`}</div>
                </div>
                
                <div class="arrival">
                    <div class="time">${arrivalTime}</div>
                    <div class="airport">${flight.destination?.code || flight.destination_code}</div>
                </div>
            </div>
            
            <div class="flight-card-footer">
                <div class="flight-features">
                    ${flight.airline?.rating ? `<span class="feature-badge"><i class="fas fa-star"></i> ${flight.airline.rating}/5</span>` : ''}
                    ${flight.stops === 0 ? '<span class="feature-badge"><i class="fas fa-check-circle"></i> Direct</span>' : ''}
                    ${flight.available_seats?.economy < 10 ? '<span class="feature-badge"><i class="fas fa-fire"></i> Few seats left</span>' : ''}
                </div>
                <button class="book-btn" onclick="handleBookFlight(${flight.id})">Book Now</button>
            </div>
        </div>
    `;
}

// Format duration
function formatDuration(minutes) {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    return `${hours}h ${mins}m`;
}

// Show results section
function showResultsSection() {
    document.getElementById('results-section').style.display = 'block';
    document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });
}

// Show loading
function showLoading() {
    const resultsList = document.getElementById('results-list');
    resultsList.innerHTML = `
        <div class="loading-skeleton">
            <div class="skeleton-card"></div>
            <div class="skeleton-card"></div>
            <div class="skeleton-card"></div>
        </div>
    `;
}

// Hide loading
function hideLoading() {
    // Loading is replaced by actual results
}

// Handle scroll
function handleScroll() {
    const navbar = document.getElementById('navbar');
    if (window.scrollY > 50) {
        navbar.classList.add('scrolled');
    } else {
        navbar.classList.remove('scrolled');
    }
}

// Handle sort
function handleSort(e) {
    const sortBy = e.target.value;
    let sorted = [...state.searchResults];
    
    switch (sortBy) {
        case 'price':
            sorted.sort((a, b) => a.price - b.price);
            break;
        case 'price-desc':
            sorted.sort((a, b) => b.price - a.price);
            break;
        case 'duration':
            sorted.sort((a, b) => a.duration_minutes - b.duration_minutes);
            break;
        case 'departure':
            sorted.sort((a, b) => new Date(a.departure_time) - new Date(b.departure_time));
            break;
        case 'score':
            sorted.sort((a, b) => (b.score || 0) - (a.score || 0));
            break;
    }
    
    displayResults(sorted, 'flights');
}

// Switch view
function switchView(view) {
    document.querySelectorAll('.view-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelector(`[data-view="${view}"]`).classList.add('active');
    
    const resultsList = document.getElementById('results-list');
    if (view === 'grid') {
        resultsList.style.display = 'grid';
        resultsList.style.gridTemplateColumns = 'repeat(auto-fill, minmax(300px, 1fr))';
    } else {
        resultsList.style.display = 'flex';
        resultsList.style.flexDirection = 'column';
    }
}

// Modal functions
function showLoginModal() {
    closeModal('signup-modal');
    openModal('login-modal');
}

function showSignupModal() {
    closeModal('login-modal');
    openModal('signup-modal');
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('show');
    }
    document.body.style.overflow = '';
}

function closeAllModals() {
    document.querySelectorAll('.modal.show').forEach(m => m.classList.remove('show'));
    document.body.style.overflow = '';
}

function openModal(modalId) {
    closeUserDropdown();
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('show');
        document.body.style.overflow = 'hidden';
    }
}

function handleModalBackdropClick(event, modalId) {
    if (event.target.id === modalId) {
        closeModal(modalId);
    }
}

function closeUserDropdown() {
    document.getElementById('user-dropdown').classList.remove('show');
}

// Handle login
async function handleLogin(e) {
    e.preventDefault();
    
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    
    try {
        const data = await api.login(email, password);
        
        state.user = data.user;
        state.isAuthenticated = true;
        
        updateUserUI();
        closeModal('login-modal');
        showToast('Welcome back!', 'success');
        
        if (state.pendingFlightId) {
            const flightId = state.pendingFlightId;
            state.pendingFlightId = null;
            openBookingModal(flightId);
        }
        
    } catch (error) {
        showToast(error.message || 'Login failed', 'error');
    }
}

async function loginAsDemo() {
    document.getElementById('login-email').value = 'demo@example.com';
    document.getElementById('login-password').value = 'demo123';
    await handleLogin({ preventDefault: () => {} });
}

// Handle signup
async function handleSignup(e) {
    e.preventDefault();
    
    const userData = {
        email: document.getElementById('signup-email').value,
        password: document.getElementById('signup-password').value,
        first_name: document.getElementById('signup-firstname').value,
        last_name: document.getElementById('signup-lastname').value,
        phone: document.getElementById('signup-phone').value
    };
    
    try {
        const data = await api.signup(userData);
        
        state.user = data.user;
        state.isAuthenticated = true;
        
        updateUserUI();
        closeModal('signup-modal');
        showToast('Account created successfully!', 'success');
        
    } catch (error) {
        showToast(error.message || 'Signup failed', 'error');
    }
}

// Logout
async function logout() {
    await api.logout();
    state.user = null;
    state.isAuthenticated = false;
    updateUserUI();
    closeUserDropdown();
    showToast('Logged out successfully', 'info');
}

// Book flight — opens modal; use Confirm Booking (signed in) or Quick Book (Demo)
function handleBookFlight(flightId) {
    state.pendingFlightId = flightId;
    openBookingModal(flightId);
}

// Open booking modal
async function openBookingModal(flightId) {
    const modal = document.getElementById('booking-modal');
    const content = document.getElementById('booking-content');
    
    try {
        const data = await api.getFlight(flightId, state.currentSearch.travel_class || 'economy');
        const flight = data.flight;
        
        const passengerCount = parseInt(state.currentSearch.passengers || document.getElementById('passengers')?.value || 1, 10) || 1;
        const prefill = state.user || {};
        
        content.innerHTML = `
            <div class="booking-flight-summary">
                <h3>${escapeHtml(flight.airline?.name || 'Flight')} - ${escapeHtml(flight.flight_number)}</h3>
                <p>${escapeHtml(flight.origin?.city || flight.origin_code || '')} → ${escapeHtml(flight.destination?.city || flight.destination_code || '')}</p>
                <p class="price">${CONFIG.CURRENCY_SYMBOLS.USD}${flight.price}</p>
            </div>
            
            <form id="passenger-form" onsubmit="return false;">
                <h4>Passenger Details</h4>
                <div id="passenger-forms">
                    ${generatePassengerForms(passengerCount, prefill)}
                </div>
                
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="travel-insurance">
                        Add Travel Insurance ($25 per passenger)
                    </label>
                </div>
                
                <div class="booking-total">
                    <strong>Total: ${CONFIG.CURRENCY_SYMBOLS.USD}${(flight.price * (state.currentSearch.passengers || 1)).toFixed(2)}</strong>
                </div>
                
                <button type="button" class="btn-primary" onclick="processBooking(event, ${flightId})">
                    Confirm Booking
                </button>
                <button type="button" class="btn-secondary" style="margin-top:10px;width:100%" onclick="processGuestBooking(event, ${flightId})">
                    Quick Book (Demo — no login)
                </button>
            </form>
        `;
        
        openModal('booking-modal');
        
    } catch (error) {
        showToast('Failed to load flight details', 'error');
    }
}

// Generate passenger forms
function generatePassengerForms(count, prefill = {}) {
    const n = Math.min(Math.max(parseInt(count, 10) || 1, 1), 5);
    let forms = '';
    for (let i = 0; i < n; i++) {
        const fn = i === 0 ? (prefill.first_name || '') : '';
        const ln = i === 0 ? (prefill.last_name || '') : '';
        forms += `
            <div class="passenger-form">
                <h5>Passenger ${i + 1}</h5>
                <div class="form-row">
                    <div class="form-group">
                        <label>First Name</label>
                        <input type="text" name="first_name_${i}" value="${escapeHtml(fn)}" required>
                    </div>
                    <div class="form-group">
                        <label>Last Name</label>
                        <input type="text" name="last_name_${i}" value="${escapeHtml(ln)}" required>
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>Date of Birth</label>
                        <input type="date" name="dob_${i}" value="1990-01-15" required>
                    </div>
                    <div class="form-group">
                        <label>Passport Number</label>
                        <input type="text" name="passport_${i}" value="P${100000 + i}" required>
                    </div>
                </div>
            </div>
        `;
    }
    return forms;
}

function collectPassengerData() {
    const passengers = [];
    const rawCount = state.currentSearch.passengers || document.getElementById('passengers')?.value || 1;
    const count = Math.min(parseInt(rawCount, 10) || 1, 5);
    
    for (let i = 0; i < count; i++) {
        const first = document.querySelector(`[name="first_name_${i}"]`);
        const last = document.querySelector(`[name="last_name_${i}"]`);
        const dob = document.querySelector(`[name="dob_${i}"]`);
        const passport = document.querySelector(`[name="passport_${i}"]`);
        
        if (!first?.value || !last?.value || !dob?.value || !passport?.value) {
            return { error: `Please fill all fields for passenger ${i + 1}` };
        }
        
        passengers.push({
            first_name: first.value.trim(),
            last_name: last.value.trim(),
            date_of_birth: dob.value,
            passport_number: passport.value.trim()
        });
    }
    
    return { passengers, count };
}

function buildBookingPayload(flightId, passengers) {
    return {
        flight_id: flightId,
        passengers,
        travel_class: state.currentSearch.travel_class || 'economy',
        trip_type: state.currentSearch.return_date ? 'round-trip' : 'one-way',
        travel_insurance: document.getElementById('travel-insurance')?.checked || false,
        payment_method: 'card'
    };
}

async function completeBooking(data) {
    closeModal('booking-modal');
    state.pendingFlightId = null;
    showToast('Booking successful!', 'success');
    setTimeout(() => {
        alert(`Booking confirmed!\nReference: ${data.booking.booking_reference}\nE-Ticket: ${data.e_ticket || 'emailed to you'}`);
    }, 300);
}

// Process booking (logged-in user)
async function processBooking(e, flightId) {
    e.preventDefault();
    
    if (!state.isAuthenticated) {
        showLoginModal();
        showToast('Please sign in first, or use Quick Book (Demo)', 'warning');
        return;
    }
    
    const collected = collectPassengerData();
    if (collected.error) {
        showToast(collected.error, 'error');
        return;
    }
    
    const bookingData = buildBookingPayload(flightId, collected.passengers);
    
    try {
        const data = await api.createBooking(bookingData);
        await completeBooking(data);
    } catch (error) {
        showToast(error.message || 'Booking failed. Try Quick Book (Demo) or sign in again.', 'error');
        console.error('Booking error:', error);
    }
}

// Guest booking (no login required)
async function processGuestBooking(e, flightId) {
    e.preventDefault();
    
    const collected = collectPassengerData();
    if (collected.error) {
        showToast(collected.error, 'error');
        return;
    }
    
    const bookingData = buildBookingPayload(flightId, collected.passengers);
    
    try {
        const data = await api.createGuestBooking(bookingData);
        await completeBooking(data);
    } catch (error) {
        showToast(error.message || 'Booking failed', 'error');
        console.error('Guest booking error:', error);
    }
}

// Load destinations
async function loadDestinations() {
    try {
        const data = await api.get(CONFIG.ENDPOINTS.POPULAR_ROUTES);
        const grid = document.getElementById('destinations-grid');
        
        const destinations = [
            { city: 'New York', image: 'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?auto=format&fit=crop&w=400' },
            { city: 'London', image: 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=400' },
            { city: 'Paris', image: 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=400' },
            { city: 'Dubai', image: 'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=400' },
            { city: 'Singapore', image: 'https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=400' },
            { city: 'Sydney', image: 'https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?auto=format&fit=crop&w=400' }
        ];
        
        grid.innerHTML = destinations.map(dest => `
            <div class="destination-card" onclick="searchDestination('${dest.city}')">
                <img src="${dest.image}" alt="${dest.city}">
                <div class="destination-overlay">
                    <h3>${dest.city}</h3>
                    <p>Explore deals</p>
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Failed to load destinations:', error);
    }
}

// Load deals (flight recommendations)
async function loadDeals() {
    const grid = document.getElementById('deals-grid');
    if (!grid) return;
    
    try {
        const data = await api.getDeals();
        const deals = data.deals || [];
        
        if (deals.length === 0) {
            grid.innerHTML = '<p class="empty-message">No flight deals right now. Try searching DEL → JFK.</p>';
            return;
        }
        
        grid.innerHTML = deals.slice(0, 6).map(deal => {
            const originCode = deal.origin?.code || deal.origin_code || '?';
            const destCode = deal.destination?.code || deal.destination_code || '?';
            const depDate = deal.departure_time
                ? new Date(deal.departure_time).toLocaleDateString()
                : 'Flexible';
            const price = Number(deal.price || 0).toFixed(0);
            const original = Number(deal.original_price || deal.price * 1.2).toFixed(0);
            const discount = Math.round(deal.discount_percent || 15);
            
            return `
                <div class="deal-card flight-deal-card" role="button" tabindex="0"
                     onclick="applyDealSearch('${originCode}', '${destCode}')">
                    <div class="deal-image">
                        <i class="fas fa-plane"></i>
                        <span class="deal-badge">${discount}% OFF</span>
                    </div>
                    <div class="deal-content">
                        <div class="deal-route">${escapeHtml(originCode)} → ${escapeHtml(destCode)}</div>
                        <div class="deal-date">${escapeHtml(depDate)}</div>
                        <div class="deal-price">
                            <span class="current">${CONFIG.CURRENCY_SYMBOLS.USD}${price}</span>
                            <span class="original">${CONFIG.CURRENCY_SYMBOLS.USD}${original}</span>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Failed to load deals:', error);
        grid.innerHTML = '<p class="empty-message">Could not load flight deals. Refresh the page.</p>';
    }
}

function applyDealSearch(origin, destination) {
    document.getElementById('origin').value = origin;
    document.getElementById('destination').value = destination;
    document.getElementById('flexible-dates').checked = true;
    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
    handleFlightSearch();
}

// Load popular routes
async function loadPopularRoutes() {
    // Destinations section covers popular routes
}

async function loadPopularHotels() {
    try {
        const data = await api.get(CONFIG.ENDPOINTS.POPULAR_HOTELS);
        const grid = document.getElementById('hotels-grid');
        if (!grid) return;
        
        const hotels = data.hotels || [];
        if (hotels.length === 0) {
            grid.innerHTML = '<p class="empty-message">No hotel recommendations available.</p>';
            return;
        }
        
        grid.innerHTML = hotels.slice(0, 6).map(hotel => `
            <div class="deal-card hotel-card" onclick="prefillHotelSearch(${JSON.stringify(hotel.city)})">
                <div class="deal-image">
                    <i class="fas fa-hotel"></i>
                    <span class="deal-badge">${hotel.star_rating || 4}★</span>
                </div>
                <div class="deal-content">
                    <div class="deal-route">${hotel.name}</div>
                    <div class="deal-date">${hotel.city}, ${hotel.country}</div>
                    <div class="deal-price">
                        <span class="current">${CONFIG.CURRENCY_SYMBOLS.USD}${hotel.price_per_night}/night</span>
                        <span class="original">Rating ${hotel.rating}/5</span>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Failed to load hotels:', error);
        const grid = document.getElementById('hotels-grid');
        if (grid) grid.innerHTML = '<p class="empty-message">Could not load hotel recommendations.</p>';
    }
}

async function loadPopularCars() {
    const grid = document.getElementById('cars-grid');
    if (!grid) return;
    
    try {
        const data = await api.get(CONFIG.ENDPOINTS.POPULAR_CARS);
        const cars = data.cars || [];
        
        if (cars.length === 0) {
            grid.innerHTML = '<p class="empty-message">No car recommendations available.</p>';
            return;
        }
        
        grid.innerHTML = cars.slice(0, 6).map(car => `
            <div class="deal-card car-card" onclick="prefillCarSearch(${JSON.stringify(car.pickup_city)})">
                <div class="deal-image">
                    <i class="fas fa-car"></i>
                    <span class="deal-badge">${escapeHtml(car.car_type || 'car')}</span>
                </div>
                <div class="deal-content">
                    <div class="deal-route">${escapeHtml(car.name)}</div>
                    <div class="deal-date">${escapeHtml(car.pickup_city)}</div>
                    <div class="deal-price">
                        <span class="current">${CONFIG.CURRENCY_SYMBOLS.USD}${car.price_per_day}/day</span>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Failed to load cars:', error);
        grid.innerHTML = '<p class="empty-message">Could not load car recommendations. Refresh the page.</p>';
    }
}

function createHotelCard(hotel) {
    return `
        <div class="flight-card hotel-result-card">
            <div class="flight-card-header">
                <div class="airline-info">
                    <div class="airline-logo"><i class="fas fa-hotel"></i></div>
                    <div>
                        <div class="airline-name">${hotel.name}</div>
                        <div class="flight-number">${hotel.city}, ${hotel.country}</div>
                    </div>
                </div>
                <div class="price-info">
                    <div class="price">${CONFIG.CURRENCY_SYMBOLS.USD}${hotel.price_per_night}</div>
                    <div class="price-note">per night</div>
                </div>
            </div>
            <div class="flight-card-footer">
                <div class="flight-features">
                    <span class="feature-badge"><i class="fas fa-star"></i> ${hotel.rating}/5</span>
                    <span class="feature-badge">${hotel.star_rating} stars</span>
                    <span class="feature-badge">${hotel.available_rooms} rooms left</span>
                </div>
            </div>
        </div>
    `;
}

function createCarCard(car) {
    return `
        <div class="flight-card car-result-card">
            <div class="flight-card-header">
                <div class="airline-info">
                    <div class="airline-logo"><i class="fas fa-car"></i></div>
                    <div>
                        <div class="airline-name">${car.name}</div>
                        <div class="flight-number">${car.make} ${car.model} · ${car.pickup_city}</div>
                    </div>
                </div>
                <div class="price-info">
                    <div class="price">${CONFIG.CURRENCY_SYMBOLS.USD}${car.price_per_day}</div>
                    <div class="price-note">per day</div>
                </div>
            </div>
            <div class="flight-card-footer">
                <div class="flight-features">
                    <span class="feature-badge">${car.car_type}</span>
                    <span class="feature-badge">${car.seats} seats</span>
                    <span class="feature-badge">${car.transmission}</span>
                </div>
            </div>
        </div>
    `;
}

function prefillHotelSearch(city) {
    switchSearchTab('hotels');
    document.getElementById('hotel-city').value = city;
    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
}

function prefillCarSearch(city) {
    switchSearchTab('cars');
    document.getElementById('car-pickup-city').value = city;
    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
}

// Search destination
function searchDestination(city) {
    const cityToCode = {
        'New York': 'JFK',
        'London': 'LHR',
        'Paris': 'CDG',
        'Dubai': 'DXB',
        'Singapore': 'SIN',
        'Sydney': 'SYD'
    };
    
    document.getElementById('destination').value = cityToCode[city] || city;
    document.getElementById('origin').focus();
    
    // Scroll to search form
    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
}

// Toast notification
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icon = {
        success: 'check-circle',
        error: 'exclamation-circle',
        warning: 'exclamation-triangle',
        info: 'info-circle'
    }[type];
    
    toast.innerHTML = `
        <i class="fas fa-${icon}"></i>
        <span>${message}</span>
    `;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, CONFIG.TIMEOUTS.TOAST_DURATION);
}

// Handle hotel search
async function handleHotelSearch() {
    const city = document.getElementById('hotel-city').value.trim();
    const checkIn = document.getElementById('check-in-date').value;
    const checkOut = document.getElementById('check-out-date').value;
    const guests = document.getElementById('guests')?.value || 2;
    const rooms = 1;
    
    if (!city) {
        showToast('Please enter a city', 'error');
        return;
    }
    
    showLoading();
    
    try {
        const data = await api.searchHotels({
            city,
            check_in_date: checkIn,
            check_out_date: checkOut,
            guests: parseInt(guests, 10),
            rooms: parseInt(rooms, 10)
        });
        
        displayResults(data.hotels, 'hotels');
        showResultsSection();
        
        if (!data.hotels?.length) {
            showToast('No hotels found for this city', 'warning');
        }
    } catch (error) {
        showToast('Hotel search failed. Is the backend running?', 'error');
        console.error('Hotel search error:', error);
    } finally {
        hideLoading();
    }
}

// Handle car search
async function handleCarSearch() {
    const pickupCity = document.getElementById('car-pickup-city').value.trim();
    const pickupDate = document.getElementById('pickup-date').value;
    const dropoffDate = document.getElementById('dropoff-date').value;
    const carType = document.getElementById('car-type').value;
    
    if (!pickupCity) {
        showToast('Please enter a pickup city (e.g. New York, Delhi, London)', 'error');
        return;
    }
    
    switchSearchTab('cars');
    showLoading();
    
    try {
        const params = {
            pickup_city: pickupCity,
            pickup_date: pickupDate,
            dropoff_date: dropoffDate
        };
        if (carType) params.car_type = carType;
        
        const data = await api.searchCars(params);
        
        displayResults(data.cars, 'cars');
        showResultsSection();
        
        if (!data.cars?.length) {
            showToast('No cars found for this city', 'warning');
        }
    } catch (error) {
        showToast('Car search failed. Is the backend running?', 'error');
        console.error('Car search error:', error);
    } finally {
        hideLoading();
    }
}

// Apply filters
function applyFilters() {
    handleFlightSearch();
}

// --- Profile, Bookings, Dashboard ---

function requireAuth(actionName) {
    if (!state.isAuthenticated) {
        showLoginModal();
        showToast(`Please sign in to view ${actionName}`, 'warning');
        return false;
    }
    return true;
}

async function showProfile() {
    closeUserDropdown();
    if (!requireAuth('your profile')) return;
    
    const content = document.getElementById('profile-content');
    content.innerHTML = '<p>Loading profile...</p>';
    openModal('profile-modal');
    
    try {
        const data = await api.getUserProfile();
        const u = data.user || state.user || {};
        const prefs = u.preferences || {};
        
        content.innerHTML = `
            <div class="profile-details">
                <p><strong>Name:</strong> ${escapeHtml(u.first_name || '')} ${escapeHtml(u.last_name || '')}</p>
                <p><strong>Email:</strong> ${escapeHtml(u.email || '')}</p>
                <p><strong>Phone:</strong> ${escapeHtml(u.phone || '—')}</p>
                <p><strong>Home airport:</strong> ${escapeHtml(prefs.home_airport || '—')}</p>
                <p><strong>Preferred class:</strong> ${escapeHtml(prefs.preferred_class || 'economy')}</p>
                <p><strong>Loyalty points:</strong> ${u.loyalty_points ?? 0}</p>
                <p><strong>Membership:</strong> ${escapeHtml(u.membership_tier || 'bronze')}</p>
            </div>
            <form id="profile-edit-form" style="margin-top:20px" onsubmit="saveProfile(event)">
                <h4>Update profile</h4>
                <div class="form-group">
                    <label>First name</label>
                    <input type="text" id="profile-firstname" value="${escapeHtml(u.first_name || '')}" required>
                </div>
                <div class="form-group">
                    <label>Last name</label>
                    <input type="text" id="profile-lastname" value="${escapeHtml(u.last_name || '')}" required>
                </div>
                <div class="form-group">
                    <label>Phone</label>
                    <input type="text" id="profile-phone" value="${escapeHtml(u.phone || '')}">
                </div>
                <div class="form-group">
                    <label>Home airport (code)</label>
                    <input type="text" id="profile-home-airport" value="${escapeHtml(prefs.home_airport || '')}" maxlength="3">
                </div>
                <button type="submit" class="btn-primary">Save changes</button>
            </form>
        `;
    } catch (error) {
        content.innerHTML = `<p class="empty-message">Could not load profile: ${escapeHtml(error.message)}</p>`;
    }
}

async function saveProfile(e) {
    e.preventDefault();
    try {
        const data = await api.updateUserProfile({
            first_name: document.getElementById('profile-firstname').value,
            last_name: document.getElementById('profile-lastname').value,
            phone: document.getElementById('profile-phone').value,
            home_airport: document.getElementById('profile-home-airport').value.toUpperCase()
        });
        state.user = data.user;
        localStorage.setItem(CONFIG.STORAGE_KEYS.USER_DATA, JSON.stringify(data.user));
        updateUserUI();
        showToast('Profile updated', 'success');
        showProfile();
    } catch (error) {
        showToast(error.message || 'Update failed', 'error');
    }
}

async function showBookings() {
    closeUserDropdown();
    if (!requireAuth('your bookings')) return;
    
    const content = document.getElementById('bookings-list-content');
    content.innerHTML = '<p>Loading bookings...</p>';
    openModal('bookings-modal');
    
    try {
        const data = await api.getBookings();
        const bookings = data.bookings || [];
        
        if (bookings.length === 0) {
            content.innerHTML = `
                <p class="empty-message">You have no bookings yet.</p>
                <p>Search for a flight and click <strong>Book Now</strong> to get started.</p>
            `;
            return;
        }
        
        content.innerHTML = bookings.map(b => {
            const f = b.flight || {};
            const route = f.origin && f.destination
                ? `${f.origin.code || '?'} → ${f.destination.code || '?'}`
                : 'Flight';
            const date = f.departure_time
                ? new Date(f.departure_time).toLocaleString()
                : '';
            return `
                <div class="flight-card" style="margin-bottom:16px">
                    <div class="flight-card-header">
                        <div>
                            <strong>${escapeHtml(b.booking_reference)}</strong>
                            <span class="feature-badge">${escapeHtml(b.status || 'confirmed')}</span>
                        </div>
                        <div class="price">${CONFIG.CURRENCY_SYMBOLS.USD}${b.total_price}</div>
                    </div>
                    <p>${escapeHtml(route)} · ${escapeHtml(f.flight_number || '')}</p>
                    <p>${escapeHtml(date)} · ${escapeHtml(b.travel_class || '')}</p>
                </div>
            `;
        }).join('');
    } catch (error) {
        content.innerHTML = `<p class="empty-message">Could not load bookings: ${escapeHtml(error.message)}. Try signing in again.</p>`;
    }
}

async function showDashboard() {
    closeUserDropdown();
    if (!requireAuth('dashboard')) return;
    
    const content = document.getElementById('dashboard-content');
    content.innerHTML = '<p>Loading dashboard...</p>';
    openModal('dashboard-modal');
    
    try {
        const data = await api.getUserDashboard();
        const loyalty = data.loyalty || {};
        const recent = data.recent_bookings || [];
        
        content.innerHTML = `
            <div class="profile-details">
                <p><strong>Total bookings:</strong> ${recent.length}</p>
                <p><strong>Loyalty points:</strong> ${loyalty.points ?? 0}</p>
                <p><strong>Tier:</strong> ${escapeHtml(loyalty.tier || 'bronze')}</p>
                <p><strong>Active price alerts:</strong> ${data.active_alerts ?? 0}</p>
            </div>
            <h4 style="margin-top:20px">Recent activity</h4>
            ${recent.length ? recent.slice(0, 5).map(b => `
                <div class="feature-badge" style="display:block;margin:8px 0;padding:12px">
                    ${escapeHtml(b.booking_reference || 'Booking')} — ${CONFIG.CURRENCY_SYMBOLS.USD}${b.total_price || '—'}
                </div>
            `).join('') : '<p>No recent bookings.</p>'}
            <button type="button" class="btn-primary" style="margin-top:16px" onclick="closeModal('dashboard-modal'); showBookings();">
                View all bookings
            </button>
        `;
    } catch (error) {
        try {
            const loyalty = await api.getLoyaltyInfo();
            content.innerHTML = `
                <div class="profile-details">
                    <p><strong>Loyalty points:</strong> ${loyalty.points ?? 0}</p>
                    <p><strong>Tier:</strong> ${escapeHtml(loyalty.tier || 'bronze')}</p>
                </div>
                <button type="button" class="btn-primary" style="margin-top:16px" onclick="closeModal('dashboard-modal'); showBookings();">View my bookings</button>
            `;
        } catch (e2) {
            content.innerHTML = `<p class="empty-message">Could not load dashboard: ${escapeHtml(error.message)}</p>`;
        }
    }
}

/** Fill main search from chatbot route suggestion */
function searchFromChatbot(origin, destination) {
    if (origin) document.getElementById('origin').value = origin;
    if (destination) document.getElementById('destination').value = destination;
    document.getElementById('flexible-dates').checked = true;
    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
    handleFlightSearch();
}

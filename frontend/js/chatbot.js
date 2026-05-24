// Enhanced Chatbot Module

class Chatbot {
    constructor() {
        this.sessionId = null;
        this.isOpen = false;
        this.isListening = false;
        this.recognition = null;
        this.initialized = false;
    }

    init() {
        if (this.initialized) return;
        this.initialized = true;

        const toggle = document.getElementById('chatbot-toggle');
        const closeBtn = document.getElementById('chatbot-close');
        const sendBtn = document.getElementById('send-btn');
        const voiceBtn = document.getElementById('voice-btn');
        const input = document.getElementById('chatbot-input');

        if (!toggle || !sendBtn || !input) {
            console.error('Chatbot UI elements not found');
            return;
        }

        this.createSession();
        this.loadQuickActions();

        toggle.addEventListener('click', () => this.toggle());
        closeBtn?.addEventListener('click', () => this.close());
        sendBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.sendMessage();
        });
        voiceBtn?.addEventListener('click', (e) => {
            e.preventDefault();
            this.toggleVoice();
        });

        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        this.initSpeechRecognition();
    }

    async loadQuickActions() {
        const container = document.getElementById('chatbot-quick-actions');
        if (!container) return;
        try {
            const data = await api.getQuickActions();
            const actions = data.actions || [];
            container.innerHTML = actions.map(a => `
                <button type="button" class="quick-action" data-prompt="${escapeAttr(a.prompt)}">
                    <i class="fas fa-${a.icon || 'comment'}"></i> ${escapeHtml(a.label)}
                </button>
            `).join('');
            container.querySelectorAll('.quick-action').forEach(btn => {
                btn.addEventListener('click', () => {
                    this.sendMessage(btn.dataset.prompt);
                });
            });
        } catch (e) {
            console.warn('Quick actions load failed', e);
        }
    }

    async createSession() {
        try {
            const data = await api.createChatSession();
            this.sessionId = data.session_id;
        } catch (error) {
            console.error('Failed to create chat session:', error);
            this.sessionId = null;
        }
    }

    async ensureSession() {
        if (!this.sessionId) await this.createSession();
        return Boolean(this.sessionId);
    }

    toggle() {
        this.isOpen ? this.close() : this.open();
    }

    open() {
        document.getElementById('chatbot-window').style.display = 'flex';
        document.getElementById('chatbot-toggle').innerHTML = '<i class="fas fa-times"></i>';
        this.isOpen = true;
        document.getElementById('chatbot-input')?.focus();
    }

    close() {
        document.getElementById('chatbot-window').style.display = 'none';
        document.getElementById('chatbot-toggle').innerHTML = '<i class="fas fa-comments"></i>';
        this.isOpen = false;
    }

    async sendMessage(message = null) {
        const input = document.getElementById('chatbot-input');
        const text = (message || input?.value || '').trim();
        if (!text) return;

        if (!this.isOpen) this.open();

        this.addMessage(text, 'user');
        if (input) input.value = '';
        this.showTyping();

        try {
            if (!(await this.ensureSession())) {
                throw new Error('Could not start chat session');
            }

            const data = await api.sendMessage(this.sessionId, text);
            this.hideTyping();
            this.addBotResponse(data);
        } catch (error) {
            this.hideTyping();
            console.error('Chatbot error:', error);
            const detail = error.message || 'Unknown error';
            if (window.location.protocol === 'file:') {
                this.addMessage('Please open the app at http://localhost:5001/ (not as a local HTML file).', 'bot');
            } else {
                this.addMessage(`Sorry, I could not reach the server (${detail}). Is the backend running?`, 'bot');
            }
        }
    }

    addBotResponse(data) {
        const text = data.response || 'I received your message.';
        const suggestions = data.suggestions || [];
        const flights = data.flights || [];
        const actions = data.actions || [];

        const messagesContainer = document.getElementById('chatbot-messages');
        if (!messagesContainer) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = 'bot-message';

        const bodyDiv = document.createElement('div');
        bodyDiv.className = 'message-body';
        bodyDiv.innerHTML = this.formatMessage(text);
        messageDiv.appendChild(bodyDiv);

        const timeP = document.createElement('p');
        timeP.className = 'message-time';
        timeP.textContent = new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
        messageDiv.appendChild(timeP);

        if (flights.length > 0) {
            messageDiv.appendChild(this.renderFlightCards(flights));
        }

        actions.forEach(action => {
            const btn = this.renderActionButton(action);
            if (btn) messageDiv.appendChild(btn);
        });

        if (suggestions.length > 0) {
            messageDiv.appendChild(this.renderSuggestions(suggestions, actions, flights));
        }

        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    formatMessage(text) {
        const escaped = escapeHtml(text);
        return escaped
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>');
    }

    renderFlightCards(flights) {
        const wrap = document.createElement('div');
        wrap.className = 'chat-flight-cards';
        flights.slice(0, 5).forEach(f => {
            const card = document.createElement('button');
            card.type = 'button';
            card.className = 'chat-flight-card';
            const dep = f.departure_time
                ? new Date(f.departure_time).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
                : '';
            const stops = f.stops === 0 ? 'Non-stop' : `${f.stops} stop(s)`;
            card.innerHTML = `
                <div class="cf-route">${escapeHtml(f.origin_city || f.origin_code)} → ${escapeHtml(f.destination_city || f.destination_code)}</div>
                <div class="cf-meta">${escapeHtml(f.airline)} · ${escapeHtml(f.flight_number)} · ${escapeHtml(stops)}</div>
                <div class="cf-meta">${escapeHtml(dep)}</div>
                <div class="cf-price">$${Number(f.price).toFixed(0)} · ${escapeHtml(f.travel_class || 'economy')}</div>
            `;
            card.onclick = () => {
                if (typeof searchFromChatbot === 'function') {
                    searchFromChatbot(f.origin_code, f.destination_code);
                    showToast('Opening flight search…', 'info');
                }
            };
            wrap.appendChild(card);
        });
        return wrap;
    }

    renderActionButton(action) {
        if (!action || !action.type) return null;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'chat-action-btn';

        switch (action.type) {
            case 'search_route':
                btn.textContent = `Search ${action.origin} → ${action.destination}`;
                btn.onclick = () => searchFromChatbot(action.origin, action.destination);
                break;
            case 'search_hotels':
                btn.textContent = `Search hotels in ${action.city}`;
                btn.onclick = () => {
                    switchSearchTab('hotels');
                    document.getElementById('hotel-city').value = action.city;
                    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
                    handleHotelSearch();
                };
                break;
            case 'search_cars':
                btn.textContent = `Search cars in ${action.city}`;
                btn.onclick = () => {
                    switchSearchTab('cars');
                    document.getElementById('car-pickup-city').value = action.city;
                    document.getElementById('hero').scrollIntoView({ behavior: 'smooth' });
                    handleCarSearch();
                };
                break;
            case 'open_bookings':
                btn.textContent = 'View my bookings';
                btn.onclick = () => showBookings();
                break;
            case 'open_login':
                btn.textContent = 'Sign in';
                btn.onclick = () => showLoginModal();
                break;
            case 'show_deals':
                btn.textContent = 'View deals on homepage';
                btn.onclick = () => document.getElementById('deals')?.scrollIntoView({ behavior: 'smooth' });
                break;
            default:
                return null;
        }
        return btn;
    }

    renderSuggestions(suggestions, actions, flights) {
        const div = document.createElement('div');
        div.className = 'message-suggestions';
        suggestions.forEach(suggestion => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'quick-action';
            btn.textContent = suggestion;
            btn.onclick = () => this.handleSuggestionClick(suggestion);
            div.appendChild(btn);
        });
        return div;
    }

    handleSuggestionClick(suggestion) {
        const routeMatch = suggestion.match(/Search\s+([A-Z]{3})\s*(?:→|to)\s*([A-Z]{3})/i);
        if (routeMatch && typeof searchFromChatbot === 'function') {
            searchFromChatbot(routeMatch[1].toUpperCase(), routeMatch[2].toUpperCase());
            return;
        }
        const arrowMatch = suggestion.match(/([A-Z]{3})\s+to\s+([A-Z]{3})/i);
        if (arrowMatch && typeof searchFromChatbot === 'function') {
            searchFromChatbot(arrowMatch[1].toUpperCase(), arrowMatch[2].toUpperCase());
            return;
        }
        if (/bookings?/i.test(suggestion) && typeof showBookings === 'function') {
            showBookings();
            return;
        }
        if (/deals?/i.test(suggestion) && document.getElementById('deals')) {
            document.getElementById('deals').scrollIntoView({ behavior: 'smooth' });
            return;
        }
        this.sendMessage(suggestion);
    }

    addMessage(text, sender) {
        const messagesContainer = document.getElementById('chatbot-messages');
        if (!messagesContainer) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `${sender}-message`;

        const bodyDiv = document.createElement('div');
        bodyDiv.className = 'message-body';
        if (sender === 'bot') {
            bodyDiv.innerHTML = this.formatMessage(text);
        } else {
            bodyDiv.textContent = text;
        }
        messageDiv.appendChild(bodyDiv);

        const timeP = document.createElement('p');
        timeP.className = 'message-time';
        timeP.textContent = new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
        messageDiv.appendChild(timeP);

        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    showTyping() {
        const messagesContainer = document.getElementById('chatbot-messages');
        if (!messagesContainer) return;
        const typingDiv = document.createElement('div');
        typingDiv.className = 'bot-message typing-indicator';
        typingDiv.id = 'typing-indicator';
        typingDiv.innerHTML = '<p>Thinking…</p>';
        messagesContainer.appendChild(typingDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    hideTyping() {
        document.getElementById('typing-indicator')?.remove();
    }

    initSpeechRecognition() {
        if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) return;
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        this.recognition = new SpeechRecognition();
        this.recognition.continuous = false;
        this.recognition.interimResults = false;
        this.recognition.lang = 'en-US';
        this.recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            const input = document.getElementById('chatbot-input');
            if (input) input.value = transcript;
            this.sendMessage(transcript);
        };
        this.recognition.onend = () => {
            this.isListening = false;
            document.getElementById('voice-btn')?.classList.remove('active');
        };
        this.recognition.onerror = () => {
            this.isListening = false;
            document.getElementById('voice-btn')?.classList.remove('active');
        };
    }

    toggleVoice() {
        if (!this.recognition) {
            showToast('Voice input not supported in this browser', 'warning');
            return;
        }
        if (this.isListening) {
            this.recognition.stop();
        } else {
            this.recognition.start();
            this.isListening = true;
            document.getElementById('voice-btn')?.classList.add('active');
            showToast('Listening…', 'info');
        }
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text == null ? '' : String(text);
    return div.innerHTML;
}

function escapeAttr(text) {
    return escapeHtml(text).replace(/"/g, '&quot;');
}

let chatbot;

document.addEventListener('DOMContentLoaded', () => {
    chatbot = new Chatbot();
    chatbot.init();
});

function sendQuickMessage(message) {
    if (!chatbot) return;
    chatbot.open();
    chatbot.sendMessage(message);
}

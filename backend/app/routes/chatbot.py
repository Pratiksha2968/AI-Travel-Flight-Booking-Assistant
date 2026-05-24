"""
AI Chatbot Interface Routes
"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.models import db, ChatSession, ChatMessage
from app.utils.chatbot_engine import engine
from app.utils.jwt_helpers import parse_user_id
import json
import uuid

chatbot_bp = Blueprint('chatbot', __name__)


def generate_session_id():
    return str(uuid.uuid4())


@chatbot_bp.route('/session', methods=['POST'])
def create_session():
    """Create a new chat session"""
    user_id = None
    try:
        uid = get_jwt_identity()
        user_id = parse_user_id(uid) if uid else None
    except Exception:
        pass

    session_id = generate_session_id()
    session = ChatSession(
        session_id=session_id,
        user_id=user_id,
        search_context='{}',
    )
    db.session.add(session)
    db.session.commit()

    return jsonify({
        'session_id': session_id,
        'message': 'Chat session created',
    }), 201


@chatbot_bp.route('/message', methods=['POST'])
def send_message():
    """Send a message to the chatbot"""
    data = request.get_json() or {}
    session_id = data.get('session_id')
    message = (data.get('message') or '').strip()

    if not message:
        return jsonify({'error': 'Message is required'}), 400

    session = None
    if session_id:
        session = ChatSession.query.filter_by(session_id=session_id).first()

    if not session:
        session_id = generate_session_id()
        user_id = None
        try:
            uid = get_jwt_identity()
            user_id = parse_user_id(uid) if uid else None
        except Exception:
            pass
        session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            search_context='{}',
        )
        db.session.add(session)

    user_msg = ChatMessage(
        session_id=session.id,
        message=message,
        sender='user',
    )
    db.session.add(user_msg)

    result = engine.process(message, session)

    bot_msg = ChatMessage(
        session_id=session.id,
        message=result['response'],
        sender='bot',
        intent=result.get('intent'),
        entities=json.dumps(result.get('entities', {})),
        suggestions=json.dumps(result.get('suggestions', [])),
    )
    db.session.add(bot_msg)
    session.last_message_at = datetime.utcnow()
    db.session.commit()

    return jsonify({
        'session_id': session.session_id,
        'response': result['response'],
        'intent': result.get('intent'),
        'entities': result.get('entities', {}),
        'suggestions': result.get('suggestions', []),
        'flights': result.get('flights', []),
        'actions': result.get('actions', []),
        'message_id': bot_msg.id,
    }), 200


@chatbot_bp.route('/history/<session_id>', methods=['GET'])
def get_chat_history(session_id):
    """Get chat history for a session"""
    session = ChatSession.query.filter_by(session_id=session_id).first()
    if not session:
        return jsonify({'error': 'Session not found'}), 404

    messages = ChatMessage.query.filter_by(session_id=session.id).order_by(ChatMessage.created_at).all()
    return jsonify({
        'session_id': session_id,
        'messages': [m.to_dict() for m in messages],
    }), 200


@chatbot_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_user_sessions():
    """Get all chat sessions for current user"""
    user_id = parse_user_id(get_jwt_identity())
    sessions = ChatSession.query.filter_by(user_id=user_id).order_by(
        ChatSession.created_at.desc()
    ).limit(20).all()

    result = []
    for session in sessions:
        last_message = ChatMessage.query.filter_by(session_id=session.id).order_by(
            ChatMessage.created_at.desc()
        ).first()
        result.append({
            'session_id': session.session_id,
            'created_at': session.created_at.isoformat(),
            'last_message': last_message.message if last_message else None,
            'is_active': session.is_active,
        })

    return jsonify({'sessions': result}), 200


@chatbot_bp.route('/quick-actions', methods=['GET'])
def get_quick_actions():
    """Get quick action suggestions"""
    actions = [
        {'id': 'search_flight', 'label': 'Find Flights', 'icon': 'plane', 'prompt': 'Flights from Delhi to New York'},
        {'id': 'deals', 'label': 'Best Deals', 'icon': 'tag', 'prompt': "What are today's best deals?"},
        {'id': 'hotel', 'label': 'Hotels', 'icon': 'hotel', 'prompt': 'Hotels in Dubai'},
        {'id': 'car', 'label': 'Car Rental', 'icon': 'car', 'prompt': 'Rent a car in New York'},
        {'id': 'weather', 'label': 'Weather', 'icon': 'cloud-sun', 'prompt': 'Weather in London'},
        {'id': 'bookings', 'label': 'My Bookings', 'icon': 'ticket', 'prompt': 'Show my bookings'},
        {'id': 'help', 'label': 'Help', 'icon': 'question-circle', 'prompt': 'What can you help me with?'},
    ]
    return jsonify({'actions': actions}), 200

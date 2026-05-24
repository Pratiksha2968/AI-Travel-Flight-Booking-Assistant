"""JWT helpers — Flask-JWT-Extended requires string identity subjects."""
from flask_jwt_extended import get_jwt_identity
from app.models.models import User


def user_identity(user):
    """Encode user id as JWT subject (must be a string)."""
    return str(user.id) if user else None


def parse_user_id(identity):
    """Parse JWT subject back to integer user id."""
    if identity is None:
        return None
    try:
        return int(identity)
    except (TypeError, ValueError):
        return None


def get_current_user():
    """Load the authenticated user from JWT, or None if guest / no request context."""
    try:
        user_id = parse_user_id(get_jwt_identity())
    except RuntimeError:
        return None
    if user_id is None:
        return None
    return User.query.get(user_id)

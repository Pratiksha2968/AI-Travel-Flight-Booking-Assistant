"""Shared airport / city code resolution."""
from sqlalchemy import or_
from app.models.models import Airport

AIRPORT_ALIASES = {
    'delhi': 'DEL', 'new delhi': 'DEL', 'del': 'DEL',
    'mumbai': 'BOM', 'bombay': 'BOM', 'bom': 'BOM',
    'bangalore': 'BLR', 'bengaluru': 'BLR', 'blr': 'BLR',
    'chennai': 'MAA', 'maa': 'MAA', 'kolkata': 'CCU', 'ccu': 'CCU',
    'new york': 'JFK', 'jfk': 'JFK', 'nyc': 'JFK', 'newyork': 'JFK',
    'los angeles': 'LAX', 'lax': 'LAX', 'la': 'LAX', 'losangeles': 'LAX',
    'london': 'LHR', 'lhr': 'LHR', 'lon': 'LHR', 'heathrow': 'LHR',
    'paris': 'CDG', 'cdg': 'CDG',
    'dubai': 'DXB', 'dxb': 'DXB',
    'singapore': 'SIN', 'sin': 'SIN',
    'sydney': 'SYD', 'syd': 'SYD',
    'tokyo': 'NRT', 'nrt': 'NRT',
    'hong kong': 'HKG', 'hkg': 'HKG',
    'bangkok': 'BKK', 'bkk': 'BKK',
    'san francisco': 'SFO', 'sfo': 'SFO', 'sf': 'SFO',
    'chicago': 'ORD', 'ord': 'ORD', 'chi': 'ORD',
    'seattle': 'SEA', 'sea': 'SEA',
    'boston': 'BOS', 'bos': 'BOS',
    'miami': 'MIA', 'mia': 'MIA',
    'frankfurt': 'FRA', 'fra': 'FRA',
    'amsterdam': 'AMS', 'ams': 'AMS',
    'toronto': 'YYZ', 'yyz': 'YYZ',
    'vancouver': 'YVR', 'yvr': 'YVR',
    'madrid': 'MAD', 'mad': 'MAD',
    'rome': 'FCO', 'fco': 'FCO',
    'kuala lumpur': 'KUL', 'kul': 'KUL',
}


def resolve_airport_code(value):
    """Resolve city name, alias, or code to a 3-letter IATA code."""
    if not value:
        return ''
    raw = str(value).strip()
    if not raw:
        return ''
    lower = raw.lower()
    if lower in ('to', 'from', 'the', 'a', 'an', 'and', 'on', 'for', 'at', 'in'):
        return ''
    if lower in AIRPORT_ALIASES:
        return AIRPORT_ALIASES[lower]
    upper = raw.upper().replace(' ', '')
    if upper in AIRPORT_ALIASES:
        return AIRPORT_ALIASES[upper.lower()]
    if len(upper) == 3 and upper.isalpha():
        airport = Airport.query.filter_by(code=upper).first()
        if airport:
            return upper
    alias_key = lower.replace('-', ' ').strip()
    if alias_key in AIRPORT_ALIASES:
        return AIRPORT_ALIASES[alias_key]
    airport = Airport.query.filter(
        or_(
            Airport.city.ilike(f'%{raw}%'),
            Airport.name.ilike(f'%{raw}%'),
            Airport.code.ilike(raw)
        )
    ).first()
    if airport:
        return airport.code
    return upper[:3] if len(upper) == 3 else ''

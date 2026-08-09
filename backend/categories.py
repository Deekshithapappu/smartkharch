"""
Category definitions for SmartKharch.
"""

CATEGORIES = {
    "food-dining": {"name": "Food & Dining", "emoji": "🍔", "color": "#FF6B6B"},
    "transport": {"name": "Transport", "emoji": "🚗", "color": "#4ECDC4"},
    "shopping": {"name": "Shopping", "emoji": "🛒", "color": "#45B7D1"},
    "recharges-bills": {"name": "Recharges & Bills", "emoji": "📱", "color": "#96CEB4"},
    "rent-housing": {"name": "Rent & Housing", "emoji": "🏠", "color": "#FFEAA7"},
    "health-medical": {"name": "Health & Medical", "emoji": "💊", "color": "#DDA0DD"},
    "entertainment": {"name": "Entertainment", "emoji": "🎬", "color": "#FF8A5C"},
    "education": {"name": "Education", "emoji": "📚", "color": "#A29BFE"},
    "transfers": {"name": "Transfers", "emoji": "💸", "color": "#74B9FF"},
    "emi-loan": {"name": "EMI / Loan", "emoji": "🏦", "color": "#FD79A8"},
    "utilities": {"name": "Utilities", "emoji": "⚡", "color": "#FDCB6E"},
    "subscriptions": {"name": "Subscriptions", "emoji": "☕", "color": "#E17055"},
    "others": {"name": "Others", "emoji": "🎁", "color": "#B2BEC3"}
}

def get_category_by_slug(slug: str) -> dict:
    """Returns category details by its slug, defaults to 'others'."""
    return CATEGORIES.get(slug, CATEGORIES["others"])

def get_all_categories() -> dict:
    """Returns all available categories."""
    return CATEGORIES

"""
Bank SMS Parser for SmartKharch.
Parses debit SMS notifications from major Indian banks and UPI apps.
STRICT SECURITY: Never parses OTPs or sensitive verification codes.
"""

import re
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Security Keywords — IF ANY OF THESE ARE PRESENT, IMMEDIATELY DISCARD SMS
SECURITY_KEYWORDS = [
    "otp", "verification code", "one time password", "secret code", 
    "cvv", "atm pin", "password", "security code", "login code"
]

# Known Category Keywords Mapping
CATEGORY_KEYWORDS = {
    "food-dining": ["swiggy", "zomato", "dominos", "pizza", "kfc", "mcdonalds", "restaurant", "cafe", "food", "dine", "eat", "biryani", "bakery", "chai", "tea", "starbucks"],
    "transport": ["uber", "ola", "rapido", "namma yatri", "metro", "irctc", "redbus", "abhibus", "petrol", "shell", "fuel", "hpcl", "bpcl", "iocl", "parking", "toll", "fastag"],
    "shopping": ["amazon", "flipkart", "myntra", "meesho", "zara", "h&m", "trends", "decathlon", "ajio", "nykaa", "tata cliq", "reliancetrends"],
    "recharges-bills": ["jio", "airtel", "vi ", "vodafone", "bsnl", "dth", "tata play", "dish tv", "recharge", "electricity", "bescom", "tata power", "water bill"],
    "rent-housing": ["rent", "nobroker", "housing", "maintenance", "society"],
    "health-medical": ["apollo", "pharmeasy", "1mg", "netmeds", "hospital", "clinic", "pharmacy", "medical", "lab", "pathology", "doctor"],
    "entertainment": ["bookmyshow", "pvr", "inox", "cinema", "movie", "playo"],
    "subscriptions": ["netflix", "spotify", "prime", "hotstar", "youtube", "apple", "google play"],
    "utilities": ["gas", "indane", "hp gas", "bharat gas", "cylinder"]
}

def auto_categorize(payee: str, text: str) -> str:
    """Auto-categorize transaction based on payee name and text content."""
    combined = (payee + " " + text).lower()
    for cat_slug, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in combined:
                return cat_slug
    return "others"

def parse_bank_sms(sms_text: str) -> Optional[Dict[str, Any]]:
    """
    Parse a raw bank SMS text into structured fields.
    Returns None if SMS is not a debit transaction or contains OTP/security keywords.
    """
    if not sms_text:
        return None
        
    sms_lower = sms_text.lower()
    
    # 🔒 SECURITY CHECK: Immediately discard OTP messages
    for kw in SECURITY_KEYWORDS:
        if kw in sms_lower:
            logger.info(f"Discarded SMS containing security keyword: '{kw}'")
            return None
            
    # Check if this is a debit / spent transaction
    debit_keywords = ["debited", "spent", "paid", "sent to", "transferred", "txn of rs", "payment of rs", "withdrawn"]
    is_debit = any(kw in sms_lower for kw in debit_keywords)
    
    if not is_debit:
        return None

    # Amount extraction regex (supports Rs, Rs., INR, ₹)
    amount = 0.0
    amount_patterns = [
        r'(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d{1,2})?)',
        r'debited\s+by\s+([\d,]+(?:\.\d{1,2})?)',
        r'spent\s+([\d,]+(?:\.\d{1,2})?)',
        r'paid\s+([\d,]+(?:\.\d{1,2})?)'
    ]
    
    for pattern in amount_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            try:
                raw_amt = match.group(1).replace(',', '')
                amount = float(raw_amt)
                break
            except ValueError:
                continue

    if amount <= 0:
        return None

    # Merchant / Payee extraction regex
    payee = "Unknown Merchant"
    payee_patterns = [
        r'(?:to|at|vpa|info)\s+([A-Za-z0-9\s&\.\-\_]+?)(?=\s+(?:on|ref|via|from|a/c|balance|bal|upi)|$|\.)',
        r'paid\s+to\s+([A-Za-z0-9\s&\.\-\_]+?)(?=\s+(?:on|via|ref)|$|\.)',
        r'spent\s+at\s+([A-Za-z0-9\s&\.\-\_]+?)(?=\s+(?:on|via|ref)|$|\.)',
        r'transfer\s+to\s+([A-Za-z0-9\s&\.\-\_]+?)(?=\s+(?:on|ref|via)|$|\.)'
    ]
    
    for pattern in payee_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            # Clean extracted payee
            if len(extracted) > 2 and not extracted.lower().startswith(("a/c", "rs", "inr", "ref")):
                payee = extracted[:30].strip()
                break

    # Account info extraction
    account = ""
    acc_match = re.search(r'(?:a/c|acct|account)\s*(?:no\.?)?\s*([xX\*]*\d{3,4})', sms_text, re.IGNORECASE)
    if acc_match:
        account = acc_match.group(1)

    category = auto_categorize(payee, sms_text)

    return {
        "amount": amount,
        "payee": payee,
        "category": category,
        "account": account,
        "raw_sms": sms_text,
        "status": "pending_reason"
    }

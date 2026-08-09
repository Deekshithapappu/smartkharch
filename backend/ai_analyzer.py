"""
Gemini AI integration for expense analysis.
"""
import os
import json
import logging
from typing import Dict, Any

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

logger = logging.getLogger(__name__)

def generate_fallback_analysis(summary: Dict[str, Any]) -> Dict[str, Any]:
    """Rule-based fallback when Gemini is unavailable."""
    total_spend = sum(v.get('total', 0) if isinstance(v, dict) else v for v in summary.values())
    
    # Build breakdown
    breakdown = {}
    overspending = []
    for cat, data in summary.items():
        amount = data.get('total', 0) if isinstance(data, dict) else data
        pct = (amount / total_spend * 100) if total_spend > 0 else 0
        breakdown[cat] = {"total": amount, "percentage": round(pct, 1)}
        
        if total_spend > 0 and pct > 30:
            overspending.append(f"{cat} takes {pct:.0f}% of your total spending — consider reducing it")
        if cat == 'food-dining' and amount > 5000:
            overspending.append(f"Food spending (₹{amount:,.0f}) exceeds ₹5,000 — try cooking at home 3x/week")
    
    tips = []
    if total_spend > 10000:
        tips.append(f"Your total spend is ₹{total_spend:,.0f}. Try setting a daily budget of ₹{total_spend/30:,.0f}")
    tips.extend([
        "Track every small expense — ₹50 daily = ₹1,500/month",
        "Use UPI cashback offers on apps like GPay and PhonePe",
        "Cancel unused subscriptions (Netflix, Spotify, etc.)",
        "Cook at home 3-4 times a week to save on food delivery"
    ])
    
    savings = int(total_spend * 0.15)
    
    return {
        "breakdown": breakdown,
        "alerts": overspending[:3] if overspending else ["Your spending looks balanced! Keep it up 💪"],
        "tips": tips[:5],
        "savings_potential": savings,
        "analysis": None
    }

def analyze_expenses(summary: Dict[str, Any], prev_summary: Dict[str, Any] = None) -> Dict[str, Any]:
    """Analyze expenses using Gemini AI with rule-based fallback."""
    api_key = os.environ.get('GEMINI_API_KEY')
    
    if not api_key or not HAS_GENAI:
        logger.warning("Gemini API key not found or genai library missing. Using fallback analysis.")
        return generate_fallback_analysis(summary)
    
    try:
        client = genai.Client(api_key=api_key)
        
        prompt = f"""You are a friendly personal finance advisor for an Indian user.
Analyze their monthly UPI expenses and provide helpful, actionable advice.

Current Month Spending by Category: {json.dumps(summary)}
Previous Month Spending (if available): {json.dumps(prev_summary) if prev_summary else 'Not available'}

Provide your response as a JSON object with these exact keys:
- "analysis": A friendly 3-4 paragraph summary of their spending patterns, written conversationally
- "breakdown": Object mapping each category slug to {{"total": amount, "percentage": pct}}
- "alerts": Array of 2-3 warning strings about overspending areas
- "tips": Array of 3-5 specific, actionable savings tips tailored to India (use ₹ symbol)
- "savings_potential": Number representing estimated monthly savings in rupees
- "comparison": String comparing with previous month if data was provided, otherwise null

Keep advice practical and relatable to Indian lifestyle. Be encouraging, not preachy.
Use ₹ symbol for all amounts. Be specific with numbers."""
        
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        
        result = json.loads(response.text)
        return result
    except Exception as e:
        logger.error(f"Error calling Gemini API: {e}")
        return generate_fallback_analysis(summary)

import re
from typing import Dict, List, Tuple

POSITIVE_WORDS = {
    "good", "delicious", "tasty", "great", "excellent", "awesome", "fresh", 
    "nice", "love", "like", "best", "perfect", "amazing", "satisfied", "clean", 
    "yummy", "proper", "timely", "friendly"
}

NEGATIVE_WORDS = {
    "bad", "worst", "spicy", "salty", "oily", "cold", "late", "delayed", 
    "less", "poor", "hair", "uncooked", "raw", "dirty", "unhygienic", "burnt", 
    "spilled", "packaging", "leaking", "stale", "smelly", "ruined", "disappointed"
}

# Mapping complaints keywords to categories
COMPLAINT_KEYWORDS = {
    "spice": "Too Spicy",
    "spicy": "Too Spicy",
    "salt": "High Salt / Tasteless",
    "bland": "Bland Taste",
    "oil": "Too Oily",
    "late": "Delayed Delivery",
    "delay": "Delayed Delivery",
    "cold": "Food Cold",
    "pack": "Packaging Leakage",
    "leak": "Packaging Leakage",
    "hair": "Hygiene Issue",
    "dirty": "Hygiene Issue",
    "quantity": "Insufficient Quantity",
    "less": "Insufficient Quantity",
    "burn": "Burnt Food",
    "raw": "Undercooked Food",
    "stale": "Stale Food"
}

# Common dishes to search for
DISH_KEYWORDS = ["paneer", "chicken", "dal", "roti", "rice", "biryani", "aloo", "sabji", "curry", "roti", "chapati", "paratha", "salad", "raita"]

def analyze_feedback_text(text: str) -> Tuple[str, List[str], List[str]]:
    """
    Analyzes feedback text:
    1. Categorizes as "positive", "neutral", or "negative" using lexical scoring.
    2. Identifies common complaints.
    3. Identifies specific dishes mentioned.
    """
    if not text or not isinstance(text, str):
        return "neutral", [], []

    text_lower = text.lower()
    words = re.findall(r'\b\w+\b', text_lower)
    
    pos_score = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_score = sum(1 for w in words if w in NEGATIVE_WORDS)

    # Determine Sentiment
    if pos_score > neg_score:
        sentiment = "positive"
    elif neg_score > pos_score:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    # Identify complaints
    complaints = []
    for kw, complaint_label in COMPLAINT_KEYWORDS.items():
        if kw in text_lower:
            if complaint_label not in complaints:
                complaints.append(complaint_label)

    # If sentiment is negative and no specific complaints matched, add a generic one
    if sentiment == "negative" and not complaints:
        complaints.append("General Quality Issue")

    # Identify dishes mentioned
    dishes = []
    for dish in DISH_KEYWORDS:
        if dish in text_lower:
            dishes.append(dish.capitalize())

    return sentiment, complaints, dishes

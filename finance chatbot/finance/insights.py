from __future__ import annotations

from typing import Dict, List


def generate_spending_insights(category_totals: Dict[str, float]) -> List[str]:
    if not category_totals:
        return [
            "No transactions yet. Add some spending data to get personalized insights.",
        ]

    tips: List[str] = []
    # Identify top category overspenders
    sorted_pairs = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
    if sorted_pairs:
        top_category, top_value = sorted_pairs[0]
        tips.append(
            f"Your highest monthly spend is in '{top_category}'. Try setting a cap 10-15% lower next month."
        )

    # Dining out heuristic
    dining = 0.0
    for key, value in category_totals.items():
        if "dining" in key.lower() or "restaurant" in key.lower() or "food" in key.lower():
            dining += value
    if dining > 0:
        tips.append(
            "Consider batching meal prep and using a grocery list to reduce dining-out costs by 10-20%."
        )

    # Subscriptions heuristic
    for key, value in category_totals.items():
        if "subscription" in key.lower() or "stream" in key.lower():
            tips.append("Audit subscriptions; cancel duplicates and annualize billing for discounts.")
            break

    # Transport heuristic
    for key, value in category_totals.items():
        if "uber" in key.lower() or "ride" in key.lower() or "taxi" in key.lower():
            tips.append("Bundle trips and compare ride-share vs. public transit to cut transport costs.")
            break

    if not tips:
        tips.append("Your spending looks balanced. Maintain your current budget and automate savings.")

    return tips


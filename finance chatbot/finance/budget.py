from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class BudgetBreakdown:
    total_income: float
    total_expense: float
    savings: float
    savings_rate: float
    category_totals: Dict[str, float]


DEFAULT_ALLOCATION = {
    "needs": 0.5,  # rent, utilities, groceries, transport, insurance
    "wants": 0.3,  # dining out, entertainment, shopping
    "investing": 0.2,  # investing + debt prepayment
}


def compute_budget_summary(transactions: List[Dict]) -> BudgetBreakdown:
    if not transactions:
        return BudgetBreakdown(0.0, 0.0, 0.0, 0.0, {})

    income = 0.0
    expense = 0.0
    category_totals: Dict[str, float] = {}
    for row in transactions:
        amount = float(row.get("amount", 0) or 0)
        category = str(row.get("category", "Uncategorized") or "Uncategorized")
        if amount >= 0:
            income += amount
        else:
            expense += -amount
            category_totals[category] = category_totals.get(category, 0.0) + (-amount)

    savings = max(income - expense, 0.0)
    savings_rate = (savings / income) if income > 0 else 0.0

    return BudgetBreakdown(
        total_income=income,
        total_expense=expense,
        savings=savings,
        savings_rate=savings_rate,
        category_totals={k: float(v) for k, v in category_totals.items()},
    )


def recommended_allocation(monthly_income: float, allocation: Dict[str, float] | None = None) -> Dict[str, float]:
    allocation = allocation or DEFAULT_ALLOCATION
    return {k: round(monthly_income * v, 2) for k, v in allocation.items()}


def normalize_transactions(raw_rows: List[Dict]) -> List[Dict]:
    rows = []
    for r in raw_rows or []:
        rows.append({
            "date": r.get("date"),
            "description": r.get("description"),
            "amount": float(r.get("amount", 0) or 0),
            "category": r.get("category") or "Uncategorized",
        })
    return rows


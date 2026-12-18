import re
from datetime import date


def is_stock_asset(asset_type: str) -> bool:
    asset_type = asset_type.casefold()
    return "stock" in asset_type or "equity" in asset_type


def is_interest_bearing_asset(asset_type: str) -> bool:
    asset_type = asset_type.casefold()
    return (
        "fixed deposit" in asset_type
        or "recurring deposit" in asset_type
        or re.search(r"\b(?:fd|rd)\b", asset_type) is not None
    )


def calculate_maturity_value(
    principal: float,
    annual_interest_rate: float,
    start_date: date,
    end_date: date,
    compound_interest: bool = False,
) -> float:
    if principal < 0:
        raise ValueError("Principal cannot be negative.")
    if annual_interest_rate < 0:
        raise ValueError("Annual interest rate cannot be negative.")

    days_invested = max(0, (end_date - start_date).days)
    annual_rate = annual_interest_rate / 100
    if compound_interest:
        return principal * (1 + annual_rate / 4) ** (4 * days_invested / 365)
    return principal * (1 + annual_rate * days_invested / 365)

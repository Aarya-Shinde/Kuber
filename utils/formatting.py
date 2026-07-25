"""
Indian Currency Formatting Utilities (Lakhs & Crores grouping)
Example: 1234567.89 -> ₹12,34,567.89
"""

def format_inr(amount: float | int | None, include_symbol: bool = True) -> str:
    try:
        import utils.security as sec
        if sec.is_privacy_mode_active():
            return "₹ ••••••" if include_symbol else "••••••"
    except Exception:
        pass

    if amount is None:
        amount = 0.0
    
    is_negative = amount < 0
    amount_abs = abs(float(amount))
    
    formatted_str = f"{amount_abs:.2f}"
    parts = formatted_str.split(".")
    integer_part = parts[0]
    decimal_part = parts[1]
    
    if len(integer_part) <= 3:
        grouped_int = integer_part
    else:
        last3 = integer_part[-3:]
        rest = integer_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped_int = ",".join(groups) + "," + last3
        
    sign = "-" if is_negative else ""
    prefix = "₹" if include_symbol else ""
    return f"{sign}{prefix}{grouped_int}.{decimal_part}"

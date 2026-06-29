"""Order pricing and discount calculation logic."""

from decimal import Decimal


TIER_DISCOUNTS = {
    "regular": Decimal("0.00"),
    "bronze": Decimal("0.02"),
    "silver": Decimal("0.05"),
    "gold": Decimal("0.10"),
    "enterprise": Decimal("0.15"),
}


def calculate_total(
    unit_price: int | float | Decimal,
    quantity: int,
    customer_tier: str,
    tax_rate: int | float | Decimal,
) -> int:
    """Calculate the final rounded order total.

    Tax is applied after the customer tier discount. The returned value is an
    integer amount, suitable for KRW-style pricing where fractional units are
    rounded away before display or billing.
    """
    if quantity <= 0:
        raise ValueError("quantity must be positive")

    if customer_tier not in TIER_DISCOUNTS:
        valid_tiers = ", ".join(sorted(TIER_DISCOUNTS))
        raise ValueError(f"unknown customer tier: {customer_tier}. Valid tiers: {valid_tiers}")

    price = Decimal(str(unit_price))
    tax = Decimal(str(tax_rate))

    if price < 0:
        raise ValueError("unit_price must not be negative")

    if tax < 0:
        raise ValueError("tax_rate must not be negative")

    subtotal = price * quantity
    discounted = subtotal * (Decimal("1") - TIER_DISCOUNTS[customer_tier])
    total = discounted * (Decimal("1") + tax)

    return round(total)
import pytest

from pricing_app.pricing import calculate_total


def test_regular_customer_has_no_discount() -> None:
    actual = calculate_total(unit_price=1000, quantity=2, customer_tier="regular", tax_rate=0.1)

    assert actual == 2200, "regular tier should apply no discount before 10% tax"


def test_bronze_customer_gets_two_percent_discount() -> None:
    actual = calculate_total(unit_price=1000, quantity=2, customer_tier="bronze", tax_rate=0.1)

    assert actual == 2156, "bronze tier should apply a 2% discount before 10% tax"


def test_silver_customer_gets_five_percent_discount() -> None:
    actual = calculate_total(unit_price=1000, quantity=2, customer_tier="silver", tax_rate=0.1)

    assert actual == 2090, "silver tier should apply a 5% discount before 10% tax"


def test_gold_customer_gets_ten_percent_discount() -> None:
    actual = calculate_total(unit_price=1000, quantity=2, customer_tier="gold", tax_rate=0.1)

    assert actual == 1980, "gold tier should apply a 10% discount before 10% tax"


def test_enterprise_customer_gets_fifteen_percent_discount() -> None:
    actual = calculate_total(unit_price=1000, quantity=2, customer_tier="enterprise", tax_rate=0.1)

    assert actual == 1870, "enterprise tier should apply a 15% discount before 10% tax"


def test_invalid_quantity_is_rejected() -> None:
    with pytest.raises(ValueError, match="quantity must be positive"):
        calculate_total(unit_price=1000, quantity=0, customer_tier="regular", tax_rate=0.1)


def test_invalid_customer_tier_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown customer tier"):
        calculate_total(unit_price=1000, quantity=1, customer_tier="platinum", tax_rate=0.1)


def test_fractional_total_is_rounded_not_truncated() -> None:
    actual = calculate_total(unit_price=999, quantity=1, customer_tier="regular", tax_rate=0.005)

    assert actual == 1004, "final total should be rounded to integer KRW instead of truncated"
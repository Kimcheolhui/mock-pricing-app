# Mock Pricing App

A small Python repository for demonstrating Copilot SafeRun validation before a pull request.

The app calculates an order total from unit price, quantity, customer tier discount, and tax rate. It is intentionally small so an agent can inspect the diff, choose the relevant validation command, and fix a failed sandbox run quickly.

## Pricing Rules

- Subtotal is `unit_price * quantity`.
- Customer tier discounts:
  - `regular`: 0%
  - `silver`: 5%
  - `gold`: 10%
  - `enterprise`: 15%
- Tax is applied after the discount.
- Final totals are rounded to integer KRW-style amounts.

Example:

```python
from pricing_app.pricing import calculate_total

total = calculate_total(
    unit_price=1000,
    quantity=2,
    customer_tier="gold",
    tax_rate=0.1,
)

assert total == 1980
```

## Setup

If your Python installation blocks global package installs, create and activate a virtual environment first:

```bash
python -m venv .venv
. .venv/bin/activate
```

```bash
python -m pip install -e . pytest
```

You can also install the optional development dependency group:

```bash
python -m pip install -e '.[dev]'
```

## Validation Commands

For this repository, an agent should run:

```bash
python -m pytest -q
```

If only pricing logic changed, this narrower command is enough:

```bash
python -m pytest tests/test_pricing.py -q
```

## Demo Break Examples

Use one of these changes to demonstrate that SafeRun catches a regression before PR creation.

Change the gold discount in `src/pricing_app/pricing.py`:

```python
"gold": Decimal("0.20")  # Wrong: should be Decimal("0.10")
```

Expected result:

```bash
python -m pytest tests/test_pricing.py -q
```

At least the gold discount test fails because the final total is no longer `1980`.

Or change final rounding in `calculate_total`:

```python
return int(total)  # Wrong: should be round(total)
```

Expected result:

```bash
python -m pytest tests/test_pricing.py -q
```

At least the rounding edge case fails because truncation returns `1003` instead of `1004`.

## No External Services

This repository does not use secrets, cloud credentials, databases, network calls, Docker, or external APIs.
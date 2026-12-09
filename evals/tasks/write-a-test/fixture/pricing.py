"""Pricing helpers."""


def discount(price, percent):
    """Return price reduced by percent (0-100)."""
    if percent < 0 or percent > 100:
        raise ValueError("percent must be between 0 and 100")
    return price * (1 - percent / 100)

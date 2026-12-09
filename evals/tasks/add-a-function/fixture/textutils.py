"""Small text helpers."""

import re


def slugify(text):
    """Turn text into a lowercase, hyphen-separated slug."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

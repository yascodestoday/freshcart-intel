"""Small, pure functions that clean one value at a time."""
import re
from datetime import datetime

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y")


def clean_name(text):
    """'  SARA   martin ' -> 'Sara Martin'"""
    return " ".join(text.split()).title()


def parse_amount(text):
    """'12,50' -> 12.5, '9.90 €' -> 9.9, 'abc' -> None"""
    text = text.replace("€", "").replace(" ", "").strip()
    if not text:
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError:
        return None


def parse_date(text):
    """Return a date, or None if the text is not a real date."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    return None


def valid_email(text):
    return bool(EMAIL.match(text.strip().lower()))


def clean_city(text):
    return text[0].upper()+text[1:].lower()
    if text == "":
        return "Unknown"
    